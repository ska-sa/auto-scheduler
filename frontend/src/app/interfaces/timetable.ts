import { Proposal } from "./proposal";
import { UnavailableTime } from "./unavailable-time";

export interface Timetable {
    id: number;
    name: string;
    start_date: Date;
    end_date: Date;
    unavailable_times: UnavailableTime[];
    proposals: Proposal[];
    scheduling_method: string;
}
