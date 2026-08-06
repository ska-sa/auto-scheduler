import { Proposal } from "./proposal";

export interface Timetable {
    id: number;
    name: string;
    start_date: Date;
    end_date: Date;
    maintenance_on: boolean;
    proposals: Proposal[];
    scheduling_method: string;
    created_by?: string;
    csv_filename?: string;
    date_created?: string;
    date_modified?: string;
}
