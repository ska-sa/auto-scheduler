import os
import logging
import httpx
from datetime import date

from .models.proposal import Proposal

logger = logging.getLogger(__name__)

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
        selected = observations[:size] if isinstance(size, int) else observations
        # return [ProposalModel(**item) for item in selected]
        return selected