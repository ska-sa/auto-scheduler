import logging
from enum import Enum
import gymnasium as gym
from gymnasium import spaces
import numpy as np
import datetime
import math
import pandas as pd

from katmlutils.utils import get_UTC_sunrise_sunset_times, lst_to_utc

from ..models.unscheduled_reason import UnscheduledReason

from .data_models import ObservationBlock, UnavailableTime, ProposalModel
from ..utils import build_block, phase_up
from ..utils.conversion import parse_utc_datetime, format_utc_datetime

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s)"),

logger = logging.getLogger(__name__)

MAX_BLOCK_HOURS = 10
MIN_TIME_BETWEEN_SLOTS = 5 # Minimum time between slots in minutes


class AutoSchedulerEnv(gym.Env):
    """
    Custom Environment for an Autoscheduling Observation blocks that follows the gymnasium API.
    """

    class ScheduleType(Enum):
        """Enum for the type of schedule."""

        EMPTY = 0
        """Indicates that no observation is scheduled at this timestep."""
        OBSERVATION = 1
        """Indicates that an observation is scheduled at this timestep."""
        BUILD_TIME = 2
        """Indicates that build time for the subarray is scheduled at this timestep."""
        PHASE_UP = 3
        """Indicates that phase-up is scheduled at this timestep."""

    metadata = {'render_modes': ['human']}

    def __init__(
        self,
        blocks: list[ObservationBlock],
        start_date: datetime.date,
        minutes_per_slot=60,
        num_days=7,
        subarray_build_time=30,
        unavailable_times: list[UnavailableTime] = None,
        render_mode='human',
        terminate_on_invalid_action=False,
        get_valid_actions_in_info=False,
        skip_impossible_times=False,
        reward_compactness=False,
        must_schedule_threshold=60,
        track_constraint_reasons=False,
    ):
        """Create a new AutoSchedulerEnv environment.

        Args:
            blocks (list[ObservationBlock]): A list of observation blocks to schedule.
            start_date (datetime.date): The date that the scheduling period starts on.
            minutes_per_slot (int, optional): How long the time slots are, in minutes. Defaults to 60.
            num_days (int, optional): How many days to schedule for. Defaults to 7.
            subarray_build_time (int, optional): How long it takes to build a subarray, in minutes. Defaults to 30.
            unavailable_times (list[UnavailableTime], optional): A list of time periods the telescope is unavailable for. Defaults to None.
            render_mode (str, optional): How to render the environment. Defaults to 'human'.
            terminate_on_invalid_action (bool, optional): Whether the environment terminates after being given an invalid action. Defaults to False.
            get_valid_actions_in_info (bool, optional): Whether a list of valid actions for the next time step is provided in the info. Defaults to False.
            skip_impossible_times (bool, optional): Whether the environment automatically skips time slots. Defaults to False.
            reward_compactness (bool, optional): Whether to scale rewards based on how tightly observations are scheduled. Defaults to False.
            must_schedule_threshold (int, optional): How short of a start window an observation block must have before it takes preference over others, in minutes. Defaults to 60.
            track_constraint_reasons (bool, optional): Whether to keep track of reasons a timeslot is invalid for each observation. Only used for getting unscheduled reasons. Defaults to False.
        """
        super().__init__()
        
        self.blocks = blocks
        self.num_blocks = len(blocks)
        if type(start_date) == datetime.datetime:
            self.start_date = start_date
        elif type(start_date) == datetime.date:
            self.start_date = datetime.datetime.combine(start_date, datetime.time())
        self.minutes_per_slot = minutes_per_slot
        self.num_days = num_days
        self.subarray_build_time = subarray_build_time
        self.build_time_num_slots = math.ceil(subarray_build_time / minutes_per_slot)
        self.min_slots_between_blocks = math.ceil(MIN_TIME_BETWEEN_SLOTS / self.minutes_per_slot)
        self.unavailable_times = unavailable_times if unavailable_times is not None else []

        self.render_mode = render_mode
        self.terminate_on_invalid_action = terminate_on_invalid_action
        self.get_valid_actions_in_info = get_valid_actions_in_info
        self.skip_impossible_times = skip_impossible_times
        self.reward_compactness = reward_compactness
        self.must_schedule_threshold = math.ceil(must_schedule_threshold / minutes_per_slot)
        self.track_constraint_reasons = track_constraint_reasons
        
        # Ensure slots fit perfectly into one hour
        assert 60 % self.minutes_per_slot == 0
        self.num_slots_per_day = 24*60 // self.minutes_per_slot
        self.num_slots = self.num_days * self.num_slots_per_day # num_slots (for the week) = number of minutes in a week / minutes per slot

        if track_constraint_reasons:
            self.constraint_reasons = np.full((self.num_blocks, self.num_slots), UnscheduledReason.LST_WINDOW, dtype=np.int8)
        else:
            self.constraint_reasons = None

        # Action space: one action for each block, plus one action for "do nothing"
        # Action `i` (where 0 <= i < num_blocks) corresponds to scheduling block `i`.
        # Action `num_blocks` corresponds to doing nothing and advancing time.
        self.action_space = spaces.Discrete(self.num_blocks + 1)

        self.observation_space = spaces.Dict({
            'block_valid_start_times': spaces.MultiBinary((self.num_blocks, self.num_slots)), # second dim = all valid slots that block can start in
            'block_durations': spaces.Box(shape=(self.num_blocks,), high=MAX_BLOCK_HOURS*60, low=0, dtype=np.float32), # 10 hours (10 hours * 60 to get minutes) being the max duration in minutes 
            'block_schedule_statuses': spaces.MultiBinary((self.num_blocks,)), # 1st dim = block, 2nd dim = scheduled (1) or not (0)
            'schedule': spaces.MultiDiscrete(np.full((self.num_blocks, self.num_slots), len(self.ScheduleType))), # 1st dim = block, 2nd dim when the block has been scheduled
            'current_timestep': spaces.Discrete(self.num_slots + 1) # Represents the current time slot
        })

        self._scheduled_idxs = []
        """List of observation indices that already had a scheduled_start_datetime when they were given to the environment (i.e. from a previous run)."""

        self.last_observation: ProposalModel | None = None

        self._init_prescheduled_observation_unavailable_times()
        self._init_unavailable_times()
        self._init_observation_space()

    def _init_unavailable_times(self):
        """Initializes the unavailable time schedule based on the provided unavailable times."""
        self.unavailable_time_schedule = np.zeros((self.num_slots,), dtype=np.int8)
        for unavailable_time in self.unavailable_times:
            start_time_minutes = unavailable_time.start_time.hour*60 + unavailable_time.start_time.minute
            duration_slots = math.ceil(unavailable_time.duration / self.minutes_per_slot)
            unavailable_start_slot = self.num_slots_per_day * unavailable_time.start_day + math.floor(start_time_minutes / self.minutes_per_slot)
            unavailable_end_slot = unavailable_start_slot + duration_slots
            self.unavailable_time_schedule[unavailable_start_slot:unavailable_end_slot] = 1

    def _init_observation_space(self):
        """Initializes or resets all the state variables."""
        self.block_valid_start_times = self._init_block_valid_start_times() 
        self.block_durations = self._init_block_durations() 
        self.schedule_grid = np.zeros((self.num_blocks, self.num_slots), dtype=np.int8)
        self.block_schedule_statuses = np.zeros((self.num_blocks,), dtype=np.int8)
        if not hasattr(self, "has_build_time"):
            self.has_build_time = np.zeros((self.num_blocks,), dtype=np.int8) 
        self.phase_up_times = [
            block.proposal_model.phase_up_time if idx in self._scheduled_idxs else 0
            for idx, block in enumerate(self.blocks)
        ]
        self.current_timestep = 0
        self.earliest_free_time_slot = 0

    def _update_constraint_reason(self, block_idx: int, new_reason: UnscheduledReason, start: int, end: int | None = None):
        """Update the constraint reason for a specific block at a timeslot, or range of timeslots, if it is higher priority.

        Args:
            block_idx (int): Observation block to update the reason for
            new_reason (UnscheduledReason): Reason the observation can't be scheduled at that time
            start (int): Timeslot to update the reason at, or the first timeslot of the range
            end (int | None, optional): End of the range (exclusive). Defaults to None, which only updates the start timeslot.
        """

        if not self.track_constraint_reasons:
            return

        if end is None:
            end = start + 1

        slots = self.constraint_reasons[block_idx, start:end]
        slots[(slots == 0) | (slots > new_reason)] = new_reason

    def _init_prescheduled_observation_unavailable_times(self):
        """Initialise all of the observations that already have scheduled_datetime"""
        self.has_build_time = np.zeros((self.num_blocks,), dtype=np.int8)

        for block_idx, block in enumerate(self.blocks):
            if block.proposal_model.scheduled_start_datetime:
                if block.proposal_model.scheduled_start_datetime != " ":
                    scheduled_start_datetime = parse_utc_datetime(block.proposal_model.scheduled_start_datetime)
                    scheduled_end_datetime = scheduled_start_datetime + datetime.timedelta(seconds=int(block.proposal_model.simulated_duration))
                    build_start_datetime = scheduled_start_datetime - datetime.timedelta(seconds=1800 + block.proposal_model.phase_up_time)

                    start_day = (build_start_datetime - self.start_date).days
                    end_day = (scheduled_end_datetime - self.start_date).days

                    self.unavailable_times.append(UnavailableTime(
                        start_time=build_start_datetime.time(),
                        end_time=scheduled_end_datetime.time(),
                        start_day=start_day,
                        end_day=end_day,
                    ))

                    self._scheduled_idxs.append(block_idx)

                if block.proposal_model.build_time > 0:
                    self.has_build_time[block_idx] = 1


    def _init_preschedule_observations(self):
        for idx in self._scheduled_idxs:
            self.block_schedule_statuses[idx] = 1

    def _init_block_valid_start_times(self):
        """Calculates the valid start time slots for each block based on preferences."""
        
        block_valid_start_times = np.zeros((self.num_blocks, self.num_slots), dtype=np.int8)
        block_last_schedulable_slots: dict[int, list[int]] = {}

        self.__init_sunrise_sunset_nighttime_schedule()

        for i, block in enumerate(self.blocks):

            if block.has_preferred_dates:
                preferred_days = {d.date() for preferred_date_set in block.preferred_dates for d in pd.date_range(start=preferred_date_set[0], end=preferred_date_set[1], freq='D')}
                block_last_schedulable_slots[i] = []
            else:
                preferred_days = set()

            duration_in_slots = math.ceil(block.duration / self.minutes_per_slot)

            # A window can run past midnight, so the day-level reasons below must skip slots the previous day's window opened
            opened_until = 0

            for j in range(self.num_days):
                current_date = self.start_date + datetime.timedelta(days=j)

                # do not add a valid start time if the time is outside of the observation's preferred dates
                if block.has_preferred_dates and not current_date.date() in preferred_days:
                    self._update_constraint_reason(i, UnscheduledReason.PREFERRED_DATES, max(j * self.num_slots_per_day, opened_until), (j + 1) * self.num_slots_per_day)
                    continue

                window_start_time_UTC = lst_to_utc(current_date, block.window_start_time)
                window_end_time_UTC = lst_to_utc(current_date, block.window_end_time)

                preferred_start_minutes = window_start_time_UTC.hour*60 + window_start_time_UTC.minute
                preferred_end_minutes = window_end_time_UTC.hour*60 + window_end_time_UTC.minute

                start_slot = math.ceil(preferred_start_minutes/self.minutes_per_slot)
                end_slot = math.floor(preferred_end_minutes/self.minutes_per_slot)
                
                if start_slot > end_slot and preferred_start_minutes > preferred_end_minutes:
                    end_slot += self.num_slots_per_day
                elif start_slot > end_slot and preferred_start_minutes < preferred_end_minutes:
                    self._update_constraint_reason(i, UnscheduledReason.LST_WINDOW_TOO_NARROW, max(j * self.num_slots_per_day, opened_until), (j + 1) * self.num_slots_per_day)
                    # if ceil/floor causes start_slot to be greater than end_slot
                    # and preferred_start is not greater than preferred_end then
                    # there is no valid start time for the observation
                    continue

                day_offset = j*self.num_slots_per_day
                # A block is valid to start between the start_slot and end_slot
                block_valid_start_times[i, day_offset + start_slot : day_offset + end_slot + 1] = 1
                if self.track_constraint_reasons:
                    self.constraint_reasons[i, day_offset + start_slot : day_offset + end_slot + 1] = 0
                opened_until = day_offset + end_slot + 1

                if block.has_preferred_dates:
                    block_last_schedulable_slots[i].append(min(day_offset + end_slot, self.num_slots - 1))

                # check if block has avoid sunrise/sunset or night time obs constraint before going into loop
                # it won't be necessary to check if the block doesn't have these constraints
                if block.avoid_sunrise_sunset or block.night_observation:

                    # check each valid start time to see if it meets the constraints
                    for slot in range(day_offset + start_slot, min(day_offset + end_slot + 1, self.num_slots)):
                        block_start = slot
                        block_end = slot + duration_in_slots
                        if block.avoid_sunrise_sunset:
                            # if the sunrise/sunset occurs between block_start and block_end then sum >= 1
                            if self.sunrise_sunset_schedule[block_start:block_end].sum() >= 1:
                                block_valid_start_times[i, slot] = 0
                                self._update_constraint_reason(i, UnscheduledReason.SUNRISE_SUNSET, slot)
                
                        if block.night_observation:
                            # if the duration of the block is not completely in the night time then it
                            # doesn't meet night time constraint
                            if self.night_time_schedule[block_start:block_end].sum() != duration_in_slots:
                                block_valid_start_times[i, slot] = 0
                                self._update_constraint_reason(i, UnscheduledReason.NIGHT_OBSERVATION, slot)

            # Check if observation goes past the timetable end
            block_valid_start_times[i, max(0, self.num_slots - duration_in_slots + 1): self.num_slots] = 0
            self._update_constraint_reason(i, UnscheduledReason.PAST_END, max(0, self.num_slots - duration_in_slots + 1), self.num_slots)
                
        # add unavailable times
        for unavailable_time in self.unavailable_times:
            start_time_minutes = unavailable_time.start_time.hour*60 + unavailable_time.start_time.minute
            duration_slots = math.ceil(unavailable_time.duration / self.minutes_per_slot)
            unavailable_start_slot = self.num_slots_per_day * unavailable_time.start_day + math.floor(start_time_minutes / self.minutes_per_slot)
            unavailable_end_slot = unavailable_start_slot + duration_slots

            for i, block in enumerate(self.blocks):
                # have to take into account the duration of each block

                duration_in_slots = math.ceil(block.duration / self.minutes_per_slot)
                block_valid_start_times[i, max(0, unavailable_start_slot - duration_in_slots + 1):unavailable_end_slot] = 0
                self._update_constraint_reason(i, UnscheduledReason.UNAVAILABLE, max(0, unavailable_start_slot - duration_in_slots + 1), unavailable_end_slot)

        self._timesteps_until_end_of_next_start_window = np.full((self.num_blocks, self.num_slots), -1)

        # check for observations that MUST be scheduled at a specific time
        for block_idx in block_last_schedulable_slots.keys():
            time_until_must_schedule = -1
            for i in range(self.num_slots - 1, -1, -1):
                if i in block_last_schedulable_slots[block_idx]:
                    time_until_must_schedule = 0
                elif time_until_must_schedule != -1:
                    time_until_must_schedule += 1
                self._timesteps_until_end_of_next_start_window[block_idx, i] = time_until_must_schedule

        # Remove any unscheduled reasons for timeslots that are actually valid
        if self.track_constraint_reasons:
            self.constraint_reasons[block_valid_start_times == 1] = 0

        return block_valid_start_times

    def timesteps_left_until_unschedulable(self, block_idx):
        """How many timesteps until the last timestep this block can be scheduled."""

        return self._timesteps_until_end_of_next_start_window[block_idx, self.current_timestep]

    def must_schedule_before(self, block_id: int, timestep: int) -> int:
        """How many timesteps from the timestep until the block must be chosen to still fit in its next start window,
        assuming it needs building and phase-up time.

        Args:
            block_id (int): The ID of the observation block.
            timestep (int): The timestep to count from.

        Returns:
            int: The number of timesteps, negative if the block can't make its next start window.
        """
        return (
            self._timesteps_until_end_of_next_start_window[block_id, timestep]
            - self.build_time_num_slots
            - self._get_phase_up_slots(block_id)
        )

    def _init_block_durations(self):
        """Initializes the durations for each block."""
        block_durations = np.zeros((self.num_blocks,), dtype=np.float32)
        for i, block in enumerate(self.blocks):
            block_durations[i] = block.duration
        return block_durations
    
    def __init_sunrise_sunset_nighttime_schedule(self):
        """Initializes the nighttime and sunrise/sunset avoidance schedules.
        """

        self.night_time_schedule = np.zeros((self.num_slots), dtype=np.int8)
        self.sunrise_sunset_schedule = np.zeros((self.num_slots), dtype=np.int8)

        sunrise_sunset_times = get_UTC_sunrise_sunset_times(self.start_date, self.num_days)

        for j in range(self.num_days):
            sunrise_time = sunrise_sunset_times[j]['sunrise']
            sunset_time = sunrise_sunset_times[j]['sunset']
            sunrise_time_minutes = sunrise_time.hour*60 + sunrise_time.minute
            sunset_time_minutes = sunset_time.hour*60 + sunset_time.minute

            sunrise_slot = math.floor(sunrise_time_minutes/self.minutes_per_slot)
            sunset_slot = math.ceil(sunset_time_minutes/self.minutes_per_slot)

            day_offset = j*self.num_slots_per_day

            # init the night times
            self.night_time_schedule[day_offset:day_offset+sunrise_slot] = 1
            self.night_time_schedule[day_offset+sunset_slot:day_offset+self.num_slots_per_day] = 1

            # init the sunrise and sunset times
            self.sunrise_sunset_schedule[day_offset+sunrise_slot] = 1
            self.sunrise_sunset_schedule[day_offset+sunset_slot] = 1

    def _get_obs(self):
        """
        Helper function to construct the observation dictionary from the current state.
        This now matches the defined observation_space.
        """
        return {
            'block_valid_start_times': self.block_valid_start_times.copy(),
            'block_durations': self.block_durations.copy(),
            'block_schedule_statuses': self.block_schedule_statuses.copy(),
            'schedule': self.schedule_grid.copy(),
            'current_timestep': self.current_timestep,
        }

    def _get_info(self, done):
        """
        Helper function to provide auxiliary diagnostic information.

        Args:
            done (bool): Whether the episode has terminated or been truncated.
        """
        info = {
            "current_timestep": self.current_timestep,
            "tasks_scheduled": int(np.sum(self.block_schedule_statuses)),
            "total_tasks": self.num_blocks,
        }
    
        if self.get_valid_actions_in_info and not done:
                info["valid_actions"] = self._get_possible_actions()
        
        return info
    
    def _get_possible_actions(self) -> list[int]:
        """
        Helper function to get a list of valid actions for the current timestep.

        Returns:
            list[int]: List of valid action indices.
        """
        
        possible_actions = []

        for block_id in range(self.num_blocks):
            is_unscheduled = self.block_schedule_statuses[block_id] == 0
            is_valid_start = (
                self.block_valid_start_times[block_id, self.current_timestep] == 1
            )

            if is_unscheduled and is_valid_start and self._enough_time_for_building_subarray(block_id):
                possible_actions.append(block_id)

        possible_actions.append(self.num_blocks)  # Append "do nothing"

        return possible_actions
    
    def _must_build_subarray(self, block_id: int) -> bool:
        """Use the shared build check for the given observation block.

        Args:
            block_id (int): The ID of the observation block.

        Returns:
            bool: True if the subarray must be built, False otherwise.
        """
        return self._requires_build(block_id, self.last_observation)

    def _requires_build(self, block_id: int, previous_observation: ProposalModel | None) -> bool:
        """Check whether the subarray must be built for the block after the previous observation.

        Args:
            block_id (int): The ID of the observation block.
            previous_observation (ProposalModel | None): The observation scheduled before it, or None if there isn't one.

        Returns:
            bool: True if the subarray must be built, False otherwise.
        """
        block = self.blocks[block_id]
        current = block.proposal_model if block.config is not None else None
        return build_block.requires_build(previous_observation, current)
    
    def _get_phase_up_time(self, block_id: int) -> int:
        """Return phase-up time based on the block's instrument product.

        Args:
            block_id (int): The ID of the observation block.

        Returns:
            int: Phase-up time in seconds, or zero when it is not required.
        """
        instrument_product = self.blocks[block_id].proposal_model.instrument_product
        return phase_up.PHASE_UP_DURATION if phase_up.requires_phase_up(instrument_product) else 0

    def _get_phase_up_slots(self, block_id: int) -> int:
        """Return the number of timeslots needed for the block's phase-up, or zero when it is not required."""
        return math.ceil(self._get_phase_up_time(block_id) / (60 * self.minutes_per_slot))

    def preparation_slots(self, block_id: int, previous_observation: ProposalModel | None) -> tuple[int, int]:
        """Return the build and phase-up timeslots needed before the block can start.

        Args:
            block_id (int): The ID of the observation block.
            previous_observation (ProposalModel | None): The observation scheduled before it, or None if there isn't one.

        Returns:
            tuple[int, int]: Build timeslots and phase-up timeslots.
        """
        build_slots = self.build_time_num_slots if self._requires_build(block_id, previous_observation) else 0
        return build_slots, self._get_phase_up_slots(block_id)

    def preparation_reason(
        self,
        block_id: int,
        timestep: int,
        earliest_free_time_slot: int,
        previous_observation: ProposalModel | None,
        unavailable_time_schedule: np.ndarray,
    ) -> UnscheduledReason | None:
        """Check that build and phase-up time fit before the block starts at the timestep.

        Args:
            block_id (int): The ID of the observation block.
            timestep (int): The timestep the block would start at.
            earliest_free_time_slot (int): The first timeslot after the previous block.
            previous_observation (ProposalModel | None): The observation scheduled before it, or None if there isn't one.
            unavailable_time_schedule (np.ndarray): 1 where the telescope is unavailable.

        Returns:
            UnscheduledReason | None: NO_GAP or NO_TIME_FOR_*, or None if preparation fits.
        """
        build_slots, phase_up_slots = self.preparation_slots(block_id, previous_observation)
        preparation_slots = build_slots + phase_up_slots

        if preparation_slots == 0:
            if timestep - earliest_free_time_slot >= self.min_slots_between_blocks:
                return None
            return UnscheduledReason.NO_GAP

        preparation_start = timestep - preparation_slots
        # Checked before unavailable time, which also keeps a negative preparation_start from wrapping the slice
        if preparation_start >= earliest_free_time_slot and not unavailable_time_schedule[preparation_start:timestep].any():
            return None

        if build_slots and phase_up_slots:
            return UnscheduledReason.NO_TIME_FOR_BUILD_AND_PHASE_UP
        if build_slots:
            return UnscheduledReason.NO_TIME_FOR_BUILD
        return UnscheduledReason.NO_TIME_FOR_PHASE_UP

    def _enough_time_for_building_subarray(self, block_id: int) -> bool:
        """Check that build and phase-up time fit before the current timestep.

        Args:
            block_id (int): The ID of the observation block.

        Returns:
            bool: True if preparation fits without overlapping another block or unavailable time.
        """
        return self.preparation_reason(
            block_id,
            self.current_timestep,
            self.earliest_free_time_slot,
            self.last_observation,
            self.unavailable_time_schedule,
        ) is None


    def reset(self, seed=None, options=None):
        """
        Important: the observation must be a numpy array (or dict of them)
        and the info must be a python dict.
        """
        super().reset(seed=seed)
        self._init_observation_space()
        self._init_preschedule_observations() 

        self.last_observation = None

        observation = self._get_obs()
        info = self._get_info(False)

        return observation, info

    def step(self, action):
        """
        Applies an action, calculates reward, and returns the next state.
        """
        reward = 0

        if self.unavailable_time_schedule[self.current_timestep] == 1:
            self.last_observation = None # always build after unavailable time
        
        # Action `num_blocks` is the "do nothing" action
        is_do_nothing_action = (action == self.num_blocks)

        if is_do_nothing_action:
            # Advance time by one slot
            self.current_timestep += 1
            reward = 0 # No reward or penalty for waiting
        else:
            block_id = action
            
            # --- Apply the action to the environment ---
            # 1. Check if the action is valid
            is_already_scheduled = self.block_schedule_statuses[block_id] == 1
            is_valid_start_time = self.block_valid_start_times[block_id, self.current_timestep] == 1
            
            duration_in_slots = math.ceil(self.block_durations[block_id] / self.minutes_per_slot)
            # Check if there's enough time left in the day/week to schedule it
            is_enough_time = (self.current_timestep + duration_in_slots) <= self.num_slots

            if is_already_scheduled:
                reward = -10 # Heavy penalty for trying to schedule a completed task
            elif not is_valid_start_time:
                reward = -5 # Penalty for trying to schedule outside the preferred window
            elif not is_enough_time:
                reward = -5 # Penalty for trying to schedule when there is not enough time
            elif not self._enough_time_for_building_subarray(block_id):
                reward = -5 # Penalty for trying to schedule when there is not enough time to build the subarray
            else:
                # 2. Update the state
                # Mark the slots as occupied on the schedule grid
                self.schedule_grid[block_id, self.current_timestep:self.current_timestep + duration_in_slots] = self.ScheduleType.OBSERVATION.value

                # Reserve build, then phase-up, then the observation.
                self.phase_up_times[block_id] = self._get_phase_up_time(block_id)
                phase_up_slots = math.ceil(self.phase_up_times[block_id] / (60 * self.minutes_per_slot))
                phase_up_start = self.current_timestep - phase_up_slots
                self.schedule_grid[block_id, phase_up_start:self.current_timestep] = self.ScheduleType.PHASE_UP.value

                if self._must_build_subarray(block_id):
                    self.has_build_time[block_id] = 1
                    self.schedule_grid[block_id, phase_up_start - self.build_time_num_slots:phase_up_start] = self.ScheduleType.BUILD_TIME.value

                block = self.blocks[block_id]
                self.last_observation = block.proposal_model if block.config is not None else None
                
                # Update the schedule status for this block
                self.block_schedule_statuses[block_id] = 1

                if self.reward_compactness:
                    reward = duration_in_slots * 3 / (0.5 * (self.current_timestep - self.earliest_free_time_slot) + 1)
                else:
                    reward = 10 # Just give a flat reward
                
                # Advance time to the end of the scheduled block
                self.current_timestep += duration_in_slots
                
                self.earliest_free_time_slot = self.current_timestep

        # Skip forwards if all of the observations either cannot be scheduled now or have already been scheduled
        if self.skip_impossible_times:
            while (
                self.current_timestep < self.num_slots - 1  # stop before the last time slot to avoid index errors
                and np.sum(
                    np.logical_and( # skip if all blocks are either:
                        self.block_valid_start_times[:, self.current_timestep], # - unschedulable at the current time
                        np.logical_not(self.block_schedule_statuses),   # - or already scheduled
                    )
                ) <= 0
            ) or self.unavailable_time_schedule[self.current_timestep] == 1 if self.current_timestep < self.num_slots else False: # or skip if the telescope is unavailable
                if self.unavailable_time_schedule[self.current_timestep] == 1:
                    self.last_observation = None # always build after unavailable time
                self.current_timestep += 1

        # --- Determine if the episode is done ---
        terminated = (np.sum(self.block_schedule_statuses) == self.num_blocks)
        truncated = self.current_timestep >= self.num_slots - 1

        if self.terminate_on_invalid_action and reward < 0:
            terminated = True

        # --- Get the next observation and info ---
        observation = self._get_obs()
        info = self._get_info(done=terminated or truncated)

        """
        Note: 
        We can probably use action masking (have to use algorithms that are compatible with masking such "MaskablePPO')
        to stop agent from scheduling an observation that has already been scheduled. This will also help with having 
        having empty observations (ie padding)
        """

        return observation, reward, terminated, truncated, info

    def render(self):
        """
        Visualize the environment.
        """
        if self.render_mode == 'human':
            logger.debug("-" * 50)
            logger.debug(f"Env Config: Reward Compactness = {self.reward_compactness}, Skip Impossible Times = {self.skip_impossible_times}")
            logger.debug(f"Current Timestep: {self.current_timestep} / {self.num_slots-1}")

            current_minutes = self.current_timestep*self.minutes_per_slot
            logger.debug(f"Current Time: {current_minutes//60:02d}h{current_minutes%60:02d}")

            logger.debug(f"Scheduled Status: {self.block_schedule_statuses}")
            if self.current_timestep < self.num_slots:
                logger.debug(f"Valid Actions: {self._get_possible_actions()}")
                rewards = {a: round(math.ceil(self.block_durations[a] / self.minutes_per_slot) * 3 / (0.5 * (self.current_timestep - self.earliest_free_time_slot) + 1), 2) if self.reward_compactness else 10 for a in self._get_possible_actions() if a != self.num_blocks}
                logger.debug(f"Available Rewards: {rewards}")
            logger.debug("Current Schedule:")
            # print sunset/sunrise/night times
            time_string = ""
            for t in range(self.num_slots):
                if t == self.current_timestep:
                    time_string += '│'
                if self.sunrise_sunset_schedule[t] == 1:
                    time_string += '\033[0;38;2;0;0;179;49m' + '█' + '\033[00m' # Sunrise/sunset is dark blue
                elif self.night_time_schedule[t] == 1:
                    time_string += '\033[30m' + '█' + '\033[00m' # Night time is black
                else:
                    time_string += '\033[0;38;2;153;204;255;49m' + '█' + '\033[00m' # Day time is light blue
            logger.debug(f"             [{time_string}]")
            # A simple text-based Gantt chart
            for i in range(self.num_blocks):
                # Build a string representation for the schedule of each block
                if np.any(self.block_valid_start_times[i]):
                    schedule_str = ""
                    for timestep, (block_schedule, valid_start_time) in enumerate(zip(self.schedule_grid[i], self.block_valid_start_times[i])):
                        if timestep == self.current_timestep:
                            schedule_str += '│'
                        if self.unavailable_time_schedule[timestep] == 1:
                            schedule_str += '\033[31m' + 'X' + '\033[00m' # Unavailable time is red
                        elif block_schedule == self.ScheduleType.OBSERVATION.value:
                            if self.blocks[i].night_observation:
                                schedule_str += '\033[35m' + '▉' + '\033[00m' # Night observation is purple
                            else:
                                schedule_str += '\033[33m' + '▉' + '\033[00m' # Day observation is yellow
                        elif block_schedule == self.ScheduleType.BUILD_TIME.value:
                            schedule_str += '\033[36m' + '▉' + '\033[00m' # Build time is blue
                        elif block_schedule == self.ScheduleType.PHASE_UP.value:
                            schedule_str += 'P'
                        elif valid_start_time == 1:
                            schedule_str += '/'
                        else:
                            schedule_str += '.'

                    logger.debug(f"  Block {i:>3}: [{schedule_str}] | {self.timesteps_left_until_unschedulable(i)}")
            logger.debug("-" * 50)

    def draw_usage(self):
        usage_array = np.sum(self.schedule_grid, axis=0)
        usage = np.sum(usage_array == 1)
        available_slots = np.count_nonzero(np.where(np.sum(self.block_valid_start_times, axis=0) > 0))
        logger.info(f"Total usage (excl. preparation time): {usage}/{available_slots} ({(usage/available_slots)*100:.2f}%)")
        final_str = ""
        for i, s in enumerate(usage_array):
            if self.unavailable_time_schedule[i] == 1:
                final_str += 'X'
            elif s == self.ScheduleType.OBSERVATION.value:
                final_str += '▉'
            elif s == self.ScheduleType.BUILD_TIME.value:
                final_str += '▒'
            elif s == self.ScheduleType.PHASE_UP.value:
                final_str += 'P'
            else:
                final_str += '.'
        logger.info(f"Usage over time: [{final_str}]")
        logger.info("Legend: ▉ = Observation, ▒ = Build Time, P = Phase-up, X = Unavailable, . = Free")

    def close(self):
        """
        Clean up any resources.
        """
        if self.render_mode == 'human':
            self.draw_usage()

    def export_schedule(self, id=0) -> list[ProposalModel]:
        """
        Exports the current schedule as a list of ProposalModel.

        Args:
            id (int): The id of the timetable being exported. Defaults to 0.

        Returns:
            list[ProposalModel]: The exported timetable as a list of Proposal Model.
        """

        proposals = [
            ProposalModel(
                id=block.proposal_model.id,
                description=block.proposal_model.description,
                proposal_id=block.proposal_model.proposal_id,
                owner_email=block.proposal_model.owner_email,
                instrument_product=block.config["product"] if block.config is not None else "",
                instrument_integration_time=block.proposal_model.instrument_integration_time,
                instrument_band=block.config["instrument_band"] if block.config is not None else "",
                instrument_pool_resources=str(block.config["instrument_pool_resources"] if block.config is not None else set()),
                instrument_center_freq=block.proposal_model.instrument_center_freq,
                lst_start=block.window_start_time.strftime("%H:%M"),
                lst_start_end=block.window_end_time.strftime("%H:%M"),
                simulated_duration=block.proposal_model.simulated_duration,
                night_obs="yes" if block.night_observation else "no",
                avoid_sunrise_sunset="yes" if block.avoid_sunrise_sunset else "no",
                minimum_antennas=block.proposal_model.minimum_antennas,
                general_comments=block.proposal_model.general_comments,
                preferred_dates_start_date=block.proposal_model.preferred_dates_start_date,
                preferred_dates_end_date=block.proposal_model.preferred_dates_end_date,
                build_time=self.subarray_build_time * 60 if self.has_build_time[idx] else 0,
                phase_up_time=self.phase_up_times[idx],
                scheduled_start_datetime=self.get_scheduled_start_time(idx),
                scheduling_run=block.proposal_model.scheduling_run,
            )
            for idx, block in enumerate(self.blocks)
        ]
        return proposals

    def get_scheduled_start_time(self, block_idx: int) -> str:
        """Get the scheduled start time of a block, or empty if not scheduled."""
        if self.block_schedule_statuses[block_idx] == 1:
            if block_idx in self._scheduled_idxs:
                return self.blocks[block_idx].proposal_model.scheduled_start_datetime
            else:
                return format_utc_datetime(self.start_date + datetime.timedelta(minutes=int(np.where(self.schedule_grid[block_idx] == self.ScheduleType.OBSERVATION.value)[0][0]*self.minutes_per_slot)))
        else:
            return ""

    gym.register(
        id='SKAScheduling-v1',
        entry_point='environment:AutoSchedulerEnv',
    )


if __name__ == '__main__':
    # --- Environment Testing Loop ---
    
    # Define some sample blocks for testing
    observation_blocks = [
        ObservationBlock(
            window_start_time=datetime.time(9, 0),
            window_end_time=datetime.time(17, 0),
            duration=120,
            night_observation=False,
            avoid_sunrise_sunset=False, 
            proposal_model={
                "id": "20241008142031",
                "description": " Event 2: Ice, Epoch 19, s-Band",
                "proposal_id": "SCI-20230907-AH-01",
                "owner_email": "test1@gmail.com",
                "instrument_product": "c856M4k",
                "instrument_integration_time": "2",
                "instrument_band": "l",
                "instrument_pool_resources": "bluse,cbf,fbfuse,sdp,tuse",
                "instrument_center_freq": "",
                "lst_start": "12:00",
                "lst_start_end": "15:00",
                "simulated_duration": "1090",
                "night_obs": "no",
                "avoid_sunrise_sunset": "no",
                "minimum_antennas": "58",
                "general_comments": "None",
                "preferred_dates_start_date": ["2025-01-15"],
                "preferred_dates_end_date": ["2025-02-08"],
                "scheduled_start_datetime": "2025-01-15T04:44:02Z",
                "build_time": 1800
            },
            priority=0,
            preferred_dates=None,
            config=None,
        ),
        ObservationBlock(
            window_start_time=datetime.time(0, 0),
            window_end_time=datetime.time(23, 59),
            duration=180,
            night_observation=False,
            avoid_sunrise_sunset=True,
            proposal_model={
                "id": "20241008142032",
                "description": "Test 2 L-Band",
                "proposal_id": "SCI-20230907-AH-01",
                "owner_email": "test2@gmail.com",
                "instrument_product": "c856M4k",
                "instrument_integration_time": "2",
                "instrument_band": "l",
                "instrument_pool_resources": "bluse,cbf,fbfuse,sdp,tuse",
                "instrument_center_freq": "",
                "lst_start": "12:00",
                "lst_start_end": "15:00",
                "simulated_duration": "1090",
                "night_obs": "no",
                "avoid_sunrise_sunset": "no",
                "minimum_antennas": "58",
                "general_comments": "None",
                "preferred_dates_start_date": [
                    "2025-01-15"
                ],
                "preferred_dates_end_date": [
                    "2025-02-08"
                ],
                "scheduled_start_datetime": "2025-01-15T04:44:02Z",
                "build_time": 1800
            },
            priority=1,
            preferred_dates=None,
            config=None,
        ),
        ObservationBlock(
            window_start_time=datetime.time(12, 25),
            window_end_time=datetime.time(12, 45),
            duration=60,
            night_observation=False,
            avoid_sunrise_sunset=False,
            proposal_model={
                "id": "20241008142033",
                "description": "Test 3 L-Band",
                "proposal_id": "SCI-20230907-AH-01",
                "owner_email": "test3@gmail.com",
                "instrument_product": "c856M4k",
                "instrument_integration_time": "2",
                "instrument_band": "l",
                "instrument_pool_resources": "bluse,cbf,fbfuse,sdp,tuse",
                "instrument_center_freq": "",
                "lst_start": "12:00",
                "lst_start_end": "15:00",
                "simulated_duration": "1090",
                "night_obs": "no",
                "avoid_sunrise_sunset": "no",
                "minimum_antennas": "58",
                "general_comments": "None",
                "preferred_dates_start_date": [
                    "2025-01-15"
                ],
                "preferred_dates_end_date": [
                    "2025-02-08"
                ],
                "scheduled_start_datetime": "2025-01-15T04:44:02Z",
                "build_time": 1800
            },
            priority=0,
            preferred_dates=None,
            config=None,
        ),
        ObservationBlock(
            window_start_time=datetime.time(12, 0),
            window_end_time=datetime.time(8, 0),
            duration=60,
            night_observation=False,
            avoid_sunrise_sunset=False,
            proposal_model={
                "id": "20241008142034",
                "description": "Test 4 L-Band",
                "proposal_id": "SCI-20230907-AH-01",
                "owner_email": "test4@gmail.com",
                "instrument_product": "c856M4k",
                "instrument_integration_time": "2",
                "instrument_band": "l",
                "instrument_pool_resources": "bluse,cbf,fbfuse,sdp,tuse",
                "instrument_center_freq": "",
                "lst_start": "12:00",
                "lst_start_end": "15:00",
                "simulated_duration": "1090",
                "night_obs": "no",
                "avoid_sunrise_sunset": "no",
                "minimum_antennas": "58",
                "general_comments": "None",
                "preferred_dates_start_date": [
                    "2025-01-15"
                ],
                "preferred_dates_end_date": [
                    "2025-02-08"
                ],
                "scheduled_start_datetime": "2025-01-15T04:44:02Z",
                "build_time": 1800
            },
            priority=1,
            preferred_dates=None,
            config=None,
        ),
    ]


    # Instantiate the environment
    env = AutoSchedulerEnv(
        blocks=observation_blocks,
        start_date=datetime.datetime(2026, 1, 5),
        minutes_per_slot=60, # Each slot is 1 hour
        num_days=2, # Test with a single day for simplicity
        skip_impossible_times=True,
        reward_compactness=True,
    )

    # Reset the environment to get the initial state
    obs, info = env.reset()
    done = False
    step_count = 0

    logger.info("--- Starting Manual Environment Test ---")

    while not done:
        # Render the current state
        env.render()
        
        # Display key parts of the observation
        logger.info(f"Step: {step_count}")
        logger.info(f"Current Observation (Scheduled Status): {obs['block_schedule_statuses']}")
        
        # Prompt user for an action
        # Actions 0, 1, 2 for blocks. Action 3 for 'do nothing'.
        action_prompt = (f"Enter action (0-{env.num_blocks - 1} to schedule a block, "
                         f"{env.num_blocks} to wait): ")
        
        try:
            action_input = input(action_prompt)
            action = int(action_input)
            if not (0 <= action < env.action_space.n):
                logger.warning(f"Invalid action. Please choose between 0 and {env.action_space.n - 1}.")
                continue
        except ValueError:
            logger.warning("Invalid input. Please enter a number.")
            continue

        # Take a step in the environment
        obs, reward, terminated, truncated, info = env.step(action)
        done = terminated or truncated
        step_count += 1

        # Print the results of the action
        logger.info(f"\nAction Taken: {action}")
        logger.info(f"Reward: {reward}")
        logger.info(f"Info: {info}")
        logger.info(f"Terminated: {terminated}, Truncated: {truncated}\n")

    logger.info("--- Episode Finished ---")
    env.render() # Show the final state
    env.close()
