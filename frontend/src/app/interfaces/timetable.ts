import { Proposal } from "./proposal";

export interface Timetable {
    id: number;
    name: string;
    start_date: Date;
    end_date: Date;
    maintenance_on: boolean;
    proposals: Proposal[];
    scheduling_method: string;
}
