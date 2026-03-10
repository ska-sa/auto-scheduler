import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import random
import uvicorn
from datetime import date
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.model import CreateTimetableModel, TimetableModel, RenameTimetableRequest, LSTWindowUtilization
from backend.shared.timetable_generator import generate_timetable, regenerate_timetable
from backend.shared.utilization_calculator import calculate_lst_windows_utilization
from backend.rl.service import call_rl_backend, ScheduleRequest


app = FastAPI()
router_url_prefix = "/api/v1/timetables/"
origins = [
    "http://localhost:4200",  # Angular app
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,  # Allows specific origins
    allow_credentials=True,
    allow_methods=["*"],  # Allows all HTTP methods
    allow_headers=["*"],  # Allows all headers
)

timetables: dict[int, list[TimetableModel]] = {}
scheduling_methods = {}
last_generated_id = 0

# Timetable names to choose from
names: list[str] = [
    "Alpha", "Bravo", "Charlie", "Delta", "Echo", 
    "Foxtrot", "Golf", "Hotel", "India", "Juliett",
    "Kilo", "Lima", "Mike", "Hopewell", "Oscar",
    "Papa", "Quebec", "Romeo", "Sierra", "Tango",
    "Ester", "Quad", "Jovian", "Lilly", "Agile"
]

@app.get("/")
def read_root():
    """
    Root endpoint to check if the API is running.

    Returns:
        JSON message indicating the API is running.
    """
    return {"message": "Welcome to the Genetic Algorithim based Auto Scheduler API"}

@app.get(router_url_prefix, response_model=list[TimetableModel])
def get_timetables():
    """
    Gets a list of all timetables.

    Args:
        None
    
    Returns:
        JSON list of all timetables.
        If no timetables exist, returns an empty list.
    """
    global timetables
    return list(timetables.values())

@app.get(router_url_prefix+"{timetable_id}", response_model=TimetableModel | None)
def get_timetable(timetable_id: int):
    """
    Gets a timetable of a specific id.

    Args:
        proposal_id (int): ID of the timetable to be retrieved.

    Returns:
        JSON object of the timetable with the specified ID.
        If not found, returns None.
    """
    global timetables
    return timetables.get(timetable_id)

@app.post(router_url_prefix, response_model=TimetableModel)
async def create_timetable(create_timetable: CreateTimetableModel):
    """
    Generates a new timetable based on the provided proposals using either Genetic Algorithm or Reinforcement Learning.

    Args:
        create_timetable (CreateTimetableModel): Input for creating a timetable that contains start date, end date, proposals, and scheduling method.

    Returns:
        JSON object of the newly generated timetable.
    """
    global last_generated_id
    last_generated_id += 1
    timetable_id: int = last_generated_id
    timetable_name: str = random.choice(names)
    start_date = date.fromisoformat(create_timetable.start_date)
    end_date = date.fromisoformat(create_timetable.end_date)

    scheduling_methods[timetable_id] = create_timetable.scheduling_method
    maintenance_on: bool = create_timetable.maintenance_on

    if create_timetable.scheduling_method == "reinforcement_learning":
        # Create a temporary timetable for the RL request
        temp_timetable = TimetableModel(
            id=timetable_id,
            name=timetable_name,
            start_date=create_timetable.start_date,
            end_date=create_timetable.end_date,
            proposals=create_timetable.proposals,
            maintenance_on=create_timetable.maintenance_on,
        )
        num_days = (end_date - start_date).days
        schedule_request = ScheduleRequest(
            timetable=temp_timetable, 
            num_days=num_days,
            sort_fields=['-cadence', 'priority', '-night_observation', '-avoid_sunrise_sunset', '-has_preferred_dates', '-duration'],
        )
        generated_timetable = await call_rl_backend(schedule_request)
        generated_timetable.scheduling_method = "reinforcement_learning"
    else:  # Default to genetic_algorithm
        generated_timetable = generate_timetable(timetable_id, timetable_name, start_date, end_date, create_timetable.proposals, maintenance_on)
        generated_timetable.scheduling_method = "genetic_algorithm"

    timetables[last_generated_id] = generated_timetable
    return generated_timetable

@app.patch(router_url_prefix+"rename/{timetable_id}", response_model=TimetableModel | None)
def rename_timetable(timetable_id: int, request: RenameTimetableRequest):
    """
    Rename an existing timetable.

    Args:
        timetable_id (int): ID of the timetable to be renamed.

    Returns:
        JSON object of the updated timetable.
        If not found, None.
    """

    # Check if timetable_id is within the valid range
    if timetable_id in timetables.keys():

        timetable = timetables[timetable_id]
        timetable.name = request.timetable_name
        return timetable
    else:
        return None

@app.patch(router_url_prefix+"rerun/{timetable_id}", response_model=TimetableModel | None)
async def rerun_timetable(timetable_id: int, timetable: TimetableModel):
    """
    Regenerates an existing timetable by passing it back to the genetic algorithm.

    Args:
        timetable_id (int): ID of the timetable to be updated.
        timetable (TimetableModel): Updated timetable data.

    Returns:
        JSON object of the updated timetable.
        If not found, None.
    """

    if timetable.id != timetable_id:
        return None  # or 400 later

    # Check if timetable_id is within the valid range
    if timetable_id in timetables.keys():
        updated_timetable: TimetableModel = regenerate_timetable(timetable)
        timetables[timetable_id] = updated_timetable  # Update the timetable in the list
        return updated_timetable



@app.patch(router_url_prefix+"{timetable_id}", response_model=TimetableModel | None)
async def add_observations_to_timetable(timetable_id: int, timetable: TimetableModel, new_create_timetable: CreateTimetableModel = None):
    """
    Add more observations to an existing timetable.

    Args:
        timetable_id (int): ID of the timetable to be updated.
        timetable (TimetableModel): Updated timetable data.

    Returns:
        JSON object of the updated timetable.
        If not found, None.
    """
    global timetables

    scheduling_method = scheduling_methods[timetable_id]

    if scheduling_method == "genetic_algorithm":
        return timetable
    elif scheduling_method == "reinforcement_learning":
        return timetable

    return None

@app.delete(router_url_prefix+"{timetable_id}", response_model=TimetableModel | None)
def delete_timetable(timetable_id: int):
    """
    Deletes a timetable by its ID.

    Args:
        timetable_id (int): ID of the timetable to be deleted.

    Returns:
        JSON object of deleted timetable.
        If not found, returns None.
    """
    global timetables

    # Check if timetable_id is within the valid range
    if timetable_id in timetables.keys():
        # Find the timetable to delete
        timetable_to_delete: TimetableModel = timetables[timetable_id]
        if timetable_to_delete.id == timetable_id:
            timetables.pop(timetable_id)
            return timetable_to_delete

    return None

@app.get(router_url_prefix + "{timetable_id}/lst_windows_utilization", response_model=list[LSTWindowUtilization] | None)
def get_lst_windows_utilization(timetable_id: int, lst_window_duration: int = 3600):
    """
    Gets a timetable's LST windows utilization for a given window size.

    Args:
        timetable_id (int): ID of the timetable whose LST utilization is to be calculated.
        lst_window_duration (int): Duration of each LST window in seconds. Defaults to 3600 (1 hour).

    Returns:
        List of LSTWindowUtilization objects, one per LST window, with scheduled and total duration. If timetable not found, returns None.
    """
    global timetables
    timetable = timetables.get(timetable_id)
    if timetable is None:
        return None
    return calculate_lst_windows_utilization(timetable_model=timetable, lst_window_duration=lst_window_duration)

def main():
    uvicorn.run("backend.main:app", host='0.0.0.0', port=8000, reload=True)

if __name__ == "__main__":
    main()
