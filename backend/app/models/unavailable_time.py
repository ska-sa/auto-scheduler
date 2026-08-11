from datetime import datetime
from pydantic import BaseModel


class UnavailableTime(BaseModel):
    """
    Represents a period of time during which observations cannot be scheduled (e.g. maintenance, flight arrivals/departures, blackout windows).
    """
    start_datetime: datetime
    end_datetime: datetime
    label: str
