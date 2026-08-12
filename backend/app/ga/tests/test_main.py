import pytest
from datetime import datetime, timedelta
from unittest.mock import patch

from ...models.unavailable_time import UnavailableTime
from ..main import _is_time_available


def dt(hour: int, minute: int = 0) -> datetime:
    """Builds a datetime on a fixed reference date for readability in test cases."""
    return datetime(2026, 6, 22, hour, minute)


# Unavailable block used by every case below: 10:00 - 12:00
BLOCK = UnavailableTime(
    start_datetime=dt(10),
    end_datetime=dt(12),
    label="Test Block",
)


@pytest.mark.parametrize(
    "candidate_start, candidate_end, expected_available",
    [
        # Overlaping blocks
        (dt(9), dt(11), False),
        (dt(11), dt(13), False),
        (dt(10, 30), dt(11, 30), False),
        (dt(10), dt(12), False),
        (dt(11), dt(12), False),
        (dt(9), dt(10, 1), False),
        (dt(11, 59), dt(13), False),

        # No overlap
        (dt(6), dt(8), True),
        (dt(14), dt(16), True),
        (dt(8), dt(10), True),
    ],
)
def test_is_time_available_overlap_cases(
    candidate_start: datetime, candidate_end: datetime, expected_available: bool
):
    """
    Tests that _is_time_available detects a clash in every arrangement where two intervals intersect.

    Args:
        candidate_start (datetime): Start of the window being checked.
        candidate_end (datetime): End of the window being checked.
        expected_available (bool): Whether the window should be considered available.
    """
    with patch("app.ga.main.UNAVAILABLE_TIMES", [BLOCK]):
        result = _is_time_available(candidate_start, candidate_end)

    assert result == expected_available, (
        f"Observation {candidate_start.strftime('%H:%M')}-{candidate_end.strftime('%H:%M')} "
        f"vs block 10:00-12:00: expected "
        f"{'available' if expected_available else 'clash'}, got "
        f"{'available' if result else 'clash'}"
    )

def test_is_time_available_with_no_blocks():
    """Tests that any window is available when no unavailable times are configured."""
    with patch("app.ga.main.UNAVAILABLE_TIMES", []):
        assert _is_time_available(dt(10), dt(12)) is True
