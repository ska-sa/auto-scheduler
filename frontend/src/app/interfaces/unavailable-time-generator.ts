import { toOrdinal } from "../utils";
import { UnavailableTime } from "./unavailable-time";

type repeatOption = {
    type: 'none' | 'every_n_days' | 'every_n_weeks' | 'every_n_months',
    n: number,
};
export interface UnavailableTimeGenerator {
    label: string;
    start_datetime: Date;
    duration_minutes: number;
    repeat: repeatOption;

}

export function customRepeatLabel(unavailableTimeGenerator: UnavailableTimeGenerator, otherRepeat: UnavailableTimeGenerator['repeat'] | null = null): string {
    const repeat = otherRepeat ?? unavailableTimeGenerator.repeat;
    if (repeat.type === 'none') return 'Does not repeat';
    else if (repeat.type === 'every_n_days') {
        return (repeat.n == 1) ? 'Daily' : `Every ${repeat.n} days`;
    }
    else if (repeat.type === 'every_n_weeks') {
        const weekday = unavailableTimeGenerator.start_datetime.toLocaleString('en-US', { weekday: 'long' });
        return (repeat.n == 1) ? `Weekly on ${weekday}` : `Every ${repeat.n} weeks on ${weekday}`;
    }
    else if (repeat.type === 'every_n_months') {
        const date = toOrdinal(unavailableTimeGenerator.start_datetime.getDate());
        return (repeat.n == 1) ? `Monthly on the ${date}` : `Every ${repeat.n} months on the ${date}`;
    }
    const unit = {every_n_days: 'days', every_n_weeks: 'weeks', every_n_months: 'months' }[repeat.type] ?? repeat.type;
    return `Every ${repeat.n} ${unit}`;
  }

export function generateRepeatedUnavailableTimes(generator: UnavailableTimeGenerator, startDate: Date, endDate: Date): UnavailableTime[] {
    const result: UnavailableTime[] = [];
    const repeat = generator.repeat;

    if (generator.start_datetime > endDate) {
        return result;
    }

    let currentDate = new Date(generator.start_datetime);
    if (currentDate < startDate && repeat.type !== 'none' && repeat.n > 0) {
        if (repeat.type === 'every_n_days') {
            const daysDiff = Math.ceil((startDate.getTime() - currentDate.getTime()) / (1000 * 60 * 60 * 24));
            const increments = Math.ceil(daysDiff / repeat.n);
            currentDate.setDate(currentDate.getDate() + increments * repeat.n);
        }
        else if (repeat.type === 'every_n_weeks') {
            const weeksDiff = Math.ceil((startDate.getTime() - currentDate.getTime()) / (1000 * 60 * 60 * 24 * 7));
            const increments = Math.ceil(weeksDiff / repeat.n);
            currentDate.setDate(currentDate.getDate() + increments * repeat.n * 7);
        }
        else if (repeat.type === 'every_n_months') {
            const monthsDiff = (startDate.getFullYear() - currentDate.getFullYear()) * 12 + (startDate.getMonth() - currentDate.getMonth());
            const increments = Math.ceil(monthsDiff / repeat.n);
            currentDate.setMonth(currentDate.getMonth() + increments * repeat.n);
        }

    }

    for (let i = 0; i < 1000; i++) { // Limit to 1000 iterations to prevent infinite loops
        if (currentDate > endDate) {
            return result;
        }
        if (currentDate >= startDate) {
            const entry = {
                label: generator.label,
                start_datetime: new Date(currentDate),
                end_datetime: new Date(currentDate.getTime() + generator.duration_minutes * 60000),
            };
            result.push(entry);
        }
        if (repeat.type === 'none' || repeat.n <= 0) {
            return result;
        }
        switch (repeat.type) {
            case 'every_n_days':
                currentDate.setDate(currentDate.getDate() + repeat.n);
                break;
            case 'every_n_weeks':
                currentDate.setDate(currentDate.getDate() + repeat.n * 7);
                break;
            case 'every_n_months':
                currentDate.setMonth(currentDate.getMonth() + repeat.n);
                break;
        }

    }

    return result;
}
