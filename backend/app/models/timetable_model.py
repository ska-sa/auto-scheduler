from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator
from .proposal_model import ProposalModel
from .unavailable_time_model import UnavailableTimeModel

TimetableVisibility = Literal["Yes", "No"]


class TimetableStatus(str, Enum):
    """Enumeration for timetable status."""

    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"


class CreateTimetableModel(BaseModel):
    """Request model for creating a timetable."""

    start_date: str
    end_date: str
    is_public: TimetableVisibility = "No"
    proposals: list[ProposalModel]
    unavailable_times: list[UnavailableTimeModel] = []
    scheduling_method: str = (
        "genetic_algorithm"  # "genetic_algorithm" or "reinforcement_learning"
    )
    created_by: str
    csv_filenames: list[str] = Field(default_factory=list)
    date_created: str = ""
    date_modified: str = ""

    @field_validator("csv_filenames", mode="before")
    @classmethod
    def convert_csv_filenames_to_list(cls, value):
        """Convert filenames stored by older timetables to a list."""
        if isinstance(value, str):
            return [value] if value else []
        return value or []


class TimetableModel(CreateTimetableModel):
    """Model representing a timetable."""

    id: int
    name: str
    status: TimetableStatus = TimetableStatus.PENDING

    model_config = ConfigDict(from_attributes=True)


class RenameTimetableRequest(BaseModel):
    """Request to rename a timetable."""

    timetable_name: str


class UpdateTimetableVisibilityRequest(BaseModel):
    """Request to make a timetable public or private."""

    is_public: TimetableVisibility
