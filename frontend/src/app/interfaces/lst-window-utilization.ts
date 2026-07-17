export interface LSTWindowUtilization {
    start: string;
    end: string;
    day_scheduled: number;
    day_duration: number;
    night_scheduled: number;
    night_duration: number;
}

export interface LSTWindowUtilizationResponse {
    bin_labels: string[];
    utilization_windows: LSTWindowUtilization[][];
}
