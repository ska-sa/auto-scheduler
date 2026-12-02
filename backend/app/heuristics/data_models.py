import datetime
import logging
from typing import List
from ..models.proposal_model import ProposalModel
from ..models.timetable_model import TimetableModel
from ..utils.conversion import parse_duration_seconds
from katmlutils.utils import parse_time

logger = logging.getLogger(__name__)


class ObservationBlock:
    """Represents an observation block for the telescope."""

    def __init__(
        self,
        window_start_time: datetime.time,
        window_end_time: datetime.time,
        duration: int,
        night_observation: bool,
        avoid_sunrise_sunset: bool,
        proposal_model: ProposalModel,
        priority: int = 0,
        preferred_dates: list[tuple[datetime.datetime, datetime.datetime]] | None = None,
        config: dict | None = None,
    ):
        """Create a new observation block.

        Each block has a window during which they can start. An observation can start at any time during this window.

        Args:
            window_start_time (datetime.time): Start time of the observation window.
            window_end_time (datetime.time): End time of the observation window.
            duration (int): Duration of the observation in minutes.
            night_observation (bool): Whether the observation needs to be done at night.
            avoid_sunrise_sunset (bool): Whether to avoid sunrise and sunset times.
            proposal_model (ProposalModel): Additional information about the proposal.
            priority (int, optional): Priority of the observation. Higher values indicate higher priority. Defaults to 0.
            preferred_dates (list[tuple[datetime.datetime, datetime.datetime]] | None, optional): List of preferred date ranges for the observation. Each range is a tuple of (start_datetime, end_datetime). If None, there are no preferred dates. Defaults to None.
            config (dict | None, optional): Configuration dictionary for the observation. If None, this observation will always have a build time. Defaults to None.
        """
        self.window_start_time = window_start_time
        self.window_end_time = window_end_time
        self.priority = priority

        self.proposal_model = proposal_model

        self.start_time: int = None
        """Start time of the observation in minutes since the start of the scheduling period.
        """

        self.duration = duration
        self.night_observation = night_observation
        self.avoid_sunrise_sunset = avoid_sunrise_sunset
        self.preferred_dates = preferred_dates or []
        self.config = config

    @property
    def has_preferred_dates(self) -> bool:
        """Whether this observation has preferred dates that it needs to be scheduled on.

        Returns:
            bool: True if there are preferred dates, False otherwise.
        """
        return bool(self.preferred_dates)

    @property
    def preferred_dates_window(self) -> int:
        """How long the window of preferred dates is.

        Returns:
            int: How many days
        """
        if self.has_preferred_dates:
            total = 0

            for start, end in self.preferred_dates:
                total += (end-start).days

            return total
        else:
            return 365

    @property
    def window_length(self) -> datetime.timedelta:
        """How long the start window is.

        Returns:
            int: Window length.
        """
        start_time = datetime.datetime.combine(datetime.date.today(), self.window_start_time)
        end_time = datetime.datetime.combine(datetime.date.today(), self.window_end_time)

        if start_time >= end_time:
            end_time += datetime.timedelta(days=1)

        
        return end_time - start_time
    
    @property
    def cadence(self) -> bool:
        """Whether the observation is a cadence observation. Checks if it has a window length of an hour or less, and can be scheduled on only 7 days or fewer.

        Returns:
            bool: True if the observation is a cadence observation, otherwise False.
        """
        return self.window_length <= datetime.timedelta(hours=1) and self.preferred_dates_window <= 7

class UnavailableTime:
    """Represents a time in UTC when the telescope is unavailable for scheduling."""

    def __init__(
        self,
        start_time: datetime.time,
        end_time: datetime.time,
        start_day: int,
        end_day: int = None,
    ):
        """ "Create a new unavailable time.

        Args:
            start_time (datetime.time): Start time of the unavailable period. A datetime.time object in UTC.
            end_time (tdatetime.ime): End time of the unavailable period. A datetime.time object in UTC.
            start_day (int): The day index (0-indexed) that the unavailable period starts on.
            end_day (int, optional): The day index (0-indexed) that the unavailable period ends on. If None, the unavailable period will end as soon as possible. Defaults to None.
        """
        self.start_day = start_day
        """Index of the day (0-indexed) that the unavailable period starts on.
        """

        # datetimes are only used to calculate the duration of the period, so just use today's date
        start_datetime = datetime.datetime.combine(datetime.date.today(), start_time)
        end_datetime = datetime.datetime.combine(datetime.date.today(), end_time)

        if start_datetime > end_datetime and end_day is not None and end_day <= start_day:
            raise ValueError("Unavailable block start time is earlier than its end time.")

        if end_day is not None:
            end_datetime += datetime.timedelta(days=end_day - start_day)
        elif end_datetime < start_datetime:
            end_datetime += datetime.timedelta(days=1)

        self.start_time = start_time
        """Start time of the unavailable period in UTC.
        """

        self.duration = int((end_datetime - start_datetime).total_seconds() / 60)
        """How long the telescope will be unavailable for, in minutes.
        """

def order_by(blocks: List['ObservationBlock'], fields: List[str]) -> List['ObservationBlock']:
    """Sort a list of observation blocks by specified fields, similar to Django's order_by.
    
    Fields can be prefixed with '-' to sort in descending order. Without the prefix,
    fields are sorted in ascending order.
    
    Args:
        blocks (List[ObservationBlock]): List of observation blocks to sort.
        fields (List[str]): List of field names to sort by, in order of precedence.
                           Prefix with '-' for descending order (e.g., ['-priority', 'duration']).
    
    Returns:
        List[ObservationBlock]: A new sorted list of observation blocks.
    
    Example:
        >>> blocks = [...]
        >>> sorted_blocks = order_by(blocks, ['-priority', 'duration'])
    """
    # Build sort keys in reverse order of precedence
    sort_keys = []
    for field in reversed(fields):
        descending = field.startswith('-')
        field_name = field.lstrip('-')
        
        sort_keys.append((field_name, descending))
    
    # Apply sorts in reverse order (Python's sort is stable)
    result = blocks.copy()
    for field_name, descending in sort_keys:
        result.sort(key=lambda x: getattr(x, field_name), reverse=descending)
    
    return result


def timetable_to_observation_blocks(timetable: TimetableModel) -> List[ObservationBlock]:
    """Convert observations to blocks and record invalid durations in timetable.info.
    
    Args:
        timetable (TimetableModel): The timetable model containing proposals.
    
    Returns:
        List[ObservationBlock]: A list of observation blocks created from the timetable's proposals.

    Raises:
        ValueError: If no valid observations remain or a preserved observation is invalid.
    """
    
    blocks = []
    warnings: list[str] = []
    
    for proposal in timetable.proposals:
        try:
            duration_minutes = parse_duration_seconds(proposal.simulated_duration) / 60
        except ValueError as exc:
            observation = f"observation {proposal.id} ({proposal.proposal_id})"
            if proposal.scheduled_start_datetime.strip():
                # Do not remove a preserved observation and free its occupied time.
                raise ValueError(f"Cannot preserve {observation}: {exc}") from exc
            message = f"Excluded {observation}: {exc}"
            logger.warning(message)
            warnings.append(message)
            continue

        # Parse LST times
        lst_start = parse_time(proposal.lst_start)
        lst_end = parse_time(proposal.lst_start_end)
        
        # Parse boolean flags
        night_obs = proposal.night_obs.strip().lower() == "yes"
        avoid_sunrise_sunset = proposal.avoid_sunrise_sunset.strip().lower() == "yes"
        
        # Build config dictionary
        pool_resources_set = set(filter(None, proposal.instrument_pool_resources.split(",")))
        config = {
            "product": proposal.instrument_product,
            "instrument_band": proposal.instrument_band,
            "instrument_pool_resources": pool_resources_set,
            "instrument_center_freq": proposal.instrument_center_freq,
        }

        preferred_dates = []
        for start_date, end_date in zip(proposal.preferred_dates_start_date, proposal.preferred_dates_end_date):
            preferred_dates.append(
                (
                    datetime.datetime.fromisoformat(start_date),
                    datetime.datetime.fromisoformat(end_date),
                )
            )

        priority = int(proposal.proposal_id[10:12])
        if priority == 7:
            priority = 1
        
        # Create observation block
        block = ObservationBlock(
            window_start_time=lst_start,
            window_end_time=lst_end,
            duration=duration_minutes,
            night_observation=night_obs,
            avoid_sunrise_sunset=avoid_sunrise_sunset,
            proposal_model=proposal,
            priority=priority,
            preferred_dates=preferred_dates,
            config=config,
        )
        
        blocks.append(block)
    
    if not blocks and warnings:
        raise ValueError("No valid observations remain. " + "\n".join(warnings))
    timetable.info = "\n".join(filter(None, [timetable.info, *warnings]))
    return blocks
