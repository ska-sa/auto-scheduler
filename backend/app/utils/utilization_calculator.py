from datetime import date, time, timedelta, datetime

from ..models.timetable_model import TimetableModel
from ..models.lst_window_utilization import LSTWindowUtilization
from katmlutils.utils import lst_to_utc, get_night_window
from ..utils.conversion import parse_utc_datetime


def _seconds_to_time(seconds: int) -> time:
    """
    Converts a total number of seconds into a time object, wrapping at 24 hours.

    Args:
        seconds (int): Total seconds to convert. Values >= 86400 wrap around.

    Returns:
        time: A time object representing the equivalent hour, minute, and second.
    """
    seconds = seconds % (24 * 3600)
    h = seconds // 3600
    m = (seconds % 3600) // 60
    s = seconds % 60
    return time(h, m, s)


def _overlap_seconds(
    block_1: tuple[datetime, datetime], block_2: tuple[datetime, datetime]
) -> int:
    """
    Compute the intersection duration (in seconds) between two time intervals.

    Args:
        block_1 (tuple[datetime, datetime]): First interval (start, end).
        block_2 (tuple[datetime, datetime]): Second interval (start, end).

    Returns:
        int: Overlap duration in seconds. Returns 0 if intervals do not intersect.
    """
    start_1, end_1 = block_1
    start_2, end_2 = block_2
    latest_start = max(start_1, start_2)
    earliest_end = min(end_1, end_2)
    return max(0, int((earliest_end - latest_start).total_seconds()))


def _get_day_window(d: date) -> tuple[datetime, datetime]:
    """
    Returns the daytime window for a given date as (sunrise, sunset) on the same day.

    Calls get_night_window twice - once for the previous night to get today's sunrise,
    and once for today to get today's sunset. This ensures both values are same-day
    and sunrise < sunset always holds.

    Args:
        d (date): The date to get the day window for.

    Returns:
        tuple[datetime, datetime]: (day_start, day_end) where day_start is sunrise
        and day_end is sunset, both on date d.
    """
    _, day_start = get_night_window(
        d - timedelta(days=1)
    )  # sunrise today = night_end of yesterday
    day_end, _ = get_night_window(d)  # sunset today  = night_start of today
    return day_start, day_end


def calculate_lst_windows_utilization(
    timetable_model: TimetableModel,
    lst_window_duration: int = 3600,
    bin_boundaries: list[int] = None,
) -> list[list[LSTWindowUtilization]]:
    """
    Compute LST window utilization across a timetable, split into day and night components.

    Each LST window accumulates:
    - total available time (day_duration, night_duration)
    - scheduled observation time (day_scheduled, night_scheduled)
    - unavailable time (day_unavailable, night_unavailable)

    Day/night segmentation uses _get_day_window which derives sunrise and sunset
    from get_night_window so the buffer (5 min) is applied consistently.

    Args:
        timetable_model (TimetableModel): Contains proposals, unavailable times, and date range.
        lst_window_duration (int): Window size in seconds (default: 3600).
        bin_boundaries (list[int]): List of boundaries for bins, in days since start of
            scheduling period. If None, utilizations won't be binned. (default: `None`).

    Returns:
        list[list[LSTWindowUtilization]]: Per-window utilization with day/night breakdown, grouped by bin.

    Notes:
    - LST Windows that cross UTC midnight are split and processed independently.
    - Scheduled proposals and unavailable times are clipped to window boundaries before overlap is computed.
    - Total utilization can be derived as:
        scheduled = day_scheduled + night_scheduled
        duration = day_duration  + night_duration
        unavailable = day_unavailable + night_unavailable
        usable = duration - unavailable
    """
    start_date: date = date.fromisoformat(timetable_model.start_date)
    end_date: date = date.fromisoformat(timetable_model.end_date)
    num_days: int = (end_date - start_date).days + 1
    max_lst_seconds: int = 24 * 60 * 60 - 4 * 60

    # Pre-compute scheduled blocks
    scheduled_blocks: list[tuple[datetime, datetime]] = []
    for proposal_model in timetable_model.proposals:
        if len(proposal_model.scheduled_start_datetime.strip()) > 0:
            obs_start: datetime = parse_utc_datetime(
                proposal_model.scheduled_start_datetime
            )
            block_start: datetime = obs_start - timedelta(
                seconds=int(proposal_model.build_time) + proposal_model.phase_up_time
            )
            block_end: datetime = obs_start + timedelta(
                seconds=int(proposal_model.simulated_duration)
            )
            scheduled_blocks.append((block_start, block_end))

    # Pre-compute unavailable blocks
    unavailable_blocks: list[tuple[datetime, datetime]] = []
    for unavailable_time in timetable_model.unavailable_times:
        unavailable_start: datetime = parse_utc_datetime(unavailable_time.start_datetime)
        unavailable_end: datetime = parse_utc_datetime(unavailable_time.end_datetime)
        unavailable_blocks.append((unavailable_start, unavailable_end))

    # Build LST windows across 00:00 - 23:56
    lst_windows: list[list[LSTWindowUtilization]] = []
    if not bin_boundaries:
        bin_boundaries = []
    for i in range(len(bin_boundaries) + 1):
        bin = []
        for start_sec in range(0, max_lst_seconds, lst_window_duration):
            end_sec = min(start_sec + lst_window_duration, max_lst_seconds)
            bin.append(
                LSTWindowUtilization(
                    start=_seconds_to_time(start_sec),
                    end=_seconds_to_time(end_sec),
                    day_duration=0,
                    day_scheduled=0,
                    day_unavailable=0,
                    night_duration=0,
                    night_scheduled=0,
                    night_unavailable=0,
                )
            )
        lst_windows.append(bin)

    current_bin = 0

    for day_offset in range(num_days):

        if (
            current_bin < len(bin_boundaries)
            and day_offset >= bin_boundaries[current_bin]
        ):
            current_bin += 1

        current_date: date = start_date + timedelta(days=day_offset)
        next_date: date = current_date + timedelta(days=1)
        day_start, day_end = _get_day_window(current_date)

        for lst_window in lst_windows[current_bin]:
            utc_window_start: datetime = lst_to_utc(current_date, lst_window.start)
            utc_window_end: datetime = lst_to_utc(current_date, lst_window.end)

            if utc_window_end > utc_window_start:
                utc_windows: list[tuple[datetime, datetime]] = [
                    (utc_window_start, utc_window_end)
                ]
            else:
                # LST window wraps past UTC midnight - split into two spans
                utc_windows = [
                    (datetime.combine(current_date, time.min), utc_window_end),
                    (utc_window_start, datetime.combine(next_date, time.min)),
                ]

            for window_start, window_end in utc_windows:
                window_total: int = int((window_end - window_start).total_seconds())
                day_duration: int = _overlap_seconds(
                    (window_start, window_end), (day_start, day_end)
                )
                night_duration: int = window_total - day_duration

                lst_window.day_duration += day_duration
                lst_window.night_duration += night_duration

                for obs_start, obs_end in scheduled_blocks:
                    clipped_start = max(obs_start, window_start)
                    clipped_end = min(obs_end, window_end)
                    if clipped_start >= clipped_end:
                        continue
                    clipped_block = (clipped_start, clipped_end)

                    day_overlap = _overlap_seconds(clipped_block, (day_start, day_end))
                    night_overlap = (
                        _overlap_seconds(clipped_block, (window_start, window_end))
                        - day_overlap
                    )

                    night_overlap = max(0, night_overlap)

                    lst_window.day_scheduled += day_overlap
                    lst_window.night_scheduled += night_overlap

                for unavailable_start, unavailable_end in unavailable_blocks:
                    clipped_start = max(unavailable_start, window_start)
                    clipped_end = min(unavailable_end, window_end)
                    if clipped_start >= clipped_end:
                        continue
                    clipped_block = (clipped_start, clipped_end)

                    day_overlap = _overlap_seconds(clipped_block, (day_start, day_end))
                    night_overlap = (
                        _overlap_seconds(clipped_block, (window_start, window_end))
                        - day_overlap
                    )

                    night_overlap = max(0, night_overlap)

                    lst_window.day_unavailable += day_overlap
                    lst_window.night_unavailable += night_overlap

    return lst_windows
