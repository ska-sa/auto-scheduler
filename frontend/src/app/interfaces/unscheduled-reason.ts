import { Proposal } from './proposal';

// Matches UnscheduledReason in the backend: lower values win when several apply to a timeslot.
export enum UnscheduledReason {
    OUTSIDE_TIMETABLE = 0, // Frontend only: the backend only gives reasons within the timetable
    PREFERRED_DATES = 1,
    LST_WINDOW_TOO_NARROW = 2,
    LST_WINDOW = 3,
    PAST_END = 4,
    NIGHT_OBSERVATION = 5,
    SUNRISE_SUNSET = 6,
    UNAVAILABLE = 7,
    NO_TIME_FOR_BUILD = 8,
    NO_TIME_FOR_PHASE_UP = 9,
    NO_TIME_FOR_BUILD_AND_PHASE_UP = 10,
    HIGHER_RANKED = 11,
    BUSY = 12,
    HELD_BACK = 13,
    NO_GAP = 14,
}

export interface UnscheduledReasonRangeModel {
    reason: UnscheduledReason;
    start_datetime: string;
    end_datetime: string;
    related_observation_id: string | null;
}

export interface UnscheduledReasonsModel {
    start_windows: { start_datetime: string; end_datetime: string }[];
    reasons: UnscheduledReasonRangeModel[];
}

export interface UnscheduledReasonRange {
    reason: UnscheduledReason;
    start: Date;
    end: Date;
    message: string;
}

export interface UnscheduledReasons {
    observation: Proposal;
    startWindows: { start: Date; end: Date }[];
    ranges: UnscheduledReasonRange[];
}

// Hardcoded to the scheduler's defaults for now.
export const BUILD_SECONDS = 30 * 60;
export const PHASE_UP_SECONDS = 15 * 60;

export function unscheduledReasonMessage(reason: UnscheduledReason, related: string | null): string {
    const blockedBy = related ? ` (blocked by ${related})` : '';
    switch (reason) {
        case UnscheduledReason.OUTSIDE_TIMETABLE: return "Outside the timetable's dates";
        case UnscheduledReason.PREFERRED_DATES: return 'Outside its preferred dates';
        case UnscheduledReason.LST_WINDOW_TOO_NARROW: return 'Its LST start window is too narrow to start in on this day';
        case UnscheduledReason.LST_WINDOW: return 'Outside its LST start window';
        case UnscheduledReason.PAST_END: return 'Would run past the end of the timetable';
        case UnscheduledReason.NIGHT_OBSERVATION: return 'Night observation would run outside the night';
        case UnscheduledReason.SUNRISE_SUNSET: return 'Would run during sunrise or sunset';
        case UnscheduledReason.UNAVAILABLE: return 'Would run during unavailable time';
        case UnscheduledReason.NO_TIME_FOR_BUILD: return `No time to build the subarray${blockedBy}`;
        case UnscheduledReason.NO_TIME_FOR_PHASE_UP: return `No time for phase-up${blockedBy}`;
        case UnscheduledReason.NO_TIME_FOR_BUILD_AND_PHASE_UP: return `No time to build the subarray and phase up${blockedBy}`;
        case UnscheduledReason.HIGHER_RANKED: return `${related} was scheduled here instead (higher ranked)`;
        case UnscheduledReason.BUSY: return `Would clash with ${related}`;
        case UnscheduledReason.HELD_BACK: return `Held back so that higher-ranked ${related} could be scheduled`;
        case UnscheduledReason.NO_GAP: return `Not enough gap after ${related ?? 'the previous observation'}`;
    }
}
