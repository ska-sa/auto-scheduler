import { Proposal } from "./proposal";

export interface Timetable {
    id: number;
    name: string;
    start_date: Date;
    end_date: Date;
    flight_block: boolean;
    proposals: Proposal[];
}
