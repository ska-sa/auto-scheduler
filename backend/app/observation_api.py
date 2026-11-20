import os
import logging
from fastapi import HTTPException
import httpx
from datetime import date, datetime, timezone
from .models.proposal import Proposal
from typing import Any

logger = logging.getLogger(__name__)


def extract_opt_dates(
    row: dict[str, Any], group: str, suffix: str
) -> list[datetime]:
    dates = []
    for column, value in row.items():
        if group not in column.lower() or not column.endswith(suffix):
            continue

        values = value if isinstance(value, list) else [value]
        for item in values:
            if not isinstance(item, str) or not item.strip():
                continue
            try:
                parsed = datetime.fromisoformat(item.strip())
            except ValueError:
                continue

            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=timezone.utc)
            dates.append(parsed.astimezone(timezone.utc))

    return dates

def opt_observation_to_proposal(row: dict[str, Any]) -> Proposal:
    def text(field: str) -> str:
        value = row.get(field)
        return "" if value is None else str(value)

    def flag(field: str) -> bool:
        return text(field).strip().lower() in {"true", "1", "yes"}

    def lst(primary: str, fallback: str) -> str:
        value = row.get(primary)
        return text(fallback) if value is None else str(value)

    return Proposal(
        id=row.get("id") or 0,
        description=text("description"),
        proposal_id=text("proposal_id"),
        owner_email=text("owner_email"),
        instrument_product=text("instrument_product"),
        instrument_integration_time=row.get("instrument_integration_time") or 0,
        instrument_band=text("instrument_band"),
        instrument_pool_resources=text("instrument_pool_resources"),
        instrument_center_freq=text("instrument_center_freq"),
        lst_start_time=lst("lst_start", "lst_start_time"),
        lst_start_end_time=lst("lst_start_end", "lst_start_end_time"),
        simulated_duration=row.get("simulated_duration") or 0,
        night_obs=flag("night_obs"),
        avoid_sunrise_sunset=flag("avoid_sunrise_sunset"),
        minimum_antennas=row.get("minimum_antennas") or 0,
        general_comments=text("general_comments"),
        preferred_dates_start_date=extract_opt_dates(
            row, "preferred_dates", "_start_date"
        ),
        preferred_dates_end_date=extract_opt_dates(
            row, "preferred_dates", "_end_date"
        ),
        avoid_dates_start_date=extract_opt_dates(row, "avoid_dates", "_start_date"),
        avoid_dates_end_date=extract_opt_dates(row, "avoid_dates", "_end_date"),
        score=0,
        scheduled_start_datetime=None,
        build_time=0,
    )

async def get_observations(
    start_date: date,
    end_date: date,
    state: list[str],
    size: int,
) -> list[Proposal]:
    base_url = os.environ["OPT_API"].rstrip("/")
    token = os.environ["OPT_API_SECRET"]

    params = [
        ("start_date", start_date.isoformat()),
        ("end_date", end_date.isoformat()),
        *[("state", s) for s in state],
        ("size", size),
    ]

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.get(
            f"{base_url}/general_obs",
            params=params,
            headers={"Authorization": f"Bearer {token}"},
        )
        if response.is_error:
            logger.warning(
                "OPT error: status=%s body=%s",
                response.status_code,
                response.text[:2000],
            )
        response.raise_for_status()
        observations = response.json()
        return [opt_observation_to_proposal(row) for row in observations]
    