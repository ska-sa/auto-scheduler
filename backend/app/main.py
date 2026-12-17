import os
import time
import random
import httpx
import uvicorn
import logging
from dotenv import load_dotenv
from datetime import date
from fastapi import Depends, FastAPI, BackgroundTasks, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from typing import Annotated, Callable, Awaitable
from fastapi import Request, Response
import httpx
from typing import Literal, Any
from datetime import datetime
import calendar
from starlette.middleware.sessions import SessionMiddleware

from .models.proposal import Proposal
from .models.unscheduled_reason import UnscheduledReasons
from .auth import router as auth_router
from .dependencies import RequireRole, get_current_user

from app import db
from app.helpers import run_timetable_generation
from .models.timetable_model import (
    CreateTimetableModel,
    TimetableModel,
    RenameTimetableRequest,
    TimetableStatus,
    UpdateTimetableVisibilityRequest,
)
from .utils.timetable_generator import (
    generate_timetable,
    regenerate_timetable,
)
from .utils.utilization_calculator import calculate_lst_windows_utilization
from .heuristics.main import get_unscheduled_observation_reasons, schedule_observations
from .observation_api import get_observations


logging.basicConfig(level=logging.INFO, format="%(asctime) | %(name) | %(message)")
logger = logging.getLogger(__name__)

logger = logging.getLogger("uvicorn.error")
load_dotenv()

app = FastAPI()

FRONTEND_URL = os.getenv("FRONTEND_URL").rstrip("/")

app.add_middleware(
    SessionMiddleware,
    secret_key=os.getenv("SESSION_SECRET"),
    session_cookie="scheduler_session",
    same_site="lax",
    https_only=FRONTEND_URL.startswith("https://"),
)

app.include_router(auth_router)

router_url_prefix = "/api/v1/timetables/"

OPT_API_URL = os.getenv("OPT_API_URL")

TIMETABLE_READ = "timetable-read"
TIMETABLE_CREATE = "timetable-create"
TIMETABLE_UPDATE = "timetable-update"
TIMETABLE_DELETE = "timetable-delete"
OBSERVATION_EXPORT = "observation-export"


def get_user_display_name(user: dict) -> str:
    """Return the same user name stored as the timetable creator."""
    full_name = " ".join(
        part for part in [user.get("first_name"), user.get("last_name")] if part
    )
    display_name = (
        user.get("name") or full_name or user.get("username") or user.get("email")
    )

    if not display_name:
        raise HTTPException(status_code=401, detail="User name not found")

    return display_name


def normalize_name(name: str) -> str:
    return "".join(name.split())


# Timetable names to choose from
names: list[str] = [
    "Alpha", "Bravo", "Charlie", "Delta", "Echo", 
    "Foxtrot", "Golf", "Hotel", "India", "Juliett",
    "Kilo", "Lima", "Mike", "Hopewell", "Oscar",
    "Papa", "Quebec", "Romeo", "Sierra", "Tango",
    "Ester", "Quad", "Jovian", "Lilly", "Agile"
]

@app.middleware("http")
async def add_security_headers(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    """
    Adds security response headers flagged by the vulnerability scan.

    Args:
        request (Request): The incoming HTTP request object.
        call_next (Callable[[Request], Awaitable[Response]]): The next middleware or route handler in the chain.

    Returns:
        Response: The HTTP response with the appended security headers.
    """
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Content-Security-Policy"] = "frame-ancestors 'none'"
    return response

host_name = os.getenv("API_HOST", "localhost")

app.add_middleware(
        CORSMiddleware,
        allow_origins=[FRONTEND_URL, f"https://{host_name}:80"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

@app.get(
    router_url_prefix+"count",
    dependencies=[Depends(RequireRole(TIMETABLE_READ))]
)
def get_timetable_count(user: dict = Depends(get_current_user)) -> int:
    """Get the number of timetables visible to the user (either owned by the user or public).

    Returns:
        int: Total number of available timetables
    """
    return db.get_timetable_count(get_user_display_name(user))

@app.get(
    router_url_prefix,
    response_model=list[TimetableModel],
    dependencies=[Depends(RequireRole(TIMETABLE_READ))],
)
def get_timetables(
    page: int = Query(0, ge=0),
    page_size: int = Query(20, ge=0),
    user: dict = Depends(get_current_user)
):
    """
    Gets timetables that are either public or owned by the
    currently signed-in user, newest first.

    Args:
        page (int): Zero-based page index.
        page_size (int): Number of timetables per page. 0 returns all
            timetables and ignores page.

    Returns:
        List of timetables for the requested page.
    """
    return db.get_timetables(get_user_display_name(user), page, page_size)

@app.get(
    router_url_prefix+"{timetable_id:int}",
    response_model=TimetableModel | None,
    dependencies=[Depends(RequireRole(TIMETABLE_READ))],
)
def get_timetable(
    timetable_id: int,
    user: dict = Depends(get_current_user),
):
    """
    Gets a timetable of a specific id.

    Args:
        timetable_id (int): ID of the timetable to be retrieved.

    Returns:
        JSON object of the timetable with the specified ID.

    Raises:
        HTTPException: If the timetable does not exist or is private.
    """
    timetable = db.get_timetable(timetable_id, get_user_display_name(user))

    if not timetable:
        raise HTTPException(status_code=404, detail="Timetable not found")

    return timetable


@app.get(
    f"{router_url_prefix.rstrip('/')}/observations",
    dependencies=[Depends(RequireRole(TIMETABLE_CREATE))],
    status_code=status.HTTP_200_OK,
)
async def observations(
    start_date: date,
    end_date: date,
    state: Annotated[list[str], Query(min_length=1)],
    size: Annotated[int, Query(ge=1)] | Literal[""] | None = None,
):
    if end_date < start_date:
        raise HTTPException(
            status_code=400,
            detail="End date must be on or after the start date.",
        )

    try:
        return await get_observations(start_date, end_date, state, size)
    except httpx.RequestError as exc:
        raise HTTPException(
            status_code=502,
            detail="Could not connect to OPT.",
        ) from exc
    except httpx.HTTPStatusError as exc:
        raise HTTPException(
            status_code=502,
            detail="OPT returned an error.",
        ) from exc

@app.post(
    router_url_prefix,
    dependencies=[Depends(RequireRole(TIMETABLE_CREATE))],
    status_code=status.HTTP_202_ACCEPTED,
)
async def create_timetable(create_timetable: CreateTimetableModel, background_tasks: BackgroundTasks):
    """
    Generates a new timetable based on the provided proposals using either Genetic Algorithm or Reinforcement Learning.

    Args:
        create_timetable (CreateTimetableModel): Input for creating a timetable that contains start date, end date, proposals, and scheduling method.
    """
    timetable_name: str = random.choice(names)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    timetable_id: int = db.insert_placeholder_timetable(TimetableModel(
        id=0,
        name=timetable_name,
        start_date=create_timetable.start_date,
        end_date=create_timetable.end_date,
        is_public=create_timetable.is_public,
        proposals=create_timetable.proposals,
        unavailable_times=create_timetable.unavailable_times,
        scheduling_method=create_timetable.scheduling_method,
        created_by=create_timetable.created_by,
        source=create_timetable.source,
        date_created=now,
        date_modified=now,
        status=TimetableStatus.PENDING
    ))

    create_timetable.date_created = now

    background_tasks.add_task(
        run_timetable_generation,
        create_timetable=create_timetable,
        timetable_name=timetable_name,
        timetable_id=timetable_id,
        current_time=now,
    )

@app.patch(
    router_url_prefix+"rename/{timetable_id}",
    response_model=TimetableModel | None,
    dependencies=[Depends(RequireRole(TIMETABLE_UPDATE))],
)
def rename_timetable(timetable_id: int, request: RenameTimetableRequest):
    """
    Rename an existing timetable.

    Args:
        timetable_id (int): ID of the timetable to be renamed.

    Returns:
        JSON object of the updated timetable.
        If not found, None.
    """

    return db.rename_timetable(timetable_id, request.timetable_name)


@app.post(
    router_url_prefix + "optexport/{timetable_id}/{observation_id}",
    dependencies=[Depends(RequireRole(OBSERVATION_EXPORT))],
    status_code=status.HTTP_204_NO_CONTENT,
)
def export_observation_to_OPT(
    timetable_id: int,
    observation_id: str,
    user: dict = Depends(get_current_user),
) -> None:
    """
    Export a scheduled observation to be used in OPT. Placeholder function until we get the OPT endpoint.

    Args:
        timetable_id (int): ID of the timetable the observation is scheduled in.
        observation_id (str): ID of the observation to be exported.

    Raises:
        HTTPException: 404 if the timetable does not exist or is private, or the observation is not in it.
        HTTPException: 409 if the observation is not scheduled in the timetable.
        HTTPException: 501 if OPT_API_URL is not configured.
        HTTPException: 502 if OPT is unreachable or rejects the export.
        HTTPException: 504 if OPT does not respond in time.
    """

    timetable = db.get_timetable(timetable_id, get_user_display_name(user))

    if not timetable:
        raise HTTPException(status_code=404, detail="Timetable not found")

    observation = next((p for p in timetable.proposals if p.id == observation_id), None)

    if not observation:
        raise HTTPException(status_code=404, detail="Observation not found")

    if not observation.scheduled_start_datetime:
        raise HTTPException(status_code=409, detail="Observation is not scheduled")

    if not OPT_API_URL:
        raise HTTPException(status_code=501, detail="OPT export is not configured")

    payload = {
        "observation_id": observation.id,
        "scheduled_start_datetime": observation.scheduled_start_datetime,
        "build_time": observation.build_time > 0,
        # TODO: Set from the observation once phaseup time is added to the model.
        "phaseup_time": False,
    }

    try:
        resp = httpx.post(OPT_API_URL, json=payload, timeout=10)
        resp.raise_for_status()
    except httpx.TimeoutException as err:
        logger.exception("OPT export failed for observation %s in timetable %s", observation_id, timetable_id)
        raise HTTPException(status_code=504, detail="OPT did not respond in time") from err
    except httpx.RequestError as err:
        logger.exception("OPT export failed for observation %s in timetable %s", observation_id, timetable_id)
        raise HTTPException(status_code=502, detail="Could not reach OPT") from err
    except httpx.HTTPStatusError as err:
        logger.exception("OPT export failed for observation %s in timetable %s", observation_id, timetable_id)
        # TODO: This is a placeholder exception. Ideally this is where we would forward
        # any errors from OPT to the frontend, but since we don't know what errors we
        # could get or what shape they will be in I've just made this a placeholder for
        # now.
        raise HTTPException(status_code=502, detail="OPT rejected the export") from err


@app.patch(
    router_url_prefix+"visibility/{timetable_id}",
    response_model=TimetableModel | None,
)
def update_timetable_visibility(
    timetable_id: int,
    request: UpdateTimetableVisibilityRequest,
    user: dict = Depends(get_current_user),
):
    """Make an existing timetable public or private."""
    timetable = db.get_timetable(timetable_id)

    if not timetable:
        raise HTTPException(status_code=404, detail="Timetable not found")

    if normalize_name(timetable.created_by) != normalize_name(get_user_display_name(user)):
        raise HTTPException(status_code=403, detail="Only the creator can change visibility")

    return db.update_timetable_visibility(timetable_id, request.is_public)


@app.patch(
    router_url_prefix+"rerun/{timetable_id}",
    response_model=TimetableModel | None,
    dependencies=[Depends(RequireRole(TIMETABLE_UPDATE))],
)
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
    if db.check_timetable_exists(timetable_id):
        updated_timetable: TimetableModel = regenerate_timetable(timetable)
        updated_timetable.date_modified = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return db.replace_timetable(timetable_id, updated_timetable)



@app.patch(
    router_url_prefix+"{timetable_id}",
    response_model=TimetableModel | None,
    dependencies=[Depends(RequireRole(TIMETABLE_UPDATE))],
)
async def add_observations_to_timetable(timetable_id: int, timetable: TimetableModel, background_tasks: BackgroundTasks, added_source: str = ""):
    """
    Add more observations to an existing timetable.

    Args:
        timetable_id (int): ID of the timetable to be updated.
        timetable (TimetableModel): Updated timetable data.
        added_source (str): Source of the newly added observations.

    Returns:
        JSON object of the updated timetable.
        If not found, None.
    """

    try: 
        if timetable.id != timetable_id:
            raise HTTPException(
                status_code=400,
                detail="Timetable ID does not match the URL",
            )
        if not db.check_timetable_exists(timetable_id):
            raise HTTPException(
                status_code=404,
                detail="Timetable not found",
            )
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        create_timetable = CreateTimetableModel(
            id=timetable_id,
            name=timetable.name,
            start_date=timetable.start_date,
            end_date=timetable.end_date,
            is_public=timetable.is_public,
            proposals=timetable.proposals,
            unavailable_times=timetable.unavailable_times,
            scheduling_method=timetable.scheduling_method,
            created_by=timetable.created_by,
            source=timetable.source,
            date_created=timetable.date_created,
            date_modified=now,
            status=TimetableStatus.PENDING
        )
        timetable.status=TimetableStatus.PENDING
        db.set_timetable_status(timetable_id, TimetableStatus.PENDING)
        scheduling_method = timetable.scheduling_method

        if scheduling_method == "genetic_algorithm":
            for proposal in timetable.proposals:
                scheduled = proposal.scheduled_start_datetime

                if scheduled:
                    timetable.unavailable_times = [
                        unavailable_time
                        for unavailable_time in timetable.unavailable_times
                        if unavailable_time.start_datetime != scheduled
                    ]      
                proposal.scheduled_start_datetime = ""

            background_tasks.add_task(
                run_timetable_generation,
                create_timetable=create_timetable,
                timetable_name=timetable.name,
                timetable_id=timetable.id,
                current_time=now,
                rollback_on_failure=True,
                added_source=added_source,
            )

            return timetable
        elif scheduling_method == "reinforcement_learning":
            background_tasks.add_task(
                run_timetable_generation,
                create_timetable=create_timetable,
                timetable_name=timetable.name,
                timetable_id=timetable.id,
                current_time=now,
                rollback_on_failure=True,
                added_source=added_source,
            )

            return timetable
    except Exception as err:
        logger.exception("Failed to update timetable %s", timetable_id)
        raise HTTPException(status_code=500, detail="Failed to update timetable. Please try again." ) from err
    return None

@app.delete(
    router_url_prefix+"{timetable_id}",
    response_model=TimetableModel | None,
    dependencies=[Depends(RequireRole(TIMETABLE_DELETE))],
)
def delete_timetable(timetable_id: int):
    """
    Deletes a timetable by its ID.

    Args:
        timetable_id (int): ID of the timetable to be deleted.

    Returns:
        JSON object of deleted timetable.
        If not found, returns None.
    """
    return db.delete_timetable(timetable_id)

@app.get(
    router_url_prefix + "{timetable_id}/lst_windows_utilization",
    response_model=dict[str, Any] | None,
    dependencies=[Depends(RequireRole(TIMETABLE_READ))],
)
def get_lst_windows_utilization(
    timetable_id: int,
    lst_window_duration: int = 3600,
    group_by: Literal["Week", "Month", "Total"] | None = None,
    user: dict = Depends(get_current_user),
):
    """
    Gets a timetable's LST windows utilization for a given window size.

    Args:
        timetable_id (int): ID of the timetable whose LST utilization is to be calculated.
        lst_window_duration (int): Duration of each LST window in seconds. Defaults to 3600 (1 hour).
        group_by (str): Time period to group utilization by. Defaults to None (i.e. don't group). Options are "Week", "Month", and "Total".

    Returns:
        List of LSTWindowUtilization objects, one per LST window, with scheduled and total duration. If timetable not found, returns None.
    """
    timetable = db.get_timetable(timetable_id, get_user_display_name(user))
    if timetable is None:
        raise HTTPException(status_code=404, detail="Timetable not found")
    
    group_by = group_by.casefold()

    bin_boundaries = []
    bin_labels = []
    if group_by == "month".casefold():
        start_date = datetime.fromisoformat(timetable.start_date)
        end_date = datetime.fromisoformat(timetable.end_date)

        different_years = start_date.year != end_date.year

        bin_labels.append(
            calendar.month_name[start_date.month]
            + (f", {start_date.year}" if different_years else "")
        )

        if different_years:
            months = (
                [(m, start_date.year) for m in range(start_date.month + 1, 13)]
                + [
                    (m, y)
                    for m in range(1, 13)
                    for y in range(start_date.year + 1, end_date.year)
                ]
                + [(m, end_date.year) for m in range(1, end_date.month + 1)]
            )
        else:
            months = [
                (m, start_date.year)
                for m in range(start_date.month + 1, end_date.month + 1)
            ]

        for m, y in months:
            bin_labels.append(calendar.month_name[m] + (f", {y}" if different_years else ""))
            bin_boundaries.append((datetime(y, m, 1) - start_date).days)
    else:
        bin_labels.append("Total")

    bins = calculate_lst_windows_utilization(timetable_model=timetable, lst_window_duration=lst_window_duration, bin_boundaries=bin_boundaries)

    return {"bin_labels": bin_labels, "utilization_windows": bins}

@app.get(
    router_url_prefix + "{timetable_id:int}/unscheduled_reasons/{observation_id}",
    dependencies=[Depends(RequireRole(TIMETABLE_READ))],
)
def get_unscheduled_reasons(
    timetable_id: int,
    observation_id: str,
    user: dict = Depends(get_current_user)
) -> UnscheduledReasons:
    
    timetable = db.get_timetable(timetable_id=timetable_id, created_by=get_user_display_name(user))

    if not timetable:
        raise HTTPException(status_code=404, detail="Timetable not found")

    observation = next((p for p in timetable.proposals if p.id == observation_id), None)

    if not observation:
        raise HTTPException(status_code=404, detail="Observation not found")

    if observation.scheduled_start_datetime:
        raise HTTPException(status_code=409, detail="Observation is scheduled")

    # Check that observation duration is valid
    try:
        duration = float(observation.simulated_duration)
    except ValueError:
        duration = 0

    if duration <= 0:
        raise HTTPException(status_code=400, detail="Observation has invalid duration")

    unscheduled_reasons = get_unscheduled_observation_reasons(timetable, observation)

    return unscheduled_reasons

@app.route('/api/v1/health')
def health_route():
    return {"status": "ok", "timestamp": time.time()}

def main():
    watch_dirs: list[str] = []

    for path in os.listdir():
        # Skip non-directories or logs folder
        if os.path.isdir(path) and not path.startswith("logs"):
            watch_dirs.append(path)

    uvicorn.run(
        "app.main:app",
        host='0.0.0.0',
        port=8000,
        reload=True,
        reload_dirs=watch_dirs
    )


if __name__ == "__main__":
    main()
