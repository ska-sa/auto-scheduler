from pydantic import BaseModel, Field
from typing import List, Optional

from .unavailable_time_model import UnavailableTimeModel
from .timetable_model import TimetableModel

class ScheduleRequest(BaseModel):
    """Request model for scheduling observations."""
    timetable: TimetableModel = Field(..., description="Timetable model containing proposals to schedule")
    sort_fields: List[str] = Field(
        default=['priority', 'night_observation', 'avoid_sunrise_sunset', 'duration'],
        description="Fields to sort by (prefix with '-' for descending order)"
    )
    start_date: Optional[str] = Field(
        default=None,
        description="Start date for scheduling in YYYY-MM-DD format (defaults to timetable start_date)"
    )
    minutes_per_slot: int = Field(default=5, description="Minutes per scheduling slot")
    num_days: int = Field(default=1, description="Number of days to schedule for")
    subarray_build_time: int = Field(default=30, description="Subarray build time in minutes")
    skip_impossible_times: bool = Field(default=True, description="Skip impossible time slots automatically")
    unavailable_times: List[UnavailableTimeModel] = Field(default=[], description="List of unavailable time periods")
    
