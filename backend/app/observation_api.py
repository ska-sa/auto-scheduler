import os
from fastapi import logger
import httpx
from datetime import date


async def get_observations(
    start_date: date,
    end_date: date,
    state: list[str],
    size: int,
):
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
        response.raise_for_status()
        return response.json()