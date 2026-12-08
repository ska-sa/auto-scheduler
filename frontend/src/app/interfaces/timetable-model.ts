import { ProposalModel } from './proposal-model';
import { ResourceAvailability } from './resource-availability-model';
import { TimetableVisibility } from './timetable-visibility';
import { UnavailableTimeModel } from './unavailable-time-model';

export interface TimetableModel {
    id?: number;
    name: string;
    start_date: string;
    end_date: string;
    is_public: TimetableVisibility;
    unavailable_times: UnavailableTimeModel[];
    proposals: ProposalModel[];
    scheduling_method: string; // default: 'genetic_algorithm'
    status: "pending" | "completed" | "failed";
    created_by?: string;
    csv_filename?: string;
    date_created?: string;
    date_modified?: string;
    info?: string;
    resource_availability: ResourceAvailability;
}
