import { Proposal } from "./proposal";

export interface Timetable {
    id: number;
    name: string;
    start_date: Date;
    end_date: Date;
    is_flight: boolean;
    proposals: Proposal[];
}
