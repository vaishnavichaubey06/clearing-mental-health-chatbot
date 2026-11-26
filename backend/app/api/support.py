
import asyncio
import time

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.deps import get_current_user
from app.models.user import User

router = APIRouter()

# Simple in-memory cache to avoid repeated requests for the same PIN.
_pincode_cache = {}
_nominatim_lock = asyncio.Lock()
_last_request_time = 0.0


@router.get("/support/location")
async def resolve_support_location(
    pincode: str = Query(..., min_length=6, max_length=6),
    current_user: User = Depends(get_current_user),
):
    global _last_request_time

    if not pincode.isdigit():
        raise HTTPException(
            status_code=400,
            detail="PIN code must contain exactly six digits.",
        )

    if pincode in _pincode_cache:
        return _pincode_cache[pincode]

    url = "https://nominatim.openstreetmap.org/search"

    params = {
        "postalcode": pincode,
        "country": "India",
        "format": "jsonv2",
        "limit": 1,
        "addressdetails": 1,
    }

    headers = {
        "User-Agent": "ClearingMentalHealthSupport/1.0"
    }

    try:
        async with _nominatim_lock:
            # Respect Nominatim's public service rate limit.
            wait_time = 1.0 - (time.monotonic() - _last_request_time)
            if wait_time > 0:
                await asyncio.sleep(wait_time)

            async with httpx.AsyncClient(timeout=15) as client:
                response = await client.get(
                    url,
                    params=params,
                    headers=headers,
                )
                response.raise_for_status()

            _last_request_time = time.monotonic()

        results = response.json()

        if not results:
            raise HTTPException(
                status_code=404,
                detail="Location not found for this PIN code.",
            )

        result = results[0]

        location = {
            "latitude": float(result["lat"]),
            "longitude": float(result["lon"]),
            "formatted": result.get("display_name", ""),
        }

        _pincode_cache[pincode] = location
        return location

    except HTTPException:
        raise
    except (httpx.HTTPError, ValueError, KeyError) as error:
        raise HTTPException(
            status_code=502,
            detail="Unable to resolve this PIN code right now. Please try again.",
        ) from error
