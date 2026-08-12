from pydantic import BaseModel
from datetime import time


class LSTWindowUtilization(BaseModel):
    """Model representing the utilization of a Local Sidereal Time (LST) window."""

    start: time
    end: time
    # Note that these values are in seconds
    day_scheduled: int
    day_duration: int
    day_unavailable: int
    night_scheduled: int
    night_duration: int
    night_unavailable: int
