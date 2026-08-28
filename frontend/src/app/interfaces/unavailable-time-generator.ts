type repeatOption = 'none' | 'every_n_days' | 'every_n_weeks' | 'every_n_months';

export interface UnavailableTimeGenerator {
    label: string;
    start_datetime: Date;
    duration_minutes: number;
    repeat: repeatOption;

} 