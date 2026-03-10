import pytest
from datetime import datetime, date, time, timedelta
from ga.proposal import Proposal

@pytest.mark.parametrize(
    "proposed_start_datetime, expected_result",
    [
        # Wednesday
        (datetime(2025, 8, 27, 4, 30, 0), True),    # No clash with both arrival and departure
        (datetime(2025, 8, 27, 5, 55, 0), False),   # Clash with arrival time block
        (datetime(2025, 8, 27, 6, 0, 0), False),   # Clash with arrival time block
        (datetime(2025, 8, 27, 7, 0, 0), False),    # Clash with arrival time block
        (datetime(2025, 8, 27, 8, 0, 0), True),   # No clash with both arrival and departure
        (datetime(2025, 8, 27, 8, 1, 0), True),    # No clash with both arrival and departure
        (datetime(2025, 8, 27, 11, 0, 0), True),    # No clash with both arrival and departure
        (datetime(2025, 8, 27, 15, 0, 0), False),  # Clash with depature time block
        (datetime(2025, 8, 27, 20, 11, 0), True),    # No clash with both arrival and departure

        # Friday
        (datetime(2025, 8, 29, 5, 55, 0), True),    # No clash with both arrival and departure
        (datetime(2025, 8, 29, 12, 11, 0), True),  # No clash with both arrival and departure
        (datetime(2025, 8, 29, 20, 0, 0), True),    # No clash with both arrival and departure

    ]
)
def test_plane_arrival_and_departure_constraint_met(proposed_start_datetime: datetime, expected_result: bool):
    """
    Test the plane arrival and departure constraint checks for various proposed start datetimes.
    """
    proposal = Proposal(
        id=1,
        description="Test Proposal",
        proposal_id="P123",
        owner_email="owner@example.com",
        instrument_product="Instrument A",
        instrument_integration_time=10.0,
        instrument_band="Band 1",
        instrument_pool_resources="Resource A",
        instrument_center_freq="123Hz",
        lst_start_time=time(0, 0),
        lst_start_end_time=time(23, 59),
        simulated_duration=3600,  # 1 hour
        night_obs=False,
        avoid_sunrise_sunset=False,
        minimum_antennas=1,
        general_comments="",
        preferred_dates_start_date=[],
        preferred_dates_end_date=[],
        build_time=3600
    )

    result = proposal.avoid_flight_constraint_met(proposed_start_datetime)
    assert result == expected_result, f"Expected {expected_result} but got {result} for proposed start time {proposed_start_datetime}"

@pytest.mark.parametrize(
    "proposed_start_datetime, expected_result",
    [
        # Test case for Non Wednesday (no maintenance time block)
        (datetime(2025, 3, 2, 10, 30, 0), True),  # Sunday
        (datetime(2025, 3, 3, 11, 55, 0), True),  # Monday
        (datetime(2025, 3, 4, 13, 14, 11), True),  # Tuesday

        # Test cases for Wednesday
        (datetime(2025, 9, 3, 3, 0, 0), True),    # Before maintenance block
        (datetime(2025, 9, 3, 5, 30, 0), False),  # Within maintenance block
        (datetime(2025, 9, 3, 7, 0, 0), False),   # Start of maintenance block
        (datetime(2025, 9, 3, 7, 1, 0), False),   # Just after start of maintenance block
        (datetime(2025, 9, 3, 15, 0, 0), False),  # End of maintenance block
        (datetime(2025, 9, 3, 15, 1, 0), True),   # After maintenance block

        # Test case for Non Wednesday (no maintenance time block)
        (datetime(2025, 9, 4, 10, 30, 0), True),  # Thurdsay
        (datetime(2025, 9, 5, 11, 55, 0), True),  # Friday
        (datetime(2025, 9, 6, 13, 14, 11), True),  # Saturday

    ]
)
def test_maintanance_time_block_constraint_met(proposed_start_datetime: datetime, expected_result: bool):
    """
    Test the maintenance time block constraint logic in the Proposal class.

    Args:
        proposed_start_datetime (datetime): The proposed start datetime to test.
        expected_result (bool): The expected result indicating whether the proposed datetime
                                meets the maintenance time block constraints.
    """
    # Create a Proposal instance with test parameters
    proposal: Proposal = Proposal(
        id=1,
        description="Test Proposal",
        proposal_id="T0123456789",
        owner_email="owner@test.com",
        instrument_product="Instrument A",
        instrument_integration_time=50.0,
        instrument_band="Band 1",
        instrument_pool_resources="Resource A",
        instrument_center_freq="123Hz",
        lst_start_time=time(0, 0),
        lst_start_end_time=time(23, 59),
        simulated_duration=int(3600 * 1.5),  # 1 hour, 30 minutes
        night_obs=False,
        avoid_sunrise_sunset=False,
        minimum_antennas=70,
        general_comments="This is a test",
        preferred_dates_start_date=[],
        preferred_dates_end_date=[],
        build_time=3600
    )

    # Check the maintenance time block constraint
    result: bool = proposal.maintenance_time_block_constraint_met(proposed_start_datetime)

    # Assert the result matches the expected outcome
    assert isinstance(result, bool), "Result should be a boolean."
    assert result == expected_result, f"Expected {expected_result}, but got {result}."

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
