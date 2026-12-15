from datetime import datetime
from enum import IntEnum

from pydantic import BaseModel


class UnscheduledReason(IntEnum):
    """Represents the reason an observation wasn't scheduled."""

    # Constraints (not reliant on other observations)
    PREFERRED_DATES = 1
    LST_WINDOW_TOO_NARROW = 2
    LST_WINDOW = 3
    PAST_END = 4
    NIGHT_OBSERVATION = 5
    SUNRISE_SUNSET = 6
    UNAVAILABLE = 7
    NO_TIME_FOR_BUILD = 8
    NO_TIME_FOR_PHASE_UP = 9
    NO_TIME_FOR_BUILD_AND_PHASE_UP = 10

    # Schedule issues (only occur when observations interfere with each other)
    HIGHER_RANKED = 11
    BUSY = 12
    HELD_BACK = 13
    NO_GAP = 14


class UnscheduledReasonRange(BaseModel):
    """Represents a continuous range of timeslots that share an unscheduled reason.
    If a reason is related to another observation (e.g. a clash) the id of that observation
    goes in `related_observation_id`."""

    reason: UnscheduledReason
    start_datetime: datetime
    end_datetime: datetime
    related_observation_id: str | None = None


class StartWindow(BaseModel):
    """Represents a continuous range of timeslots the observation's LST window and preferred dates let it start in."""

    start_datetime: datetime
    end_datetime: datetime


class UnscheduledReasons(BaseModel):
    """The reasons an unscheduled observation couldn't start at each timeslot, and the windows it could have started in."""

    start_windows: list[StartWindow]
    reasons: list[UnscheduledReasonRange]
