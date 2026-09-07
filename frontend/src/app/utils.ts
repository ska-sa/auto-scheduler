import { Proposal } from './interfaces/proposal';
import { ProposalModel } from './interfaces/proposal-model';
import { UnavailableTime } from './interfaces/unavailable-time';
import { UnavailableTimeModel } from './interfaces/unavailable-time-model';

/** Parses a "YYYY-MM-DD HH:MM:SS" timestamp (stored in UTC by the backend) into a Date. */
export function parseUtcDateTime(value?: string): Date | null {
    if (!value) return null;
    return new Date(value.replace(' ', 'T') + 'Z');
}

export function proposalToProposalModel(proposal: Proposal): ProposalModel {
    return {
        id: proposal.id?.toString(),
        description: proposal.description,
        proposal_id: proposal.proposal_id,
        owner_email: proposal.owner_email,
        instrument_product: proposal.instrument_product,
        instrument_integration_time: proposal.instrument_integration_time.toString(),
        instrument_band: proposal.instrument_band,
        instrument_pool_resources: proposal.instrument_pool_resources,
        instrument_center_freq: proposal.instrument_center_freq,
        lst_start: proposal.lst_start_time,
        lst_start_end: proposal.lst_start_end_time,
        simulated_duration: proposal.simulated_duration.toString(),
        night_obs: proposal.night_obs ? 'yes' : 'no',
        avoid_sunrise_sunset: proposal.avoid_sunrise_sunset ? 'yes' : 'no',
        minimum_antennas: proposal.minimum_antennas.toString(),
        general_comments: proposal.general_comments,
        // Added preferred dates conversion and handling empty preferred dates
        preferred_dates_start_date: proposal.preferred_dates_start_date == null ? [] : proposal.preferred_dates_start_date.map(date => date.toISOString().split('T')[0]),
        preferred_dates_end_date: proposal.preferred_dates_end_date == null ? [] : proposal.preferred_dates_end_date.map(date => date.toISOString().split('T')[0]),
        scheduled_start_datetime: proposal.scheduled_start_datetime ? proposal.scheduled_start_datetime.toISOString() : '',
        build_time: Number(proposal.build_time ?? 0)
    };
}

export function proposalModelToProposal(proposalModel: ProposalModel): Proposal {
    return {
        id: Number(proposalModel.id),
        description: proposalModel.description,
        proposal_id: proposalModel.proposal_id,
        owner_email: proposalModel.owner_email,
        instrument_product: proposalModel.instrument_product,
        instrument_integration_time: Number(proposalModel.instrument_integration_time),
        instrument_band: proposalModel.instrument_band,
        instrument_pool_resources: proposalModel.instrument_pool_resources,
        instrument_center_freq: proposalModel.instrument_center_freq,
        lst_start_time: proposalModel.lst_start,
        lst_start_end_time: proposalModel.lst_start_end,
        simulated_duration: Number(proposalModel.simulated_duration),
        night_obs: proposalModel.night_obs.toLowerCase() == 'yes',
        avoid_sunrise_sunset: proposalModel.avoid_sunrise_sunset.toLowerCase() == 'yes',
        minimum_antennas: Number(proposalModel.minimum_antennas),
        general_comments: proposalModel.general_comments,
        // Added preferred dates conversion and haddling empty preferred dates
        preferred_dates_end_date: proposalModel.preferred_dates_end_date == null ? [] : proposalModel.preferred_dates_end_date.map(dateStr => new Date(dateStr)),
        preferred_dates_start_date: proposalModel.preferred_dates_start_date == null ? [] : proposalModel.preferred_dates_start_date.map(dateStr => new Date(dateStr)),
        avoid_dates_start_date: [],
        avoid_dates_end_date: [],
        score: Number(1),
        scheduled_start_datetime: proposalModel.scheduled_start_datetime ? new Date(proposalModel.scheduled_start_datetime) : null,
        build_time: Number(proposalModel.build_time ?? 0)
    };
}

export function unavailableTimeModelToUnavailableTime(model: UnavailableTimeModel): UnavailableTime {
  return {
    start_datetime: new Date(model.start_datetime),
    end_datetime: new Date(model.end_datetime),
    label: model.label || '',
  };
}

export function unavailableTimeToUnavailableTimeModel(ut: UnavailableTime): UnavailableTimeModel {
  return {
    start_datetime: ut.start_datetime.toISOString(),
    end_datetime: ut.end_datetime.toISOString(),
    label: ut.label,
  };
}

export function toOrdinal(n: number): string {
    const s = ["th", "st", "nd", "rd"];
    const v = n % 100;
    return n + (s[(v - 20) % 10] || s[v] || s[0]);
}
