import pytest
from datetime import time, datetime
from unittest.mock import patch
from backend.shared.utilization_calculator import (
    _seconds_to_time,
    calculate_lst_windows_utilization,
)
from backend.model import ProposalModel, TimetableModel, LSTWindowUtilization


# Helper function for making a proposal
def make_proposal(
    proposal_id: str, scheduled_start_datetime: str, simulated_duration: str
) -> ProposalModel:
    """
    Helper to build a ProposalModel with minimal required fields.

    Args:
        proposal_id (str): Unique proposal identifier.
        scheduled_start_datetime (str): ISO datetime string, or empty string if unscheduled.
        simulated_duration (str): Duration of the observation in seconds as a string.

    Returns:
        ProposalModel: A fully constructed proposal model.
    """
    return ProposalModel(
        id="1",
        description="Test proposal",
        proposal_id=proposal_id,
        owner_email="test@test.com",
        instrument_product="testProduct",
        instrument_integration_time="10",
        instrument_band="l",
        instrument_pool_resources="res1",
        instrument_center_freq="1400Hz",
        lst_start="01:00",
        lst_start_end="02:00",
        simulated_duration=simulated_duration,
        night_obs="No",
        avoid_sunrise_sunset="No",
        minimum_antennas="64",
        general_comments="Test.",
        scheduled_start_datetime=scheduled_start_datetime,
        preferred_dates_start_date=[],
        preferred_dates_end_date=[],
        build_time=0,
    )


# Unscheduled - scheduled_start_datetime is empty
UNSCHEDULED_PROPOSALS: list[ProposalModel] = [
    make_proposal("RSA-202110141-DC-50", "", "10800"),
    make_proposal("SCI-20214615-DC-12", "", "2468"),
    make_proposal("RSA-201007534-BS-31", "", "8200"),
]

# Scheduled - have a real scheduled_start_datetime
SCHEDULED_PROPOSALS: list[ProposalModel] = [
    make_proposal("SCHED-001", "2025-01-01T01:00:00", "3600"),
    make_proposal("SCHED-002", "2025-01-01T02:00:00", "1800"),
    make_proposal("SCHED-003", "2025-01-01T05:00:00", "7200"),
]


def make_timetable(
    start_date: str, end_date: str, proposals: list[ProposalModel]
) -> TimetableModel:
    """
    Helper to build a TimetableModel for use in tests.

    Args:
        start_date (str): ISO format start date.
        end_date (str): ISO format end date.
        proposals (list[ProposalModel]): Proposals to include.

    Returns:
        TimetableModel: A fully constructed timetable model.
    """
    return TimetableModel(
        id=1,
        name="Test Timetable",
        start_date=start_date,
        end_date=end_date,
        proposals=proposals,
        maintenance_on=False,
        scheduling_method="genetic_algorithm",
    )


def identity_lst_to_utc(date, time) -> datetime:
    """Mock for lst_to_utc: treats LST == UTC for predictable test values."""
    return datetime.combine(date, time)


@pytest.mark.parametrize(
    "seconds, expected_time",
    [
        (0, time(0, 0, 0)),  # Midnight - zero seconds
        (3600, time(1, 0, 0)),  # Exactly 1 hour
        (3661, time(1, 1, 1)),  # 1 hour, 1 minute, 1 second
        (86399, time(23, 59, 59)),  # One second before midnight
        (86400, time(0, 0, 0)),  # Wraps back to midnight at exactly 24h
        (90000, time(1, 0, 0)),  # 25 hours - wraps to 01:00
    ],
)
def test_seconds_to_time(seconds: int, expected_time: time):
    """
    Tests that _seconds_to_time converts seconds correctly into a time object,
    including wrapping behaviour at the 24-hour boundary.

    Args:
        seconds (int): Input seconds to convert.
        expected_time (time): Expected time object after conversion.
    """
    result = _seconds_to_time(seconds)
    assert (
        result == expected_time
    ), f"Expected {expected_time} for {seconds} seconds, got {result}"


@pytest.mark.parametrize(
    "lst_window_duration, expected_count, expected_first_starts",
    [
        (3600, 24, [time(0, 0, 0), time(1, 0, 0), time(2, 0, 0)]),  # 1 hour windows
        (
            1800,
            48,
            [time(0, 0, 0), time(0, 30, 0), time(1, 0, 0)],
        ),  # 30 minutes windows
        (7200, 12, [time(0, 0, 0), time(2, 0, 0), time(4, 0, 0)]),  # 2 hour windows
    ],
)
def test_window_count_and_start_times(
    lst_window_duration: int,
    expected_count: int,
    expected_first_starts: list[time],
):
    """
    Tests that the number of LST windows returned is correct for a given duration,
    and that the first few window start times follow the expected pattern.

    Args:
        lst_window_duration (int): Duration of each LST window in seconds.
        expected_count (int): Expected total number of windows.
        expected_first_starts (list[time]): Expected start times of the first few windows.
    """
    timetable = make_timetable("2025-01-01", "2025-01-01", [])

    with patch(
        "backend.shared.utilization_calculator.lst_to_utc",
        side_effect=identity_lst_to_utc,
    ):
        result = calculate_lst_windows_utilization(timetable, lst_window_duration)

    assert (
        len(result) == expected_count
    ), f"Expected {expected_count} windows for duration {lst_window_duration}s, got {len(result)}"
    for i, expected_start in enumerate(expected_first_starts):
        assert (
            result[i].start == expected_start
        ), f"Window {i}: expected start {expected_start}, got {result[i].start}"


@pytest.mark.parametrize(
    "proposals, expected_windows",
    [
        # Case 1: No proposals — all windows have 0 scheduled, duration = window size
        (
            [],
            [
                LSTWindowUtilization(
                    start=time(0, 0, 0), end=time(2, 0, 0), scheduled=0, duration=7200
                ),
                LSTWindowUtilization(
                    start=time(2, 0, 0), end=time(4, 0, 0), scheduled=0, duration=7200
                ),
                LSTWindowUtilization(
                    start=time(4, 0, 0), end=time(6, 0, 0), scheduled=0, duration=7200
                ),
            ],
        ),
        # Case 2: All unscheduled proposals — scheduled stays 0, duration unaffected
        (
            UNSCHEDULED_PROPOSALS,
            [
                LSTWindowUtilization(
                    start=time(0, 0, 0), end=time(2, 0, 0), scheduled=0, duration=7200
                ),
                LSTWindowUtilization(
                    start=time(2, 0, 0), end=time(4, 0, 0), scheduled=0, duration=7200
                ),
                LSTWindowUtilization(
                    start=time(4, 0, 0), end=time(6, 0, 0), scheduled=0, duration=7200
                ),
            ],
        ),
        # Case 3: One scheduled proposal at 00:00 for 2 hours — fills the first window exactly
        (
            [make_proposal("SCHED-001", "2025-01-01T00:00:00", "7200")],
            [
                LSTWindowUtilization(
                    start=time(0, 0, 0),
                    end=time(2, 0, 0),
                    scheduled=7200,
                    duration=7200,
                ),
                LSTWindowUtilization(
                    start=time(2, 0, 0), end=time(4, 0, 0), scheduled=0, duration=7200
                ),
                LSTWindowUtilization(
                    start=time(4, 0, 0), end=time(6, 0, 0), scheduled=0, duration=7200
                ),
            ],
        ),
        # Case 4: Proposal spanning two windows — overlap split across 00:00 and 02:00 windows
        (
            [make_proposal("SCHED-002", "2025-01-01T01:00:00", "7200")],
            [
                LSTWindowUtilization(
                    start=time(0, 0, 0),
                    end=time(2, 0, 0),
                    scheduled=3600,
                    duration=7200,
                ),
                LSTWindowUtilization(
                    start=time(2, 0, 0),
                    end=time(4, 0, 0),
                    scheduled=3600,
                    duration=7200,
                ),
                LSTWindowUtilization(
                    start=time(4, 0, 0), end=time(6, 0, 0), scheduled=0, duration=7200
                ),
            ],
        ),
        # Case 5: Unscheduled mixed with scheduled — unscheduled contributes nothing
        (
            UNSCHEDULED_PROPOSALS
            + [make_proposal("SCHED-001", "2025-01-01T00:00:00", "7200")],
            [
                LSTWindowUtilization(
                    start=time(0, 0, 0),
                    end=time(2, 0, 0),
                    scheduled=7200,
                    duration=7200,
                ),
                LSTWindowUtilization(
                    start=time(2, 0, 0), end=time(4, 0, 0), scheduled=0, duration=7200
                ),
                LSTWindowUtilization(
                    start=time(4, 0, 0), end=time(6, 0, 0), scheduled=0, duration=7200
                ),
            ],
        ),
    ],
)
def test_calculate_utilization_values(
    proposals: list[ProposalModel],
    expected_windows: list[LSTWindowUtilization],
):
    """
    Tests the full utilization values (start, end, scheduled, duration) for the
    first three LST windows under various proposal combinations.

    Uses 2-hour windows (7200s) to keep expected values concise while still
    covering meaningful scenarios. LST is mocked to equal UTC.

    Args:
        proposals (list[ProposalModel]): Proposals to include in the timetable.
        expected_windows (list[LSTWindowUtilization]): Expected first 3 window values.
    """
    timetable = make_timetable("2025-01-01", "2025-01-01", proposals)

    with patch(
        "backend.shared.utilization_calculator.lst_to_utc",
        side_effect=identity_lst_to_utc,
    ):
        result = calculate_lst_windows_utilization(timetable, lst_window_duration=7200)

    for i, expected in enumerate(expected_windows):
        actual = result[i]
        assert (
            actual.start == expected.start
        ), f"Window {i} start: expected {expected.start}, got {actual.start}"
        assert (
            actual.end == expected.end
        ), f"Window {i} end: expected {expected.end}, got {actual.end}"
        assert (
            actual.scheduled == expected.scheduled
        ), f"Window {i} scheduled: expected {expected.scheduled}s, got {actual.scheduled}s"
        assert (
            actual.duration == expected.duration
        ), f"Window {i} duration: expected {expected.duration}s, got {actual.duration}s"
