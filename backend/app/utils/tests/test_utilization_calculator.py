import pytest
from datetime import date, time, datetime
from unittest.mock import patch

from ...models.proposal_model import ProposalModel
from ...models.timetable_model import TimetableModel
from ...models.lst_window_utilization import LSTWindowUtilization

from ..utilization_calculator import (
    _seconds_to_time,
    _overlap_seconds,
    calculate_lst_windows_utilization,
)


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
        created_by="tester",
        csv_filename="sample.csv",
        date_created="2023-01-01T00:00:00",
        date_modified="2023-01-01T00:00:00",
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


def dt(year=2025, month=1, day=1, hour=0, minute=0, second=0):
    return datetime(year, month, day, hour, minute, second)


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
        "app.utils.utilization_calculator.lst_to_utc",
        side_effect=identity_lst_to_utc,
    ):
        result = calculate_lst_windows_utilization(timetable, lst_window_duration)[0]

    assert (
        len(result) == expected_count
    ), f"Expected {expected_count} windows for duration {lst_window_duration}s, got {len(result)}"
    for i, expected_start in enumerate(expected_first_starts):
        assert (
            result[i].start == expected_start
        ), f"Window {i}: expected start {expected_start}, got {result[i].start}"


def mock_day_window(d: date):
    day_start = datetime.combine(d, time(4, 0))  # Sunrise at 04:00
    day_end = datetime.combine(d, time(16, 0))  # Sunset at 16:00
    return day_start, day_end


@pytest.mark.parametrize(
    "block_1, block_2, expected",
    [
        ((dt(hour=1), dt(hour=2)), (dt(hour=3), dt(hour=4)), 0),  # no overlap
        ((dt(hour=1), dt(hour=3)), (dt(hour=2), dt(hour=4)), 3600),  # partial overlap
        ((dt(hour=1), dt(hour=5)), (dt(hour=2), dt(hour=3)), 3600),  # full containment
        ((dt(hour=1), dt(hour=3)), (dt(hour=1), dt(hour=3)), 7200),  # exact match
        ((dt(hour=1), dt(hour=2)), (dt(hour=2), dt(hour=3)), 0),  # touching edges
    ],
)
def test_overlap_seconds(block_1, block_2, expected):
    """Tests _overlap_seconds handles all overlap cases correctly."""
    assert (
        _overlap_seconds(block_1, block_2) == expected
    ), f"Expected {expected}s overlap between {block_1} and {block_2}"


@pytest.mark.parametrize(
    "timetable, expected",
    [
        (
            make_timetable(
                "2025-01-01",
                "2025-01-01",
                [
                    # Night: 00:00-02:00 (2h)
                    make_proposal("N1", "2025-01-01T00:00:00", "7200"),
                    # Day: 08:00-10:00 (2h)
                    make_proposal("D1", "2025-01-01T08:00:00", "7200"),
                    # Cross: 15:00-19:00
                    # -> 30 min day, 90 min night
                    make_proposal("C1", "2025-01-01T15:30:00", "7200"),
                ],
            ),
            [
                # LST U1: 00:00-12:00
                LSTWindowUtilization(
                    start=time(0, 0),
                    end=time(12, 0),
                    # Day = 04:00-12:00 -> 8h
                    day_duration=8 * 60 * 60,
                    # Night = 00:00-04:00 -> 4h
                    night_duration=4 * 60 * 60,
                    # Scheduled:
                    # N1 -> 2h night
                    # D1 -> 2h day
                    day_scheduled=2 * 60 * 60,
                    night_scheduled=2 * 60 * 60,
                ),
                # LST U2: 12:00-24:00
                LSTWindowUtilization(
                    start=time(12, 0),
                    end=time(23, 56),
                    # Day = 12:00-16:00 -> 4h
                    day_duration=4 * 60 * 60,
                    # Night = 16:00-24:00 -> 8h
                    night_duration=8 * 60 * 60 - 4 * 60,
                    # Scheduled:
                    # C1 = 30 min day + 90 min night
                    day_scheduled=int(0.5 * 60 * 60),
                    night_scheduled=int(1.5 * 60 * 60),
                ),
            ],
        ),
    ],
)
def test_calculate_lst_windows_utilization_12h_windows(timetable, expected):
    """
    Contract test using 12-hour windows (matches visual diagram exactly).
    """

    with patch(
        "app.utils.utilization_calculator.lst_to_utc",
        side_effect=identity_lst_to_utc,
    ), patch(
        "app.utils.utilization_calculator._get_day_window",
        side_effect=mock_day_window,
    ):
        result = calculate_lst_windows_utilization(
            timetable,
            lst_window_duration=12 * 60 * 60,  # ~12-hour windows
        )[0]

    assert len(result) == len(expected)

    for i, (res, exp) in enumerate(zip(result, expected)):
        assert res.start == exp.start, f"[{i}] start mismatch"

        assert (
            res.day_duration == exp.day_duration
        ), f"[{i}] day_duration: expected {exp.day_duration}, got {res.day_duration}"
        assert (
            res.night_duration == exp.night_duration
        ), f"[{i}] night_duration: expected {exp.night_duration}, got {res.night_duration}"

        assert (
            res.day_scheduled == exp.day_scheduled
        ), f"[{i}] day_scheduled: expected {exp.day_scheduled}, got {res.day_scheduled}"
        assert (
            res.night_scheduled == exp.night_scheduled
        ), f"[{i}] night_scheduled: expected {exp.night_scheduled}, got {res.night_scheduled}"
