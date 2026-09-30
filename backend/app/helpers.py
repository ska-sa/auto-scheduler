from datetime import date, datetime
from fastapi import HTTPException, logger

from app import db
from app.heuristics.main import schedule_observations
from app.models.schedule_request import ScheduleRequest
from app.models.timetable_model import (
    CreateTimetableModel,
    TimetableModel,
    TimetableStatus,
)
from app.utils.timetable_generator import generate_timetable
import logging

logger = logging.getLogger(__name__)

logger = logging.getLogger("uvicorn.error")

def run_timetable_generation(
    create_timetable: CreateTimetableModel,
    timetable_name: str,
    timetable_id: int,
    current_time: str,
):
    try:
        start_date = date.fromisoformat(create_timetable.start_date)
        end_date = date.fromisoformat(create_timetable.end_date)

        if create_timetable.scheduling_method == "reinforcement_learning":
            temp_timetable = TimetableModel(
                id=timetable_id,
                name=timetable_name,
                start_date=create_timetable.start_date,
                end_date=create_timetable.end_date,
                proposals=create_timetable.proposals,
                unavailable_times=create_timetable.unavailable_times,
                created_by=create_timetable.created_by,
                csv_filename=create_timetable.csv_filename,
                date_created=create_timetable.date_created,
                date_modified=current_time,
            )
            num_days = (end_date - start_date).days + 1
            generated_timetable = schedule_observations(
                ScheduleRequest(
                    timetable=temp_timetable,
                    num_days=num_days,
                    sort_fields=[
                        "-cadence",
                        "priority",
                        "-night_observation",
                        "-avoid_sunrise_sunset",
                        "-has_preferred_dates",
                        "-duration",
                    ],
                    unavailable_times=create_timetable.unavailable_times,
                )
            )
            generated_timetable.scheduling_method = "reinforcement_learning"

        else:  # Default to genetic_algorithm
            generated_timetable = generate_timetable(
                timetable_id,
                timetable_name,
                start_date,
                end_date,
                create_timetable.proposals,
                create_timetable.unavailable_times,
                create_timetable.created_by,
                create_timetable.csv_filename,
                current_time,
            )
            generated_timetable.scheduling_method = "genetic_algorithm"

        generated_timetable.status = TimetableStatus.COMPLETED
        db.replace_timetable(timetable_id, generated_timetable)

        return generated_timetable
    except Exception as err:
        logger.exception("Timetable generation failed for timetable %s", timetable_id)

        try:
            failed_timetable = TimetableModel(
                id=timetable_id,
                name=timetable_name,
                start_date=create_timetable.start_date,
                end_date=create_timetable.end_date,
                proposals=create_timetable.proposals,
                unavailable_times=create_timetable.unavailable_times,
                scheduling_method=create_timetable.scheduling_method,
                created_by=create_timetable.created_by,
                csv_filename=create_timetable.csv_filename,
                date_created=create_timetable.date_created,
                date_modified=datetime.date(datetime.now()),
                status=TimetableStatus.FAILED,
            )

            db.replace_timetable(timetable_id, failed_timetable)

        except Exception:
            logger.exception(
                "Could not save FAILED status for timetable %s",
                timetable_id,
            )
            raise HTTPException(status_code=500, detail="Timetable generation failed.")


        if isinstance(err, HTTPException):
            raise

        raise HTTPException(
            status_code=500,
            detail="Timetable generation failed.",
        ) from err


