from pydantic import BaseModel, ConfigDict
from datetime import time


class ProposalModel(BaseModel):
    """Model representing a proposal."""

    id: str
    description: str
    proposal_id: str
    owner_email: str
    instrument_product: str
    instrument_integration_time: str
    instrument_band: str
    instrument_pool_resources: str
    instrument_center_freq: str
    lst_start: str
    lst_start_end: str
    simulated_duration: str
    night_obs: str
    avoid_sunrise_sunset: str
    minimum_antennas: str
    general_comments: str
    preferred_dates_start_date: list[str] = []
    preferred_dates_end_date: list[str] = []
    scheduled_start_datetime: str
    build_time: int = 0


class CreateTimetableModel(BaseModel):
    """Request model for creating a timetable."""

    start_date: str
    end_date: str
    proposals: list[ProposalModel]
    maintenance_on: bool
    scheduling_method: str = (
        "genetic_algorithm"  # "genetic_algorithm" or "reinforcement_learning"
    )


class TimetableModel(CreateTimetableModel):
    """Model representing a timetable."""

    id: int
    name: str

    model_config = ConfigDict(from_attributes=True)


class RenameTimetableRequest(BaseModel):
    """Request to rename a timetable."""

    timetable_name: str


class LSTWindowUtilization(BaseModel):
    start: time
    end: time
    # Note that these values are in seconds
    day_scheduled: int
    day_duration: int
    night_scheduled: int
    night_duration: int
