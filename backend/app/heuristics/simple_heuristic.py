import datetime
import time
import math
import logging
import argparse  # Import argparse for command-line arguments
from .environment import AutoSchedulerEnv
from .data_loaders import from_csv, from_json
from .data_models import ObservationBlock, order_by

logger = logging.getLogger(__name__)

URGENT_WITHIN_MINUTES = 24 * 60 # prioritize upcoming high-priority observations coming up in the next 24 hours


def is_held_back(duration_in_slots: int, duration_limit: int | None) -> bool:
    """Check whether a block is too long to start now without a more urgent block missing its start window.

    Args:
        duration_in_slots (int): The block's duration in timeslots.
        duration_limit (int | None): The duration limit from update_duration_limit, or None if there isn't one.

    Returns:
        bool: True if the block is held back.
    """
    return duration_limit is not None and duration_in_slots >= duration_limit


def update_duration_limit(duration_limit: int | None, must_schedule_before: int, minutes_per_slot: int) -> int | None:
    """Limit how long a chosen block can be, if an unscheduled block ranked above it must be chosen soon.

    Args:
        duration_limit (int | None): The current duration limit, or None if there isn't one.
        must_schedule_before (int): Timesteps until the higher-ranked block must be chosen (AutoSchedulerEnv.must_schedule_before).
        minutes_per_slot (int): Minutes per timeslot.

    Returns:
        int | None: The new duration limit.
    """
    # check p1.latest_start - now > p2.duration ( - 1?)
    if not -1 < must_schedule_before <= URGENT_WITHIN_MINUTES / minutes_per_slot:
        return duration_limit
    # A limit of 0 is falsy, so it's replaced rather than kept
    return min(duration_limit, must_schedule_before) if duration_limit else must_schedule_before


class HeuristicAgent:
    """A simple agent that uses a predefined heuristic to select actions."""
    def __init__(self, num_blocks):
        self.num_blocks = num_blocks

    def select_action(self, obs, env: AutoSchedulerEnv):
        """
        Selects the first valid, unscheduled block it finds.
        If no block can be scheduled, it chooses the 'do nothing' action.
        """
        current_timestep = obs['current_timestep']
        
        # If we are past the last time slot, we can't do anything
        if current_timestep >= len(obs['block_valid_start_times'][0]):
            return self.num_blocks # Do nothing

        # Loop through all blocks to find one to schedule
        duration_limit = None
        for block_id in range(self.num_blocks):
            is_unscheduled = obs['block_schedule_statuses'][block_id] == 0
            is_valid_start = obs['block_valid_start_times'][block_id, current_timestep] == 1
            is_enough_build_time = env._enough_time_for_building_subarray(block_id)

            duration_in_slots = math.ceil(env.block_durations[block_id] / env.minutes_per_slot)
            is_enough_time = (env.current_timestep + duration_in_slots) <= env.num_slots and not is_held_back(duration_in_slots, duration_limit)

            if is_unscheduled and is_valid_start and is_enough_build_time and is_enough_time:
                # Found a valid block to schedule, return its ID as the action
                logger.debug(f"Scheduling {block_id}")
                return block_id
            elif is_unscheduled and is_enough_time:
                # check if the highest priority observation can be scheduled within some number of blocks (i.e. it's coming up soon)
                # then keep looping through and schedule the first observation block that is shorter than that (i.e. would still allow the higher priority observation to be scheduled later)
                must_schedule_before = env.must_schedule_before(block_id, env.current_timestep)
                duration_limit = update_duration_limit(duration_limit, must_schedule_before, env.minutes_per_slot)
        
        # If the loop completes, no block could be scheduled at this time.
        # Return the 'do nothing' action.
        return self.num_blocks

def run_heuristic_from_dict(blocks_data):
    """
    Runs the heuristic agent simulation using a list of dictionaries for observation blocks.
    """
    logger.info("--- Running Heuristic Agent from Dictionary Data ---")
    observation_blocks = [
        ObservationBlock(
            window_start_time=data['preferred_start_time'],
            window_end_time=data['preferred_end_time'],
            duration=data['duration'],
            night_observation=False,         # Assumed value
            avoid_sunrise_sunset=False       # Assumed value
        )
        for data in blocks_data
    ]

    env = AutoSchedulerEnv(
        blocks=observation_blocks,
        minutes_per_slot=60, # 1-hour slots
        num_days=1 # 1 day = 24 slots
    )

    agent = HeuristicAgent(num_blocks=env.num_blocks)
    
    run_simulation(env, agent)


def run_heuristic_from_csv(filename: str, unavailable_resources: list, available_antennas: dict):
    """
    Runs the heuristic agent simulation using observation blocks loaded from a CSV file.
    """
    logger.info(f"--- Running Heuristic Agent from CSV File: {filename} ---")
    observation_blocks = from_csv(filename, unavailable_resources, available_antennas)

    if not observation_blocks:
        logger.warning("No valid observation blocks loaded from the CSV. Exiting.")
        return

    env = AutoSchedulerEnv(
        blocks=observation_blocks,
        minutes_per_slot=60, # 1-hour slots
        num_days=1 # Using 1 day for this example
    )

    agent = HeuristicAgent(num_blocks=env.num_blocks)
    
    run_simulation(env, agent)


def run_heuristic_from_json(filename: str, unavailable_resources: list, available_antennas: dict):
    """
    Runs the heuristic agent simulation using observation blocks loaded from a JSON file.
    """
    # Corrected logger statement
    logger.info(f"--- Running Heuristic Agent from JSON File: {filename} ---")
    observation_blocks = from_json(filename, unavailable_resources, available_antennas)

    if not observation_blocks:
        # Corrected logger statement
        logger.warning("No valid observation blocks loaded from the JSON. Exiting.")
        return

    env = AutoSchedulerEnv(
        blocks=observation_blocks,
        minutes_per_slot=60, # 1-hour slots
        start_date=datetime.datetime(2026, 1, 5),
        num_days=1 # Using 1 day for this example
    )

    agent = HeuristicAgent(num_blocks=env.num_blocks)
    
    run_simulation(env, agent)


def run_simulation(env: AutoSchedulerEnv, agent: HeuristicAgent):
    """
    Generic function to run the simulation loop for a given environment and agent.
    """
    obs, info = env.reset()
    done = False
    total_reward = 0

    env.render()

    while not done:
        # Agent selects an action based on the current observation
        action = agent.select_action(obs, env)
        
        action_desc = f"Schedule Block {action}" if action < env.num_blocks else "Do Nothing"
        logger.debug(f"Agent chose action: {action} ({action_desc})")

        # Environment steps forward
        obs, reward, terminated, truncated, info = env.step(action)
        done = terminated or truncated
        total_reward += reward

        # Render the new state
        env.render()
        logger.debug(f"Reward received: {reward:.1f} | Total Reward: {total_reward:.1f}")
        logger.debug(f"Info: {info}")
        
        # Optional delay to make it easier to follow
        time.sleep(1)

    logger.info("--- Episode Finished ---")
    logger.info(f"Final Schedule Status: {obs['block_schedule_statuses']}")
    logger.info(f"Total Reward: {total_reward:.1f}")
    env.close()


def run_heuristic_with_sorting(blocks: list[ObservationBlock], sort_fields: list[str]):
    """
    Runs the heuristic agent simulation with sorted observation blocks.
    
    Args:
        blocks (list[ObservationBlock]): List of observation blocks to sort and schedule.
        sort_fields (list[str]): List of field names to sort by, with optional '-' prefix for descending.
    """
    print(f"--- Running Heuristic Agent with Sorting: {sort_fields} ---")
    
    # Sort the blocks using the order_by function
    sorted_blocks = order_by(blocks, sort_fields)
    
    print(f"Sorted blocks by {sort_fields}:")
    for i, block in enumerate(sorted_blocks):
        print(f"  Block {i}: priority={block.priority}, duration={block.duration}, "
              f"window={block.window_start_time}-{block.window_end_time}")
    
    env = AutoSchedulerEnv(
        blocks=sorted_blocks,
        minutes_per_slot=5,  # 5-minute slots
        start_date=datetime.datetime(2026, 11, 25),
        num_days=69,  # Using 1 day for this example
        render_mode='not_human',
        skip_impossible_times=True,
    )

    agent = HeuristicAgent(num_blocks=env.num_blocks)
    
    run_simulation(env, agent)



if __name__ == '__main__':
    # --- Argument Parsing ---
    parser = argparse.ArgumentParser(description="Run Heuristic Scheduler Agent.")
    parser.add_argument(
        '--file', 
        type=str, 
        help='Optional path to a JSON or CSV file for observation blocks.'
    )
    parser.add_argument(
        '--sort',
        type=str,
        nargs='+',
        default=['-priority', 'duration'],
        help='Fields to sort by (prefix with - for descending). Default: ["-priority", "duration"]'
    )
    args = parser.parse_args()

    # --- Agent Execution Loop ---
    
    if args.file:
        # A file was provided.
        filename = args.file
        
        # These are example values required by the from_csv/from_json functions.
        unavailable_resources = [] 
        # TODO remove m band
        available_antennas = {"l": 150, "u": 150, "s": 150, "m": 150} # Assuming all antennas are available
        
        try:
            if filename.lower().endswith('.json'):
                blocks = from_json(
                    filename=filename,
                    unavailable_resources=unavailable_resources,
                    available_antennas=available_antennas
                )
            elif filename.lower().endswith('.csv'):
                blocks = from_csv(
                    filename=filename,
                    unavailable_resources=unavailable_resources,
                    available_antennas=available_antennas
                )
            else:
                print(f"Error: Unknown file type for '{filename}'. Please provide a .json or .csv file.")
                exit(1)
            
            # Run with sorting
            run_heuristic_with_sorting(blocks, args.sort)
        
        except FileNotFoundError:
            print(f"Error: File not found at '{filename}'.")

    else:
        # No file provided. Run the default dictionary example with sorting.
        print("No --file argument provided. Running default dictionary-based example with sorting.")
        
        # 1. Example using hardcoded dictionary data
        blocks_data_dict = [
            # --- Morning Blocks ---
            {'preferred_start_time': datetime.time(8, 0), 'preferred_end_time': datetime.time(11, 0), 'duration': 90},   # Block 0: 1.5h, early morning
            {'preferred_start_time': datetime.time(9, 0), 'preferred_end_time': datetime.time(12, 0), 'duration': 60},   # Block 1: 1h, mid-morning
            
            # --- All Day / Flexible Blocks ---
            {'preferred_start_time': datetime.time(0, 0), 'preferred_end_time': datetime.time(23, 59), 'duration': 240}, # Block 2: 4h, anytime
            {'preferred_start_time': datetime.time(10, 0), 'preferred_end_time': datetime.time(18, 0), 'duration': 180}, # Block 3: 3h, standard business hours

            # --- Afternoon & Evening Blocks ---
            {'preferred_start_time': datetime.time(13, 0), 'preferred_end_time': datetime.time(16, 0), 'duration': 120}, # Block 4: 2h, early afternoon
            {'preferred_start_time': datetime.time(15, 0), 'preferred_end_time': datetime.time(19, 0), 'duration': 90},  # Block 5: 1.5h, late afternoon/evening
            {'preferred_start_time': datetime.time(18, 0), 'preferred_end_time': datetime.time(22, 0), 'duration': 180}, # Block 6: 3h, evening
            
            # --- Tightly Constrained Block ---
            {'preferred_start_time': datetime.time(14, 0), 'preferred_end_time': datetime.time(15, 30), 'duration': 90}, # Block 7: 1.5h, very tight window
            
            # --- Short, flexible block ---
            {'preferred_start_time': datetime.time(8, 0), 'preferred_end_time': datetime.time(18, 0), 'duration': 30},   # Block 8: 0.5h, during the day
        ]
        
        # Create ObservationBlock objects from dictionary data
        observation_blocks = [
            ObservationBlock(
                window_start_time=data['preferred_start_time'],
                window_end_time=data['preferred_end_time'],
                duration=data['duration'],
                night_observation=False,         # Assumed value
                avoid_sunrise_sunset=False       # Assumed value
            )
            for data in blocks_data_dict
        ]
        
        # Run with sorting
        run_heuristic_with_sorting(observation_blocks, args.sort)

"""
# Run with default sorting (by -priority, then duration)
python simple_heuristic.py

# Run with custom sorting from a JSON file
python simple_heuristic.py --file data/obs_data.json --sort -duration priority

# Run with descending duration and ascending priority
python simple_heuristic.py --sort -duration -priority
"""
