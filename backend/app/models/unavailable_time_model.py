from pydantic import BaseModel


class UnavailableTimeModel(BaseModel):
    """
    Represents a period of time during which observations cannot be scheduled (e.g. maintenance, flight arrivals/departures, blackout windows).
    """
    start_datetime: str
    end_datetime: str
    label: str
