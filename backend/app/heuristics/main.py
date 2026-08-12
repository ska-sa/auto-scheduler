import datetime
import logging
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

from .logging_config import setup_logging
from .environment import AutoSchedulerEnv, UnavailableTime
from ..models.schedule_request import ScheduleRequest
from .data_models import ObservationBlock, ProposalModel, TimetableModel, order_by, timetable_to_observation_blocks
from .simple_heuristic import HeuristicAgent

# Initialize logging
setup_logging()
logger = logging.getLogger(__name__)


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
    
    # Convert timetable to observation blocks
    try:
        observation_blocks = timetable_to_observation_blocks(request.timetable)
    except Exception as e:
        raise Exception(
            detail=f"Error converting timetable to observation blocks: {str(e)}"
        )
    
    if not observation_blocks:
        raise Exception(detail="No valid observation blocks in timetable")

    logger.debug(request.model_dump_json())
    
    # Unavailable time during maintenance
    unavailable_times: list[UnavailableTime] = []
    if request.timetable.maintenance_on:

        # Get which days are Wednesdays
        offset = start_date.weekday()
        first_wednesday = (2 - offset) % 7

        unavailable_times += [UnavailableTime(
            start_time=datetime.time(6),
            end_time=datetime.time(15),
            start_day=i,
        ) for i in range(first_wednesday, request.num_days, 7)]
    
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
    timetable_model = env.export_schedule(request.timetable.id)
    timetable_model.maintenance_on = request.timetable.maintenance_on
    timetable_model.created_by = request.timetable.created_by
    timetable_model.csv_filename = request.timetable.csv_filename
    timetable_model.date_created = request.timetable.date_created
    timetable_model.date_modified = request.timetable.date_modified
    
    env.close()
    
    return timetable_model
