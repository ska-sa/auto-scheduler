import os
import logging
import argparse
from typing import List, Dict, Any
import datetime

import pandas as pd
from ..utils.astronomy import parse_time

from .data_models import ObservationBlock, ProposalModel

logger = logging.getLogger(__name__)


PRIORITY_MAP = {
    'A': 0,
    'B1': 1,
    'B2': 2,
}


def _process_observation_data(
    observation_data: List[Dict[str, Any]],
    unavailable_resources: list,
    available_antennas: dict,
) -> list[ObservationBlock]:
    """
    Processes a list of observation data dictionaries into ObservationBlock objects,
    applying filtering and validation logic.

    Args:
        observation_data (List[Dict[str, Any]]): A list of dictionaries, each
            representing a potential observation. Each dict is expected
            to have a standardized set of keys.
        unavailable_resources (list): The list of resources that are not available.
        available_antennas (dict): A dictionary mapping bands to the number
            of available antennas.

    Returns:
        list[ObservationBlock]: A filtered and validated list of observation blocks.
    """
    blocks = []
    for obs in observation_data:
        lst_start = parse_time(obs.get("lst_start"))
        lst_end = parse_time(obs.get("lst_start_end"))

        # Handle missing, empty, or NaN minimum_antennas field, defaulting to 58
        min_antennas_val = obs.get("minimum_antennas")
        if (
            min_antennas_val is None
            or (isinstance(min_antennas_val, str) and min_antennas_val.strip() == "")
            or pd.isna(min_antennas_val)
        ):
            min_antennas = 58.0
        elif min_antennas_val == "No":
            # if no minimum antennas specified, set to low value (ie 10)
            min_antennas = 58.0
        else:
            min_antennas = float(min_antennas_val)

        # Get duration and convert from string/number to float
        # Try simulated_duration first, then fall back to expected_duration_seconds or duration
        simulated_duration = obs.get("simulated_duration", 0)
        
        if simulated_duration and simulated_duration != 0 and simulated_duration != '':
            duration_sec = float(simulated_duration)
        else:
            # Fall back to expected_duration_seconds if available
            expected_duration = obs.get("expected_duration_seconds", 0)
            if expected_duration and expected_duration != 0 and expected_duration != '':
                duration_sec = float(expected_duration)
            else:
                # Fall back to duration if available
                duration = obs.get("duration", 0)
                if duration and duration != 0 and duration != '':
                    duration_sec = float(duration) * 60  # Convert minutes to seconds
                else:
                    # No valid duration found, skip this observation
                    continue

        # Get pool resources, split by comma, and create a set
        pool_resources_str = obs.get("instrument_pool_resources", "")
        # filter(None, ...) handles empty strings that can result from splitting ""
        pool_resources_set = set(filter(None, pool_resources_str.split(",")))

        # Checking if the observation needs any of the resources that are unavailable.
        # (This is more robust than the original substring check)
        if any(item in pool_resources_set for item in unavailable_resources):
            continue
        

        priority = int(obs.get("proposal_id", "SCI-20251103")[10:12])
        if priority == 7:
            priority = 1

        # print(obs.get()priority)
        
        band = obs.get("instrument_band")

        # Process preferred dates if they exist
        preferred_dates_start_date = []
        preferred_dates_end_date = []
        preferred_dates = []
        for preferred_date in [""] + [str(i) for i in range(1, 9)]:
            if preferred_date:
                preferred_date += "_"
            start = obs.get(f"preferred_dates_{preferred_date}start_date")
            end = obs.get(f"preferred_dates_{preferred_date}end_date")
            if start and str(start) != "nan" and end and str(end) != "nan":

                preferred_dates.append(
                    (
                        datetime.datetime.fromisoformat(start),
                        datetime.datetime.fromisoformat(end),
                    )
                )

                preferred_dates_start_date.append(start)
                preferred_dates_end_date.append(end)

        obs["preferred_dates_start_date"] = preferred_dates_start_date
        obs["preferred_dates_end_date"] = preferred_dates_end_date

        # Checking if there is enough antennas to observe in the given band.
        # Also handles cases where band is missing or not in available_antennas.
        if not band or available_antennas.get(band, 0) < min_antennas:
            continue

        else:
            # Build config dict, safely handling optional keys
            config = {
                "product": obs.get("product"),  # Standardized key
                "instrument_band": band,
                "instrument_pool_resources": pool_resources_set,
            }
            center_freq = obs.get("instrument_center_freq")
            if center_freq is not None and not pd.isna(center_freq):
                config["instrument_center_freq"] = center_freq

            if "scheduled_start_time" not in obs:
                obs["scheduled_start_datetime"] = None # placeholder

            # don't convert these params to strings:
            lists = ["preferred_dates_start_date", "preferred_dates_end_date"]
            proposal_model = ProposalModel(**{k: v if k in lists else str(v) for k,v in obs.items()})

            blocks.append(
                ObservationBlock(
                    window_start_time=lst_start,
                    window_end_time=lst_end,
                    duration=duration_sec / 60,  # Convert duration from seconds to minutes
                    priority=priority,
                    night_observation=str(obs.get("night_obs", "")).strip() == "Yes",
                    avoid_sunrise_sunset=str(obs.get("avoid_sunrise_sunset", "")).strip()
                    == "Yes",
                    config=config,
                    proposal_model=proposal_model,
                    preferred_dates=preferred_dates,
                )
            )
    return blocks


def from_csv(
    filename: str, unavailable_resources: list, available_antennas: dict
) -> list[ObservationBlock]:
    """Load a list of observation blocks from the given csv file.

    Args:
        filename (str): The name of the csv file.
        unavailable_resources (list): The list of resources that are not available at the time of scheduling.
        available_antennas (dict): The list of availbale antennas from each of the three bands in the order "l","u","s".

    Returns:
        list[ObservationBlock]: A list of observation blocks.
    """
    df = pd.read_csv(filename)
    # Convert DataFrame to a list of dictionaries.
    # The keys in the CSV already match the standardized keys used by
    # _process_observation_data (e.g., "product").
    observation_data = df.to_dict("records")

    return _process_observation_data(
        observation_data, unavailable_resources, available_antennas
    )


def from_json(
    filename: str, unavailable_resources: list, available_antennas: dict
) -> list[ObservationBlock]:
    """Load a list of observation blocks from the given json file.

    Args:
        filename (str): The name of the json file.
        unavailable_resources (list): The list of resources that are not available at the time of scheduling.
        available_antennas (dict): A dictionary mapping bands (e.g., "l", "u", "s", "m")
                                  to the number of available antennas.

    Returns:
        list[ObservationBlock]: A list of observation blocks.
    """
    # Read the JSON file. This assumes the file has a top-level key
    # (e.g., "proposals") which contains the list of observations.
    # This will create a DataFrame with a 'proposals' column,
    # where each cell is an observation dictionary.
    data_df = pd.read_json(filename)

    # Extract the list of observation dictionaries from the 'proposals' column.
    # This is equivalent to data['proposals'] from the original json.load(f)
    observation_list = data_df["proposals"].to_list()

    # Standardize the data from the JSON structure to match what
    # _process_observation_data expects.
    observation_data = []
    for obs in observation_list:
        # We can just pass the 'obs' dict directly, but we must
        # rename "instrument_product" to "product".
        obs["product"] = obs.get("instrument_product")
        # "instrument_center_freq" is missing in the JSON, but
        # _process_observation_data will handle its absence safely.
        observation_data.append(obs)

    return _process_observation_data(
        observation_data, unavailable_resources, available_antennas
    )

if __name__ == "__main__":

    parser = argparse.ArgumentParser(description='Process observation data from JSON or CSV files.')
    parser.add_argument('file_path', help='Path to the input file (JSON or CSV)')
    args = parser.parse_args()

    # Example configuration - modify as needed
    unavailable_resources = []
    available_antennas = {"l": 58, "u": 58, "s": 58, "m": 58}

    # Determine file type from extension
    _, ext = os.path.splitext(args.file_path)
    
    if ext.lower() == '.json':
        blocks = from_json(args.file_path, unavailable_resources, available_antennas)
    elif ext.lower() == '.csv':
        blocks = from_csv(args.file_path, unavailable_resources, available_antennas)
    else:
        raise ValueError(f"Unsupported file type: {ext}. Please use .json or .csv files.")

    # Print basic info about loaded blocks
    logger.info(f"Loaded {len(blocks)} observation blocks")
