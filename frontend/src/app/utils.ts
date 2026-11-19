import { environment } from '../environments/environment';
import { Proposal } from './interfaces/proposal';
import { ProposalModel } from './interfaces/proposal-model';
import { UnavailableTime } from './interfaces/unavailable-time';
import { UnavailableTimeModel } from './interfaces/unavailable-time-model';
import Papa from 'papaparse';

type CsvRow = Record<string, unknown>;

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

export async function parseProposalCsv(file: File): Promise<Proposal[]> {
  let csvText: string;

  try {
    csvText = await file.text();
  } catch (error) {
    if (!environment.production) {
      console.error('Error reading CSV file.', error);
    }
    throw new Error('Error reading CSV file.');
  }

  return new Promise((resolve, reject) => {
    Papa.parse<CsvRow>(csvText, {
      header: true,
      skipEmptyLines: true,
      transformHeader: header => header.trim(),

      complete: result => {
        if (result.errors.length > 0) {
          if (!environment.production) {
            console.error('Failed to parse CSV file.', result.errors);
          }

          const error = result.errors[0];

          const record = error.row !== undefined
            ? `Row ${error.row + 1}`
            : 'CSV';

          let column = '';

          if (
            error.index !== undefined &&
            (error.code === 'InvalidQuotes' ||
              error.code === 'MissingQuotes')
          ) {
            // Use the character position to find the affected column.
            const prefix = Papa.parse<string[]>(
              csvText.slice(0, error.index),
              {
                header: false,
                delimiter: result.meta.delimiter,
                newline: result.meta.linebreak as '\r' | '\n' | '\r\n',
                skipEmptyLines: false,
              }
            );

            const lastRow = prefix.data[prefix.data.length - 1];
            const columnIndex = (lastRow?.length ?? 1) - 1;
            const columnName = result.meta.fields?.[columnIndex];

            column = columnName
              ? `, column "${columnName}"`
              : `, column ${columnIndex + 1}`;
          }

          const messages: Record<string, string> = {
            InvalidQuotes:
              'Incorrect quotation marks. Put double quotes around the whole value and ' +
              'replace any quotes inside it with two double quotes ("").',
            MissingQuotes:
              'A quoted field is missing its closing double quote.',
            TooManyFields:
              'More values than column headers. Check for unquoted commas.',
            TooFewFields:
              'Fewer values than column headers. Check for missing fields or delimiters.',
          };

          const message = messages[error.code] ?? error.message;

          reject(new Error(`${record}${column}: ${message}`));
          return;
        }

        const rows = result.data;

        if (!rows.length) {
          reject(new Error('CSV is empty.'));
          return;
        }

        try {
          validateRequiredColumns(rows[0]);
          resolve(convertRowsToProposals(rows));
        } catch (error) {
          reject(
            error instanceof Error
              ? error
              : new Error('Failed to process CSV file.')
          );
        }
      },
    });
  });
}


export function getProposalSchedulability(
  proposal: Proposal | undefined,
  startDate?: string | Date | null,
  endDate?: string | Date | null,
) {
  const reasons: Record<string, string> = {};

  if (!proposal) {
    return { schedulable: true, reasons };
  }

  if (proposal.simulated_duration <= 0) {
    reasons['ZERO_DURATION'] =
      `Simulated duration cannot be zero or negative. Value: ${proposal.simulated_duration}`;
  }

  const starts = proposal.preferred_dates_start_date || [];
  const ends = proposal.preferred_dates_end_date || [];

  if (startDate && endDate && starts.length > 0) {
    const timetableStart = new Date(startDate);
    const timetableEnd = new Date(endDate);
    const timetableStartDate = new Date(timetableStart);
    const timetableEndDate = new Date(timetableEnd);
    const preferredRanges: string[] = [];
    let hasOverlap = false;

    for (let index = 0; index < starts.length; index++) {
      const startValue = starts[index];
      const endValue = ends[index];

      if (startValue == null || endValue == null) continue;

      const start = new Date(startValue);
      const end = new Date(endValue);

      if (
        Number.isNaN(start.getTime()) ||
        Number.isNaN(end.getTime())
      ) continue;

      preferredRanges.push(
        `${start.toISOString().split('T')[0]} - ${
          end.toISOString().split('T')[0]
        }`
      );

      if (start <= timetableEndDate && end >= timetableStartDate) {
        hasOverlap = true;
        break;
      }
    }

    if (!hasOverlap && preferredRanges.length > 0) {
      reasons['PREFERRED_OUTSIDE_RANGE'] =
        `No preferred date range overlaps with timetable range. Timetable: ${timetableStart.toISOString().split('T')[0]} - ${timetableEnd.toISOString().split('T')[0]}. Preferred: ${preferredRanges.join(', ')}`;
    }
  }

  return {
    schedulable: Object.keys(reasons).length === 0,
    reasons,
  };
}

function validateRequiredColumns(header: CsvRow): void {
  const required: string[][] = [
    ['id'],
    ['description'],
    ['proposal_id'],
    ['owner_email'],
    ['instrument_product'],
    ['instrument_integration_time'],
    ['instrument_band'],
    ['instrument_pool_resources'],
    ['lst_start', 'lst_start_time'],
    ['lst_start_end', 'lst_start_end_time'],
    ['simulated_duration'],
    ['night_obs'],
    ['avoid_sunrise_sunset'],
    ['minimum_antennas'],
    ['general_comments'],
    ['preferred_dates_start_date'],
    ['preferred_dates_end_date']
  ];

  const missing = required
    .filter(group => !group.some(key => key in header))
    .map(group => group[0]);

  if (missing.length > 0) {
    throw new Error(
      `Missing required columns: ${missing.join(', ')}`
    );
  }
}

function convertRowsToProposals(rows: CsvRow[]): Proposal[] {
  const columns = Object.keys(rows[0]);

  const preferredStartColumns = columns.filter(column =>
    column.toLowerCase().includes('preferred_dates') &&
    column.endsWith('_start_date')
  );

  const preferredEndColumns = columns.filter(column =>
    column.toLowerCase().includes('preferred_dates') &&
    column.endsWith('_end_date')
  );

  return rows.map(row => {
    const starts = extractDates(row, preferredStartColumns);
    const ends = extractDates(row, preferredEndColumns);

    return {
      id: Number(getValue(row, ['id'])) || 0,
      description: String(getValue(row, ['description']) ?? ''),
      proposal_id: String(getValue(row, ['proposal_id']) ?? ''),
      owner_email: String(getValue(row, ['owner_email']) ?? ''),
      instrument_product: String(
        getValue(row, ['instrument_product']) ?? ''
      ),
      instrument_integration_time:
        Number(getValue(row, ['instrument_integration_time'])) || 0,
      instrument_band: String(
        getValue(row, ['instrument_band']) ?? ''
      ),
      instrument_pool_resources: String(
        getValue(row, ['instrument_pool_resources']) ?? ''
      ),
      instrument_center_freq: String(
        getValue(row, ['instrument_center_freq']) ?? ''
      ),
      lst_start_time: String(
        getValue(row, ['lst_start', 'lst_start_time']) ?? ''
      ),
      lst_start_end_time: String(
        getValue(row, ['lst_start_end', 'lst_start_end_time']) ?? ''
      ),
      simulated_duration:
        Number(getValue(row, ['simulated_duration'])) || 0,

      night_obs: toBoolean(getValue(row, ['night_obs'])),
      avoid_sunrise_sunset: toBoolean(
        getValue(row, ['avoid_sunrise_sunset'])
      ),
      minimum_antennas:
        Number(getValue(row, ['minimum_antennas'])) || 0,
      general_comments: String(
        getValue(row, ['general_comments']) ?? ''
      ),

      preferred_dates_start_date: starts,
      preferred_dates_end_date: ends,
      avoid_dates_start_date: [],
      avoid_dates_end_date: [],
      score: 0,
      scheduled_start_datetime: null,
      build_time: 0
    } as Proposal;
  });
}

export function convertJsonToProposals(data: unknown): Proposal[] {
      if (typeof data === 'string') {
        try {
          data = JSON.parse(data);
        } catch {
          throw new Error('Invalid JSON.');
        }
      }

      if (!Array.isArray(data)) {
        throw new Error('Expected a JSON array of proposals.');
      }

      const toBooleanValue = (value: unknown): boolean =>
        typeof value === 'boolean'
          ? value
          : ['true', '1', 'yes'].includes(
              String(value ?? '').trim().toLowerCase()
            );

      const parseDate = (value: unknown): Date | null => {
        if (value == null || value === '') return null;

        const date =
          value instanceof Date
            ? new Date(value.getTime())
            : typeof value === 'string'
              ? new Date(value)
              : null;

        return date && !Number.isNaN(date.getTime()) ? date : null;
      };

      const parseRanges = (
        startValues: unknown,
        endValues: unknown,
      ): { starts: Date[]; ends: Date[] } => {
        const starts: Date[] = [];
        const ends: Date[] = [];

        const rawStarts = Array.isArray(startValues) ? startValues : [];
        const rawEnds = Array.isArray(endValues) ? endValues : [];

        for (let index = 0; index < rawStarts.length; index++) {
          const start = parseDate(rawStarts[index]);
          const end = parseDate(rawEnds[index]);

          // Skip incomplete or invalid pairs together.
          if (!start || !end || end < start) continue;

          starts.push(start);
          ends.push(end);
        }

        return { starts, ends };
      };

      return data.map((item, index) => {
        if (
          item === null ||
          typeof item !== 'object' ||
          Array.isArray(item)
        ) {
          throw new Error(`Proposal ${index + 1}: Expected an object.`);
        }

        const row = item as Record<string, unknown>;

        validateRequiredColumns(row);

        const preferred = parseRanges(
          row['preferred_dates_start_date'],
          row['preferred_dates_end_date'],
        );

        const avoided = parseRanges(
          row['avoid_dates_start_date'],
          row['avoid_dates_end_date'],
        );

        return {
          id: Number(row['id']) || 0,
          description: String(row['description'] ?? ''),
          proposal_id: String(row['proposal_id'] ?? ''),
          owner_email: String(row['owner_email'] ?? ''),

          instrument_product: String(row['instrument_product'] ?? ''),
          instrument_integration_time:
            Number(row['instrument_integration_time']) || 0,
          instrument_band: String(row['instrument_band'] ?? ''),
          instrument_pool_resources: String(
            row['instrument_pool_resources'] ?? ''
          ),
          instrument_center_freq: String(
            row['instrument_center_freq'] ?? ''
          ),

          lst_start_time: String(
            row['lst_start'] ?? row['lst_start_time'] ?? ''
          ),
          lst_start_end_time: String(
            row['lst_start_end'] ?? row['lst_start_end_time'] ?? ''
          ),
          simulated_duration: Number(row['simulated_duration']) || 0,

          night_obs: toBooleanValue(row['night_obs']),
          avoid_sunrise_sunset: toBooleanValue(row['avoid_sunrise_sunset']),
          minimum_antennas: Number(row['minimum_antennas']) || 0,
          general_comments: String(row['general_comments'] ?? ''),

          preferred_dates_start_date: preferred.starts,
          preferred_dates_end_date: preferred.ends,
          avoid_dates_start_date: avoided.starts,
          avoid_dates_end_date: avoided.ends,

          // Same scheduling defaults as your CSV converter.
          score: 0,
          scheduled_start_datetime: null,
          build_time: 0,
        } as Proposal;
      });
}

function getValue(row: CsvRow, keys: string[]): unknown {
  for (const key of keys) {
    if (key in row) {
      return row[key];
    }
  }

  return undefined;
}

function extractDates(row: CsvRow, columns: string[]): Date[] {
  return columns
    .map(column => row[column])
    .filter(value => value && String(value).trim() !== '')
    .map(value => new Date(String(value)));
}

function toBoolean(value: unknown): boolean {
  return ['1', 'yes', 'true'].includes(
    String(value).trim().toLowerCase()
  );
}
