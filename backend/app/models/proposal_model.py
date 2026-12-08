from pydantic import BaseModel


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
    phase_up_time: int = 0  # Seconds; zero when phase-up is not required.
    scheduling_run: int | None = None  # Heuristic run it was scheduled in, or added in if unscheduled; None if never heuristic-scheduled.
