from backend.ga import Proposal
from datetime import date, time, timedelta, datetime
from backend.model import TimetableModel, LSTWindowUtilization
from backend.shared.timetable_generator import proposal_model_to_proposal
from katmlutils.utils import lst_to_utc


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

def calculate_lst_windows_utilization(
    timetable_model: TimetableModel,
    lst_window_duration: int = 3600
) -> list[LSTWindowUtilization]:
    """
    Calculate LST window utilization across the timetable date range.

    Args:
        timetable_model (TimetableModel): Timetable with start/end dates and proposals.
        lst_window_duration (int): Duration of each LST window in seconds. Default 3600.

    Returns:
        list[LSTWindowUtilization]: Scheduled and total duration per LST window.
    """
    start_date: date = date.fromisoformat(timetable_model.start_date)
    end_date: date = date.fromisoformat(timetable_model.end_date)
    num_days: int = (end_date - start_date).days + 1
    max_lst_seconds: int = 24 * 60 * 60 - 4 * 60

    # Filter scheduled proposals once to avoid repeated checks in inner loop
    scheduled_proposals: list[Proposal] = [
        proposal_model_to_proposal(p_m)
        for p_m in timetable_model.proposals
        if len(p_m.scheduled_start_datetime.strip()) > 0
    ]

    # Pre-compute obs_end for each proposal once
    scheduled_observations: list[tuple[datetime, datetime]] = [
        (
            p.scheduled_start_datetime,
            p.scheduled_start_datetime + timedelta(seconds=int(p.simulated_duration))
        )
        for p in scheduled_proposals
    ]

    # Build LST windows across 00:00 - 23:56
    lst_windows: list[LSTWindowUtilization] = []
    for start_sec in range(0, max_lst_seconds, lst_window_duration):
        lst_windows.append(
            LSTWindowUtilization(
                start=_seconds_to_time(start_sec),
                end=_seconds_to_time(start_sec + lst_window_duration),
                scheduled=0,
                duration=0,
            )
        )

    for day_offset in range(num_days):
        current_date: date = start_date + timedelta(days=day_offset)
        next_date: date = current_date + timedelta(days=1)

        for lst_window in lst_windows:
            utc_window_start = lst_to_utc(current_date, lst_window.start)
            utc_window_end = lst_to_utc(current_date, lst_window.end)

            if utc_window_end > utc_window_start:
                utc_spans: list[tuple[datetime, datetime]] = [(utc_window_start, utc_window_end)]
            else:
                # LST window wraps past UTC midnight - split into two spans
                utc_spans = [
                    (datetime.combine(current_date, time.min), utc_window_end),
                    (utc_window_start, datetime.combine(next_date, time.min)),
                ]

            for span_start, span_end in utc_spans:
                span_duration: int = int((span_end - span_start).total_seconds())
                lst_window.duration += span_duration

                for obs_start, obs_end in scheduled_observations:
                    overlap = max(0, int(
                        (min(obs_end, span_end) - max(obs_start, span_start)).total_seconds()
                    ))
                    lst_window.scheduled += overlap

    return lst_windows
