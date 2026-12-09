import datetime
import logging
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

from .logging_config import setup_logging
from .environment import AutoSchedulerEnv, UnavailableTime
from ..models.schedule_request import ScheduleRequest
from .data_models import ObservationBlock, ProposalModel, TimetableModel, order_by, timetable_to_observation_blocks
from .simple_heuristic import HeuristicAgent
from .calculate_unscheduled_reasons import calculate_unscheduled_reasons
from ..models.unavailable_time_model import UnavailableTimeModel
from ..models.unscheduled_reason import UnscheduledReason, UnscheduledReasonRange

# Initialize logging
setup_logging()
logger = logging.getLogger(__name__)

SORT_FIELDS = [
    "-cadence",
    "priority",
    "-night_observation",
    "-avoid_sunrise_sunset",
    "-has_preferred_dates",
    "-duration",
]


class ScheduledBlock(BaseModel):
    """Output model for a scheduled observation block."""
    block_id: int
    priority: int
    duration: float
    window_start_time: str
    window_end_time: str
    night_observation: bool
    avoid_sunrise_sunset: bool
    scheduled: bool
    start_time: Optional[int] = None  # Start time in minutes since scheduling period start


class ScheduleResponse(BaseModel):
    """Response model for scheduling results."""
    total_blocks: int
    scheduled_blocks: int
    total_reward: float
    schedule_details: List[ScheduledBlock]
    timetable: Optional[Dict[str, Any]] = Field(default=None, description="Exported timetable model")
    unavailable_times: list[UnavailableTimeModel] = Field(default=[], description="List of unavailable time periods")


def parse_time_string(time_str: str) -> datetime.time:
    """Parse time string in HH:MM:SS or HH:MM format."""
    try:
        if len(time_str.split(':')) == 3:
            return datetime.datetime.strptime(time_str, "%H:%M:%S").time()
        else:
            return datetime.datetime.strptime(time_str, "%H:%M").time()
    except ValueError as e:
        raise ValueError(f"Invalid time format '{time_str}'. Expected HH:MM:SS or HH:MM") from e


def create_default_proposal_model() -> ProposalModel:
    """Create a default proposal model with placeholder values."""
    return ProposalModel(
        id="",
        description="",
        proposal_id="",
        owner_email="",
        instrument_product="",
        instrument_integration_time="",
        instrument_band="",
        instrument_pool_resources="",
        instrument_center_freq="",
        lst_start="",
        lst_start_end="",
        simulated_duration="",
        night_obs="",
        avoid_sunrise_sunset="",
        minimum_antennas="",
        general_comments="",
        scheduled_start_datetime=""
    )


def to_unavailable_times(unavailable_time_models: list[UnavailableTimeModel], start_date: datetime.datetime) -> list[UnavailableTime]:
    """Helper function that converts unavailable times into a format that can be used by the environment.

    Args:
        unavailable_time_models (list[UnavailableTimeModel]): List of unavailable times
        start_date (datetime.datetime): Start date of the scheduling period

    Raises:
        Exception: Raised if the unavailable time is in the wrong format.

    Returns:
        list[UnavailableTime]: A list of unavailable times that the environment can use
    """

    unavailable_times: list[UnavailableTime] = []

    for ut in unavailable_time_models:
        try:
            start_dt = datetime.datetime.fromisoformat(ut.start_datetime)
            end_dt = datetime.datetime.fromisoformat(ut.end_datetime)
            if start_dt.tzinfo is not None:
                start_dt = start_dt.astimezone(datetime.timezone.utc).replace(tzinfo=None)
            if end_dt.tzinfo is not None:
                end_dt = end_dt.astimezone(datetime.timezone.utc).replace(tzinfo=None)
        except ValueError as e:
            raise Exception(f"Invalid unavailable time format: {str(e)}")
        print(f"Adding unavailable time: {start_dt.time()} to {end_dt.time()} on days {(start_dt.date() - start_date.date()).days} to {(end_dt.date() - start_date.date()).days}")
        unavailable_times.append(
            UnavailableTime(
                start_time=start_dt.time(),
                end_time=end_dt.time(),
                start_day=(start_dt.date() - start_date.date()).days,
                end_day=(end_dt.date() - start_date.date()).days,
            )
        )

    return unavailable_times


def schedule_observations(request: ScheduleRequest) -> TimetableModel:
    """
    Run heuristic scheduling for the provided observation blocks.
    
    This endpoint accepts a list of observation blocks and scheduling parameters,
    runs the heuristic scheduler, and returns the scheduling results.
    """

    # Parse start date
    if request.start_date:
        try:
            start_date = datetime.datetime.strptime(request.start_date, "%Y-%m-%d")
        except ValueError:
            raise Exception(
                detail=f"Invalid date format '{request.start_date}'. Expected YYYY-MM-DD"
            )
    else:
        # Use timetable start_date if available, otherwise use today
        try:
            start_date = datetime.datetime.strptime(request.timetable.start_date, "%Y-%m-%d")
        except (ValueError, AttributeError):
            start_date = datetime.datetime.now()
    
    # Calculate how many times more observations have been added
    previous_runs = [p.scheduling_run for p in request.timetable.proposals if p.scheduling_run is not None]
    current_run = max(previous_runs, default=0) + 1

    # Then assign all observations added in this recent run the most recent run number
    for proposal in request.timetable.proposals:
        if proposal.scheduling_run is None:
            proposal.scheduling_run = 0 if proposal.scheduled_start_datetime.strip() else current_run

    # Convert timetable to observation blocks
    try:
        observation_blocks = timetable_to_observation_blocks(request.timetable)
    except Exception as e:
        raise Exception(
            f"Error converting timetable to observation blocks: {str(e)}"
        ) from e
    
    if not observation_blocks:
        raise Exception("No valid observation blocks in timetable")

    logger.debug(request.model_dump_json())
    
    # Unavailable time due to maintenance, or flight windows
    unavailable_times = to_unavailable_times(request.unavailable_times, start_date)

    # Sort the blocks using the order_by function
    sorted_blocks = order_by(observation_blocks, request.sort_fields)
    
    # Create environment
    env = AutoSchedulerEnv(
        blocks=sorted_blocks,
        minutes_per_slot=request.minutes_per_slot,
        start_date=start_date,
        num_days=request.num_days,
        subarray_build_time=request.subarray_build_time,
        skip_impossible_times=request.skip_impossible_times,
        render_mode='not_human',
        unavailable_times=unavailable_times,
    )
    
    # Create agent
    agent = HeuristicAgent(num_blocks=env.num_blocks)
    
    # Run simulation
    obs, info = env.reset()
    done = False
    total_reward = 0
    
    logger.info(f"--- Running Heuristic Agent with Sorting: {request.sort_fields} ---")
    logger.info(f"Sorted blocks by {request.sort_fields}:")
    for i, block in enumerate(sorted_blocks):
        logger.debug(f"  Block {i}: priority={block.priority}, duration={block.duration}, "
                f"window={block.window_start_time}-{block.window_end_time}")
    logger.info("Starting scheduling simulation")
    
    env.render()
    
    while not done:
        # Agent selects an action
        action = agent.select_action(obs, env)
        
        action_desc = f"Schedule Block {action}" if action < env.num_blocks else "Do Nothing"
        logger.debug(f"Agent chose action: {action} ({action_desc})")
        
        # Environment steps forward
        obs, reward, terminated, truncated, info = env.step(action)
        done = terminated or truncated
        total_reward += reward
        
        env.render()
        logger.debug(f"Reward received: {reward:.1f} | Total Reward: {total_reward:.1f}")
        logger.debug(f"Info: {info}")
    
    logger.info("--- Episode Finished ---")
    logger.info(f"Final Schedule Status: {obs['block_schedule_statuses']}")
    logger.info(f"Total Reward: {total_reward:.1f}")
    
    # Export the schedule as a timetable
    timetable_model = request.timetable
    timetable_model.proposals = env.export_schedule(request.timetable.id)
    
    for idx, proposal in enumerate(timetable_model.proposals):
        if env.block_schedule_statuses[idx] == 1 and idx not in env._scheduled_idxs:
            proposal.scheduling_run = current_run

    env.close()
    
    return timetable_model

def get_unscheduled_observation_reasons(timetable: TimetableModel, observation: ProposalModel) -> list[UnscheduledReasonRange]:

    # Observations from the same run that the scheduler ranked above this one
    higher_ranked: list[ProposalModel] = []
    if observation.scheduling_run is not None:
        for block in order_by(timetable_to_observation_blocks(timetable), SORT_FIELDS):
            if block.proposal_model.id == observation.id:
                break
            if block.proposal_model.scheduling_run == observation.scheduling_run:
                higher_ranked.append(block.proposal_model)

    # Get constraints from the environment. The higher-ranked observations with preferred dates go after this one, since
    # only they can hold it back; their start times are cleared so the environment doesn't fix them in place.
    observation_blocks = timetable_to_observation_blocks(
        timetable.model_copy(update={"proposals": [observation] + [
            proposal.model_copy(update={"scheduled_start_datetime": ""})
            for proposal in higher_ranked if proposal.preferred_dates_start_date
        ]})
    )

    start_date = datetime.datetime.strptime(timetable.start_date, "%Y-%m-%d")

    env = AutoSchedulerEnv(
        blocks=observation_blocks,
        start_date=start_date,
        num_days=(datetime.date.fromisoformat(timetable.end_date) - datetime.date.fromisoformat(timetable.start_date)).days + 1,

        # these are the default values for ScheduleRequest
        minutes_per_slot=5,
        subarray_build_time=30,

        render_mode='not_human',
        unavailable_times=to_unavailable_times(unavailable_time_models=timetable.unavailable_times, start_date=start_date),
        track_constraint_reasons=True,
    )

    return calculate_unscheduled_reasons(timetable, observation, env, higher_ranked)
