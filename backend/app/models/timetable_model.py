from pydantic import BaseModel, ConfigDict
from .proposal_model import ProposalModel


class CreateTimetableModel(BaseModel):
    """Request model for creating a timetable."""

    start_date: str
    end_date: str
    proposals: list[ProposalModel]
    maintenance_on: bool
    scheduling_method: str = (
        "genetic_algorithm"  # "genetic_algorithm" or "reinforcement_learning"
    )
    created_by: str
    csv_filename: str
    date_created: str = ""
    date_modified: str = ""


class TimetableModel(CreateTimetableModel):
    """Model representing a timetable."""

    id: int
    name: str

    model_config = ConfigDict(from_attributes=True)


class RenameTimetableRequest(BaseModel):
    """Request to rename a timetable."""

    timetable_name: str
