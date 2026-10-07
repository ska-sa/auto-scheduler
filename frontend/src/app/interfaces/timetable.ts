import { Proposal } from "./proposal";
import { UnavailableTime } from "./unavailable-time";

export interface Timetable {
    id: number;
    name: string;
    start_date: Date;
    end_date: Date;
    is_public: "yes" | "no";
    unavailable_times: UnavailableTime[];
    proposals: Proposal[];
    scheduling_method: string;
    status: "pending" | "completed" | "failed";
    created_by?: string;
    csv_filename?: string;
    date_created?: string;
    date_modified?: string;
}
