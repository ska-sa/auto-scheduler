from datetime import datetime, timezone
from ..models.unavailable_time import UnavailableTime
from ..models.unavailable_time_model import UnavailableTimeModel


def _parse_utc_datetime(str_datetime: str) -> datetime:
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

def unavailable_time_model_to_unavailable_time(model: UnavailableTimeModel) -> UnavailableTime:
    """
    Converts an UnavailableTimeModel to an UnavailableTime.

    Args:
        model (UnavailableTimeModel): The unavailable time model from the API.

    Returns:
        UnavailableTime: The converted unavailable time.
    """
    return UnavailableTime(
        start_datetime=_parse_utc_datetime(model.start_datetime),
        end_datetime=_parse_utc_datetime(model.end_datetime),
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
        start_datetime=unavailable_time.start_datetime.replace(tzinfo=timezone.utc).isoformat().replace("+00:00", "Z"),
        end_datetime=unavailable_time.end_datetime.replace(tzinfo=timezone.utc).isoformat().replace("+00:00", "Z"),
        label=unavailable_time.label,
    )
