export interface LSTWindow {
    window_start: string;   // e.g. "00:00"
    window_end: string;     // e.g. "01:00"
    available_seconds: number;
    observation_seconds: number;
}
