from datetime import datetime, timezone
import math
from ..models.unavailable_time import UnavailableTime
from ..models.unavailable_time_model import UnavailableTimeModel


def parse_duration_seconds(value: str) -> float:
    """Parse an observation's duration without accepting NaN or infinity.

    Args:
        value (str): The simulated_duration value supplied for an observation.

    Returns:
        float: A finite, positive duration in seconds.

    Raises:
        ValueError: If simulated_duration is not a finite, positive number.
    """
    message = f"simulated_duration={value!r} must be a finite number greater than zero"
    try:
        duration = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(message) from exc
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError(message)
    return duration


def parse_utc_datetime(str_datetime: str) -> datetime:
    """
    Parse an API datetime into the scheduler's naive-UTC representation.
    
    Args:
        str_datetime (str): A str format of a datetime.
    
    Returns:
        parsed_datetime (datetime): A parsed datetime object.
    """
    parsed: datetime = datetime.fromisoformat(str_datetime)
    if parsed.tzinfo is not None:
        return parsed.astimezone(timezone.utc).replace(tzinfo=None)
    return parsed


def format_utc_datetime(datetime_object: datetime) -> str:
    """
    Serialize an internal naive-UTC scheduler datetime as an explicit UTC value.
    
    Args:
        datetime_object (datetime): A datetime object.

    Returns:
        str_datetime (str): A string version of a datetime object.
    """
    return datetime_object.replace(tzinfo=timezone.utc).isoformat().replace("+00:00", "Z")

def unavailable_time_model_to_unavailable_time(model: UnavailableTimeModel) -> UnavailableTime:
    """
    Converts an UnavailableTimeModel to an UnavailableTime.

    Args:
        model (UnavailableTimeModel): The unavailable time model from the API.

    Returns:
        UnavailableTime: The converted unavailable time.
    """
    return UnavailableTime(
        start_datetime=parse_utc_datetime(model.start_datetime),
        end_datetime=parse_utc_datetime(model.end_datetime),
        label=model.label,
    )

def unavailable_time_to_unavailable_time_model(
    unavailable_time: UnavailableTime,
) -> UnavailableTimeModel:
    """
    Converts an UnavailableTimeModel to an UnavailableTime.

    Args:
        unavailable_time (UnavailableTime): The unavailable time from the scheduler.

    Returns:
        UnavailableTimeModel: The converted unavailable time model.
    """
    return UnavailableTimeModel(
        start_datetime=format_utc_datetime(unavailable_time.start_datetime),
        end_datetime=format_utc_datetime(unavailable_time.end_datetime),
        label=unavailable_time.label,
    )
