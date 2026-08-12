import pytest
from datetime import datetime, date, time
from ...models.proposal import Proposal

@pytest.mark.parametrize(
    "proposed_start_datetime, expected_result",
    [
        (datetime(2025, 4, 27, 22, 0, 0), False),  # Before preferred date range
        (datetime(2025, 4, 29, 19, 0, 0), True),   # Within preferred date range
        (datetime(2025, 4, 30, 20, 0, 0), True),   # Within preferred date range
        (datetime(2025, 5, 1, 21, 0, 0), False),  # After preferred date range
        (datetime(2025, 5, 2, 0, 0, 0), True),    # On preferred start date
        (datetime(2025, 5, 3, 23, 59, 59), True),  # On preferred end date
        (datetime(2025, 5, 4, 0, 0, 0), False),   # After preferred date range
    ]
)
def test_preferred_dates_constraint_met(proposed_start_datetime: datetime, expected_result: bool):
    """
    Test the preferred dates constraint checks for various proposed start datetimes.

    Args:
        proposed_start_datetime (datetime): The proposed start datetime to test.
        expected_result (bool): The expected result indicating whether the proposed datetime meets the preferred dates constraints.
    """
    proposal = Proposal(
        id=1,
        description="Test Proposal",
        proposal_id="P456",
        owner_email="",
        instrument_product="Instrument B",
        instrument_integration_time=20.0,
        instrument_band="Band 2",
        instrument_pool_resources="Resource B",
        instrument_center_freq="123Hz",
        lst_start_time=time(0, 0),
        lst_start_end_time=time(23, 59),
        simulated_duration=7200,  # 2 hours
        night_obs=False,
        avoid_sunrise_sunset=False,
        minimum_antennas=1,
        general_comments="",
        preferred_dates_start_date=[date(2025, 4, 28), date(2025, 5, 2)],
        preferred_dates_end_date=[date(2025, 4, 30), date(2025, 5, 3)],
        build_time=3600
    )
    result = proposal.preferred_dates_constraint_met(proposed_start_datetime)
    assert result == expected_result, f"Expected {expected_result} but got {result} for proposed start time {proposed_start_datetime}"
