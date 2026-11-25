import pytest
from datetime import date, time, datetime
from unittest.mock import patch

from ...models.proposal_model import ProposalModel
from ...models.timetable_model import TimetableModel
from ...models.unavailable_time_model import UnavailableTimeModel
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


def make_unavailable_time(
    start_datetime: str, end_datetime: str, label: str = "Test Block"
) -> UnavailableTimeModel:
    """
    Helper to build an UnavailableTimeModel for use in tests.

    Args:
        start_datetime (str): ISO datetime string for the start of the block.
        end_datetime (str): ISO datetime string for the end of the block.
        label (str): Human readable name for the block.

    Returns:
        UnavailableTimeModel: A fully constructed unavailable time model.
    """
    return UnavailableTimeModel(
        start_datetime=start_datetime,
        end_datetime=end_datetime,
        label=label,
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
    start_date: str,
    end_date: str,
    proposals: list[ProposalModel],
    unavailable_times: list[UnavailableTimeModel] = None,
) -> TimetableModel:
    """
    Helper to build a TimetableModel for use in tests.

    Args:
        start_date (str): ISO format start date.
        end_date (str): ISO format end date.
        proposals (list[ProposalModel]): Proposals to include.
        unavailable_times (list[UnavailableTimeModel]): Unavailable blocks to include.

    Returns:
        TimetableModel: A fully constructed timetable model.
    """
    return TimetableModel(
        id=1,
        name="Test Timetable",
        start_date=start_date,
        end_date=end_date,
        proposals=proposals,
        unavailable_times=unavailable_times or [],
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
        # No unavailable times
        (
            make_timetable(
                "2025-01-01",
                "2025-01-01",
                [
                    # Night: 00:00-02:00 (2h)
                    make_proposal("N1", "2025-01-01T00:00:00", "7200"),
                    # Day: 08:00-10:00 (2h)
                    make_proposal("D1", "2025-01-01T08:00:00", "7200"),
                    # Cross: 15:30-17:30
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
                    day_unavailable=0,
                    night_unavailable=0,
                ),
                # LST U2: 12:00-23:56
                LSTWindowUtilization(
                    start=time(12, 0),
                    end=time(23, 56),
                    # Day = 12:00-16:00 -> 4h
                    day_duration=4 * 60 * 60,
                    # Night = 16:00-23:56
                    night_duration=8 * 60 * 60 - 4 * 60,
                    # Scheduled:
                    # C1 = 30 min day + 90 min night
                    day_scheduled=int(0.5 * 60 * 60),
                    night_scheduled=int(1.5 * 60 * 60),
                    day_unavailable=0,
                    night_unavailable=0,
                ),
            ],
        ),
        # With unavailable times, one fully in day, one fully in night
        (
            make_timetable(
                "2025-01-01",
                "2025-01-01",
                [
                    # Day: 08:00-10:00 (2h)
                    make_proposal("D1", "2025-01-01T08:00:00", "7200"),
                ],
                [
                    # Day block: 05:00-07:00 (2h), falls in LST U1
                    make_unavailable_time(
                        "2025-01-01T05:00:00Z", "2025-01-01T07:00:00Z", "SKAO Flight"
                    ),
                    # Night block: 20:00-22:00 (2h), falls in LST U2
                    make_unavailable_time(
                        "2025-01-01T20:00:00Z", "2025-01-01T22:00:00Z", "SARAO Flight"
                    ),
                ],
            ),
            [
                # LST U1: 00:00-12:00
                LSTWindowUtilization(
                    start=time(0, 0),
                    end=time(12, 0),
                    day_duration=8 * 60 * 60,
                    night_duration=4 * 60 * 60,
                    day_scheduled=2 * 60 * 60,
                    night_scheduled=0,
                    # 05:00-07:00 is inside the day window (04:00-16:00)
                    day_unavailable=2 * 60 * 60,
                    night_unavailable=0,
                ),
                # LST U2: 12:00-23:56
                LSTWindowUtilization(
                    start=time(12, 0),
                    end=time(23, 56),
                    day_duration=4 * 60 * 60,
                    night_duration=8 * 60 * 60 - 4 * 60,
                    day_scheduled=0,
                    night_scheduled=0,
                    # 20:00-22:00 is after sunset (16:00), so fully night
                    day_unavailable=0,
                    night_unavailable=2 * 60 * 60,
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

        assert (
            res.day_unavailable == exp.day_unavailable
        ), f"[{i}] day_unavailable: expected {exp.day_unavailable}, got {res.day_unavailable}"
        assert (
            res.night_unavailable == exp.night_unavailable
        ), f"[{i}] night_unavailable: expected {exp.night_unavailable}, got {res.night_unavailable}"


@pytest.mark.parametrize(
    "build_time, phase_up_time, expected_night_scheduled",
    [(0, 0, 0), (1800, 0, 1800), (0, 900, 900), (1800, 900, 2700)],
)
def test_phase_up_counts_as_used_time_before_observation(
    build_time, phase_up_time, expected_night_scheduled
):
    proposal = make_proposal("PHASE-001", "2025-01-01T04:00:00Z", "3600")
    proposal.build_time = build_time
    proposal.phase_up_time = phase_up_time
    timetable = make_timetable("2025-01-01", "2025-01-01", [proposal])

    with patch(
        "app.utils.utilization_calculator.lst_to_utc",
        side_effect=identity_lst_to_utc,
    ), patch(
        "app.utils.utilization_calculator._get_day_window",
        side_effect=mock_day_window,
    ):
        result = calculate_lst_windows_utilization(timetable)[0]

    # Preparation occupies the preceding night window; observation begins at sunrise.
    assert result[3].night_scheduled == expected_night_scheduled
    assert result[3].day_scheduled == 0
    assert result[4].day_scheduled == 3600
    assert result[4].night_scheduled == 0
    assert sum(w.day_scheduled + w.night_scheduled for w in result) == (
        3600 + expected_night_scheduled
    )


def test_unavailable_time_does_not_exceed_duration():
    """
    Tests that unavailable time is clipped to the window, so usable time
    (duration - unavailable) can never go negative.
    """
    timetable = make_timetable(
        "2025-01-01",
        "2025-01-01",
        [],
        [
            # Spans well beyond the timetable on both sides
            make_unavailable_time(
                "2024-12-30T00:00:00Z", "2025-01-05T00:00:00Z", "Extended Outage"
            ),
        ],
    )

    with patch(
        "app.utils.utilization_calculator.lst_to_utc",
        side_effect=identity_lst_to_utc,
    ), patch(
        "app.utils.utilization_calculator._get_day_window",
        side_effect=mock_day_window,
    ):
        result = calculate_lst_windows_utilization(
            timetable, lst_window_duration=12 * 60 * 60
        )[0]

    for i, window in enumerate(result):
        assert (
            window.day_unavailable <= window.day_duration
        ), f"[{i}] day_unavailable {window.day_unavailable} exceeds day_duration {window.day_duration}"
        assert (
            window.night_unavailable <= window.night_duration
        ), f"[{i}] night_unavailable {window.night_unavailable} exceeds night_duration {window.night_duration}"
