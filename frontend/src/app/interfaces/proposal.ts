
export interface Proposal {
    id: number;
    description: string;
    proposal_id: string;
    owner_email: string;
    instrument_product: string;
    instrument_integration_time: number;
    instrument_band: string;
    instrument_pool_resources: string;
    instrument_center_freq: string;
    lst_start_time: string;
    lst_start_end_time: string;
    simulated_duration: number;
    night_obs: boolean;
    avoid_sunrise_sunset: boolean;
    minimum_antennas: number;
    general_comments: string;
    preferred_dates_start_date: Date[];
    preferred_dates_end_date: Date[];
    avoid_dates_start_date: Date[];
    avoid_dates_end_date: Date[];
    score: number;
    scheduled_start_datetime: Date | null;
    build_time: number | 0;
}

export function proposalsToCSV(observations: Proposal[]): string {

    var csvObservations: any[] = []

    var max_preferred_dates = 0;
    var max_avoid_dates = 0;

    for (let obs of observations) {
        let csvObs: any = {
            "id": obs.id.toString(),
            "description": '"' + obs.description + '"',
            "proposal_id": obs.proposal_id.toString(),
            "owner_email": obs.owner_email,
            "instrument_product": obs.instrument_product,
            "instrument_integration_time": obs.build_time.toString(),
            "instrument_band": obs.instrument_band,
            "instrument_center_freq": obs.instrument_center_freq,
            "instrument_pool_resources": '"' + (obs.instrument_pool_resources as string).slice(1, -1).replaceAll("'", '').replaceAll(', ', ',') + '"',
            "lst_start": obs.lst_start_time,
            "lst_start_end": obs.lst_start_end_time,
            "duration": "",
            "simulated_duration": obs.simulated_duration.toString(),
            "night_obs": obs.night_obs ? "Yes" : "No",
            "avoid_sunrise_sunset": obs.avoid_sunrise_sunset ? "Yes" : "No",
            "minimum_antennas": obs.minimum_antennas.toString(),
            "general_comments": obs.general_comments ? '"' + obs.general_comments + '"' : "None",
            "preferred_dates_end_date": obs.preferred_dates_end_date.length > 0 ? obs.preferred_dates_end_date[0] : "",
            "preferred_dates_start_date": obs.preferred_dates_start_date.length > 0 ? obs.preferred_dates_start_date[0] : "",
            "avoid_dates_end_date": obs.avoid_dates_end_date.length > 0 ? obs.avoid_dates_end_date[0] : "",
            "avoid_dates_start_date": obs.avoid_dates_start_date.length > 0 ? obs.avoid_dates_start_date[0] : "",
        }

        max_preferred_dates = Math.max(max_preferred_dates, obs.preferred_dates_start_date.length);
        if (obs.preferred_dates_start_date.length == 25)
            console.log(obs)
        max_avoid_dates = Math.max(max_avoid_dates, obs.avoid_dates_start_date.length);

        for (let i = 1; i < obs.preferred_dates_start_date.length; ++i) {
            csvObs[`preferred_dates_${i}_end_date`] = obs.preferred_dates_end_date[i];
            csvObs[`preferred_dates_${i}_start_date`] = obs.preferred_dates_start_date[i];
        }
        
        for (let i = 1; i < obs.avoid_dates_start_date.length; ++i) {
            csvObs[`avoid_dates_${i}_end_date`] = obs.avoid_dates_end_date[i];
            csvObs[`avoid_dates_${i}_start_date`] = obs.avoid_dates_start_date[i];
        }

        csvObservations.push(csvObs);
    }

    let fieldNames = [
        "id",
        "description",
        "proposal_id",
        "owner_email",
        "instrument_product",
        "instrument_integration_time",
        "instrument_band",
        "instrument_center_freq",
        "instrument_pool_resources",
        "lst_start",
        "lst_start_end",
        "duration",
        "simulated_duration",
        "night_obs",
        "avoid_sunrise_sunset",
        "minimum_antennas",
        "general_comments",
        "preferred_dates_end_date",
        "preferred_dates_start_date",
        "avoid_dates_end_date",
        "avoid_dates_start_date",
    ]

    for (let i = 1; i < max_preferred_dates; ++i) {
        fieldNames.push(`preferred_dates_${i}_end_date`)
        fieldNames.push(`preferred_dates_${i}_start_date`)
    }

    for (let i = 1; i < max_avoid_dates; ++i) {
        fieldNames.push(`avoid_dates_${i}_end_date`)
        fieldNames.push(`avoid_dates_${i}_start_date`)
    }


    var csvString = fieldNames.join(",") + "\n";

    for (const csvObs of csvObservations) {
        csvString += fieldNames.map(field => csvObs[field] ?? "").join(",") + "\n";
    }

    console.log(csvObservations)
    console.log(max_preferred_dates);
    console.log(max_avoid_dates)

    

    return csvString;
}
