import numpy as np
import pytest

from datetime import date, time

from app.heuristics.environment import AutoSchedulerEnv
from app.heuristics.data_models import ObservationBlock, UnavailableTime


def test_maintenance_clash():
    env = AutoSchedulerEnv(
        blocks=[
            ObservationBlock(
                time(23, 30),
                time(3, 30),
                28001 / 60,
                False,
                False,
                None,
            ),
        ],
        start_date=date(2026, 7, 1),
        num_days=1,
        minutes_per_slot=15,
        unavailable_times=[
            UnavailableTime(
                start_time=time(6),
                end_time=time(15),
                start_day=0,
            )
        ],
    )

    env.reset()

    assert not np.any(env.block_valid_start_times[0])
