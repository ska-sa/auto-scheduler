from pydantic import BaseModel


class ResourceAvailability(BaseModel):
    """
    Represents availability of telescope resources
    """
    instrument_pool_resources: list[str]
    minimum_antennas: int
    instrument_band: list[str]
