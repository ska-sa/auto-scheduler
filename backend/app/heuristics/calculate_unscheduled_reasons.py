import datetime
import math

import numpy as np

from .data_models import TimetableModel, ProposalModel
from ..models.unscheduled_reason import UnscheduledReason, UnscheduledReasonRange
from .environment import AutoSchedulerEnv
from ..utils import build_block
from ..utils.conversion import parse_utc_datetime


def calculate_unscheduled_reasons(
    timetable: TimetableModel,
    observation: ProposalModel,
    env: AutoSchedulerEnv,
) -> list[UnscheduledReasonRange]:
    """Get the reasons an unscheduled observation can't start at each timeslot, grouped into ranges.

    Scheduling reasons describe the run the observation was added in: observations scheduled in earlier runs were
    fixed (unavailable time to the scheduler), observations scheduled in the same run competed with it, and later runs are ignored.

    Args:
        timetable (TimetableModel): The timetable the observation belongs to
        observation (ProposalModel): The unscheduled observation
        env (AutoSchedulerEnv): Single-observation environment for the timetable, created with track_constraint_reasons

    Returns:
        list[UnscheduledReasonRange]: Ranges of consecutive timeslots with the same reason and related observation, in order. Valid timeslots are left out.
    """
    num_slots = env.num_slots
    minutes_per_slot = env.minutes_per_slot

    reasons: list[int] = env.constraint_reasons[0].tolist()
    related: list[str | None] = [None] * num_slots

    def apply(reason: UnscheduledReason, start: int, end: int, related_id: str | None = None):
        for slot in range(max(0, start), min(num_slots, end)):
            if reasons[slot] == 0 or reasons[slot] > reason:
                reasons[slot] = reason
                related[slot] = related_id

    def to_slots(seconds: float) -> int:
        return math.ceil(seconds / (60 * minutes_per_slot))

    run = observation.scheduling_run

    # Without a run (e.g. GA timetables) only the constraints are known
    if run is not None:
        duration_slots = math.ceil(env.block_durations[0] / minutes_per_slot)

        unavailable = env.unavailable_time_schedule.copy()
        fixed_ids: list[str | None] = [None] * num_slots
        same_run: list[tuple[int, int, int, ProposalModel]] = []  # (prep_start, start, end, observation)

        for proposal in timetable.proposals:
            if proposal.id == observation.id or not proposal.scheduled_start_datetime.strip():
                continue

            proposal_run = proposal.scheduling_run if proposal.scheduling_run is not None else 0
            if proposal_run > run:
                continue

            start = int((parse_utc_datetime(proposal.scheduled_start_datetime) - env.start_date).total_seconds() // (60 * minutes_per_slot))
            end = start + to_slots(float(proposal.simulated_duration))

            if proposal_run < run:
                # Matches how the scheduler turned earlier runs into unavailable time (always 1800s build)
                prep_start = start - to_slots(1800 + proposal.phase_up_time)
                unavailable[max(0, prep_start):max(0, end)] = 1
                for slot in range(max(0, prep_start), min(num_slots, end)):
                    fixed_ids[slot] = proposal.id
                apply(UnscheduledReason.BUSY, prep_start - duration_slots + 1, end, proposal.id)
            else:
                prep_start = start - to_slots(proposal.phase_up_time) - to_slots(proposal.build_time)
                same_run.append((prep_start, start, end, proposal))

        same_run.sort(key=lambda scheduled: scheduled[1])

        # unavailable_before[i] = number of unavailable slots before slot i
        unavailable_before = np.concatenate(([0], np.cumsum(unavailable)))

        # Replays AutoSchedulerEnv._enough_time_for_building_subarray at every slot
        phase_up_slots = to_slots(env._get_phase_up_time(0))
        previous_idx = -1
        for slot in range(num_slots):
            while previous_idx + 1 < len(same_run) and same_run[previous_idx + 1][2] <= slot:
                previous_idx += 1
            previous = same_run[previous_idx] if previous_idx >= 0 else None

            earliest_free = previous[2] if previous else 0
            previous_id = previous[3].id if previous else None

            # The scheduler forgets the previous observation after unavailable time, so it always builds
            if previous and unavailable_before[slot + 1] - unavailable_before[earliest_free] == 0:
                previous_observation = previous[3]
            else:
                previous_observation = None

            build_slots = env.build_time_num_slots if build_block.requires_build(previous_observation, observation) else 0
            preparation_slots = build_slots + phase_up_slots

            if preparation_slots == 0:
                if slot - earliest_free < env.min_slots_between_blocks:
                    apply(UnscheduledReason.NO_GAP, slot, slot + 1, previous_id)
                continue

            preparation_start = slot - preparation_slots
            if preparation_start < earliest_free:
                blocking_id = previous_id
            elif unavailable_before[slot] - unavailable_before[preparation_start] > 0:
                blocking_id = next((fixed_ids[i] for i in range(preparation_start, slot) if fixed_ids[i] is not None), None)
            else:
                continue

            if build_slots and phase_up_slots:
                reason = UnscheduledReason.NO_TIME_FOR_BUILD_AND_PHASE_UP
            elif build_slots:
                reason = UnscheduledReason.NO_TIME_FOR_BUILD
            else:
                reason = UnscheduledReason.NO_TIME_FOR_PHASE_UP
            apply(reason, slot, slot + 1, blocking_id)

        # HIGHER_RANKED outranks BUSY, so only apply it where nothing else stopped this observation
        for _, start, _, proposal in same_run:
            if 0 <= start < num_slots and reasons[start] == 0:
                apply(UnscheduledReason.HIGHER_RANKED, start, start + 1, proposal.id)

        for prep_start, _, end, proposal in same_run:
            apply(UnscheduledReason.BUSY, prep_start - duration_slots + 1, end, proposal.id)

    grouped_reasons: list[UnscheduledReasonRange] = []
    range_start = 0

    for i in range(1, num_slots + 1):
        if i >= num_slots or reasons[i] != reasons[range_start] or related[i] != related[range_start]:
            if reasons[range_start] != 0:
                start_datetime = env.start_date + datetime.timedelta(minutes=minutes_per_slot * range_start)
                end_datetime = env.start_date + datetime.timedelta(minutes=minutes_per_slot * i)

                grouped_reasons.append(UnscheduledReasonRange(
                    reason=reasons[range_start],
                    start_datetime=start_datetime.replace(tzinfo=datetime.timezone.utc),
                    end_datetime=end_datetime.replace(tzinfo=datetime.timezone.utc),
                    related_observation_id=related[range_start],
                ))

            range_start = i

    return grouped_reasons
