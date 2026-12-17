import datetime
import math

import numpy as np

from .data_models import TimetableModel, ProposalModel
from ..models.unscheduled_reason import StartWindow, UnscheduledReason, UnscheduledReasonRange, UnscheduledReasons
from .environment import AutoSchedulerEnv
from .simple_heuristic import is_held_back, update_duration_limit
from ..utils.conversion import parse_utc_datetime


def calculate_unscheduled_reasons(
    timetable: TimetableModel,
    observation: ProposalModel,
    env: AutoSchedulerEnv,
    higher_ranked: list[ProposalModel],
) -> UnscheduledReasons:
    """Get the reasons an unscheduled observation can't start at each timeslot, grouped into ranges, and its start windows.

    Scheduling reasons describe the run the observation was added in: observations scheduled in earlier runs were
    fixed (unavailable time to the scheduler), observations scheduled in the same run competed with it, and later runs are ignored.

    Args:
        timetable (TimetableModel): The timetable the observation belongs to
        observation (ProposalModel): The unscheduled observation
        env (AutoSchedulerEnv): Environment for the timetable, created with track_constraint_reasons, with the observation as block 0
            followed by the higher-ranked observations that have preferred dates (unscheduled)
        higher_ranked (list[ProposalModel]): Observations from the same run that the scheduler ranked above this one, in order

    Returns:
        UnscheduledReasons: Start windows from the observation's LST window and preferred dates, and ranges of consecutive
            timeslots with the same reason and related observation, in order. Valid timeslots are left out of the ranges.
    """
    num_slots = env.num_slots
    minutes_per_slot = env.minutes_per_slot

    def slot_datetime(slot: int) -> datetime.datetime:
        return (env.start_date + datetime.timedelta(minutes=minutes_per_slot * slot)).replace(tzinfo=datetime.timezone.utc)

    reasons: list[int] = env.constraint_reasons[0].tolist()

    # The environment only replaces a higher-numbered reason with a lower one, so the slots it opened in the LST window
    # are exactly those left at 0 or given a reason after LST_WINDOW
    start_windows: list[StartWindow] = []
    window_start = None
    for slot in range(num_slots + 1):
        if slot < num_slots and (reasons[slot] == 0 or reasons[slot] > UnscheduledReason.LST_WINDOW):
            if window_start is None:
                window_start = slot
        elif window_start is not None:
            start_windows.append(StartWindow(start_datetime=slot_datetime(window_start), end_datetime=slot_datetime(slot)))
            window_start = None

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

            reason = env.preparation_reason(0, slot, earliest_free, previous_observation, unavailable)
            if reason is None:
                continue

            preparation_start = slot - sum(env.preparation_slots(0, previous_observation))
            if reason == UnscheduledReason.NO_GAP or preparation_start < earliest_free:
                blocking_id = previous_id
            else:
                blocking_id = next((fixed_ids[i] for i in range(preparation_start, slot) if fixed_ids[i] is not None), None)

            apply(reason, slot, slot + 1, blocking_id)

        # HIGHER_RANKED outranks BUSY, so only apply it where nothing else stopped this observation
        higher_ranked_ids = {proposal.id for proposal in higher_ranked}
        for _, start, _, proposal in same_run:
            if proposal.id in higher_ranked_ids and 0 <= start < num_slots and reasons[start] == 0:
                apply(UnscheduledReason.HIGHER_RANKED, start, start + 1, proposal.id)

        # Replays HeuristicAgent.select_action holding observations back: unscheduled higher-ranked observations that are
        # running out of time to start (only ones with preferred dates) limit how long the chosen observation can be
        start_slots = {proposal.id: start for _, start, _, proposal in same_run}
        for slot in range(num_slots):
            if reasons[slot] != 0:
                continue

            duration_limit = None
            held_back_for = None
            for block_id in range(1, env.num_blocks):
                proposal = env.blocks[block_id].proposal_model
                if start_slots.get(proposal.id, num_slots) <= slot:
                    continue

                block_duration_slots = math.ceil(env.block_durations[block_id] / minutes_per_slot)
                if slot + block_duration_slots > num_slots or is_held_back(block_duration_slots, duration_limit):
                    continue

                new_limit = update_duration_limit(duration_limit, env.must_schedule_before(block_id, slot), minutes_per_slot)
                if new_limit != duration_limit:
                    duration_limit = new_limit
                    held_back_for = proposal.id

            if is_held_back(duration_slots, duration_limit):
                apply(UnscheduledReason.HELD_BACK, slot, slot + 1, held_back_for)

        for prep_start, _, end, proposal in same_run:
            apply(UnscheduledReason.BUSY, prep_start - duration_slots + 1, end, proposal.id)

    grouped_reasons: list[UnscheduledReasonRange] = []
    range_start = 0

    for i in range(1, num_slots + 1):
        if i >= num_slots or reasons[i] != reasons[range_start] or related[i] != related[range_start]:
            if reasons[range_start] != 0:
                grouped_reasons.append(UnscheduledReasonRange(
                    reason=reasons[range_start],
                    start_datetime=slot_datetime(range_start),
                    end_datetime=slot_datetime(i),
                    related_observation_id=related[range_start],
                ))

            range_start = i

    return UnscheduledReasons(start_windows=start_windows, reasons=grouped_reasons)
