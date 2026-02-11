import os
import httpx
from typing import List, Optional
from pydantic import BaseModel, Field
from model import TimetableModel


class ScheduleRequest(BaseModel):
    """Request model for scheduling observations."""
    timetable: TimetableModel = Field(..., description="Timetable model containing proposals to schedule")
    sort_fields: List[str] = Field(
        default=['-has_preferred_dates', 'priority', '-night_observation', '-avoid_sunrise_sunset', '-duration'],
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
    maintenance_on: bool = Field(default=False, description="Unschedulable maintenance on Wednesdays")


async def call_rl_backend(schedule_request: ScheduleRequest, rl_backend_url: str = None) -> TimetableModel:
    """
    Calls the reinforcement learning backend to generate a timetable.

    Args:
        schedule_request (ScheduleRequest): The scheduling request containing timetable and parameters.
        rl_backend_url (str): The base URL of the RL backend service. If not provided, uses RL_BACKEND_URL env var or defaults to http://localhost:8001

    Returns:
        TimetableModel: The scheduled timetable returned from the RL backend.

    Raises:
        httpx.HTTPError: If the request to the RL backend fails.
    """
    if rl_backend_url is None:
        rl_backend_url = os.getenv("RL_BACKEND_URL", "http://localhost:8001")
    
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{rl_backend_url}/schedule",
            json=schedule_request.model_dump(),
            timeout=6000.0
        )
        response.raise_for_status()
        return TimetableModel(**response.json().get('timetable'))
