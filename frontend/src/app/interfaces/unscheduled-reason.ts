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

const DAY_MS = 24 * 60 * 60 * 1000;
const MEERKAT_LONGITUDE_HOURS = 21.4430 / 15;
const SIDEREAL_DAYS_PER_SOLAR_DAY = 1.00273790935;

export function unscheduledReasonMessage(reason: UnscheduledReason, related: string | null): string {
    const blockedBy = related ?? 'unavailable time';
    switch (reason) {
        case UnscheduledReason.OUTSIDE_TIMETABLE: return "Outside the timetable's dates";
        case UnscheduledReason.PREFERRED_DATES: return 'Outside its preferred dates';
        case UnscheduledReason.LST_WINDOW_TOO_NARROW: return 'Its LST start window is too narrow to start in on this day';
        case UnscheduledReason.LST_WINDOW: return 'Outside its LST start window';
        case UnscheduledReason.PAST_END: return 'Would run past the end of the timetable';
        case UnscheduledReason.NIGHT_OBSERVATION: return 'Night observation would run outside the night';
        case UnscheduledReason.SUNRISE_SUNSET: return 'Would run during sunrise or sunset';
        case UnscheduledReason.UNAVAILABLE: return 'Would run during unavailable time';
        case UnscheduledReason.NO_TIME_FOR_BUILD: return `No time to build the subarray (blocked by ${blockedBy})`;
        case UnscheduledReason.NO_TIME_FOR_PHASE_UP: return `No time for phase-up (blocked by ${blockedBy})`;
        case UnscheduledReason.NO_TIME_FOR_BUILD_AND_PHASE_UP: return `No time to build the subarray and phase up (blocked by ${blockedBy})`;
        case UnscheduledReason.HIGHER_RANKED: return `${related} was scheduled here instead (higher ranked)`;
        case UnscheduledReason.BUSY: return `Would clash with ${related}`;
        case UnscheduledReason.HELD_BACK: return `Held back so that higher-ranked ${related} could be scheduled`;
        case UnscheduledReason.NO_GAP: return `Not enough gap after ${related ?? 'the previous observation'}`;
    }
}

// Approximates katmlutils.lst_to_utc: the UTC time on `date` (midnight UTC) when the LST at MeerKAT is `lst` ("HH:MM[:SS]").
function lstToUtc(date: Date, lst: string): Date {
    const [hours, minutes, seconds = 0] = lst.split(':').map(Number);
    const daysSinceJ2000 = (date.getTime() - Date.UTC(2000, 0, 1, 12)) / DAY_MS;
    const lstAtMidnight = 18.697374558 + 24.06570982441908 * daysSinceJ2000 + MEERKAT_LONGITUDE_HOURS;
    const siderealHoursAfterMidnight = (((hours + minutes / 60 + seconds / 3600 - lstAtMidnight) % 24) + 24) % 24;
    return new Date(date.getTime() + siderealHoursAfterMidnight / SIDEREAL_DAYS_PER_SOLAR_DAY * 60 * 60 * 1000);
}

// The observation's LST start window on each timetable day within its preferred dates, like the heuristic scheduler.
export function getStartWindows(observation: Proposal, timetableStart: Date, timetableEnd: Date): { start: Date; end: Date }[] {
    const toDay = (date: Date) => date.toISOString().slice(0, 10);
    const windows: { start: Date; end: Date }[] = [];

    for (let day = timetableStart.getTime(); day <= timetableEnd.getTime(); day += DAY_MS) {
        const date = new Date(day);
        const isPreferred = observation.preferred_dates_start_date.length === 0 || observation.preferred_dates_start_date.some(
            (start, i) => toDay(start) <= toDay(date) && toDay(date) <= toDay(observation.preferred_dates_end_date[i])
        );
        if (!isPreferred) {
            continue;
        }

        const start = lstToUtc(date, observation.lst_start_time);
        let end = lstToUtc(date, observation.lst_start_end_time);
        if (end < start) {
            end = new Date(end.getTime() + DAY_MS);
        }
        windows.push({ start, end });
    }
    return windows;
}
