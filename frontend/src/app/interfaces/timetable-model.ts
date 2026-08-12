import { ProposalModel } from './proposal-model';

export interface TimetableModel {
    id?: number;
    name: string;
    start_date: string;
    end_date: string;
    maintenance_on: boolean;
    proposals: ProposalModel[];
    scheduling_method: string; // default: 'genetic_algorithm'
    created_by?: string;
    csv_filename?: string;
    date_created?: string;
    date_modified?: string;
}
