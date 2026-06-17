"""
SECTION 9 METHODOLOGY — STEP 1: Data Collection and Preprocessing
====================================================================
Per project document Section 9, Step 1 requires:
  - Collect satellite data and field data
  - Georeferencing and projection
  - Image correction
  - Watershed delineation using DEM

This module implements the LIVE data collection portion (satellite/climate data).
Per the project's confirmed "real-time" definition: always fetch the latest
officially published reading, recalculated live on every request.

Sources used (Section 7 compliant):
  - Rainfall: NASA POWER (climatology + recent), CHIRPS-pattern via Open-Meteo
  - Evapotranspiration: NASA POWER (MODIS-derived ET0 product)
  - Elevation (DEM): OpenTopoData SRTM30m (free, no signup)
  - Temperature/Humidity/Wind/Solar radiation: NASA POWER

Watershed delineation (DEM-based) and georeferencing/image correction are handled
in the QGIS/SNAP processing pipeline (see docs/REMOTE_SENSING_PIPELINE.md) since
those are desktop-tool operations per Section 8, not REST-API operations. This
service provides the point-based real-time inputs that feed the formulas in
Step 2 onward, and the bulk satellite imagery handoff to that offline pipeline.
"""

import httpx
import asyncio
from datetime import datetime, timedelta
from typing import Optional


NASA_POWER_BASE = "https://power.larc.nasa.gov/api/temporal"
OPEN_METEO_BASE = "https://api.open-meteo.com/v1/forecast"
OPENTOPO_BASE = "https://api.opentopodata.org/v1/srtm30m"

# NASA POWER parameters mapped to what our hydrological formulas need:
#   T2M               -> mean_temperature_C            (Penman-Monteith)
#   RH2M              -> relative_humidity_pct          (Penman-Monteith)
#   WS2M              -> wind_speed_at_2m (scaled to u2) (Penman-Monteith)
#   ALLSKY_SFC_SW_DWN -> solar_radiation_MJm2day         (Penman-Monteith)
#   PRECTOTCORR       -> rainfall_mm                     (SCS-CN, recharge)
NASA_POWER_PARAMS = "T2M,RH2M,WS2M,ALLSKY_SFC_SW_DWN,PRECTOTCORR"


class ClimateDataUnavailable(Exception):
    """Raised when no live source could be reached; caller should fall back
    to the last known seasonal baseline rather than fail the whole request."""
    pass


async def fetch_nasa_power_climatology(lat: float, lon: float) -> dict:
    """
    Fetch NASA POWER long-term monthly climatology for a point.
    This is genuinely free, no API key, no signup (NASA POWER public endpoint).
    Returns annual-average-style values suitable as a stable baseline.
    """
    url = (
        f"{NASA_POWER_BASE}/monthly/climatology/point"
        f"?parameters={NASA_POWER_PARAMS}"
        f"&community=AG&longitude={lon}&latitude={lat}&format=JSON"
    )
    async with httpx.AsyncClient(timeout=15.0) as client:
        try:
            resp = await client.get(url)
            resp.raise_for_status()
            data = resp.json()
            params = data["properties"]["parameter"]

            def annual_avg(param_dict: dict) -> float:
                # NASA POWER climatology returns keys '01'..'12' plus 'ANN'
                if "ANN" in param_dict:
                    return float(param_dict["ANN"])
                vals = [v for k, v in param_dict.items() if k != "ANN"]
                return sum(vals) / len(vals) if vals else 0.0

            return {
                "mean_temperature_C": round(annual_avg(params.get("T2M", {})), 2),
                "relative_humidity_pct": round(annual_avg(params.get("RH2M", {})), 2),
                "wind_speed_u2_ms": round(annual_avg(params.get("WS2M", {})), 2),
                "solar_radiation_MJm2day": round(annual_avg(params.get("ALLSKY_SFC_SW_DWN", {})), 2),
                "rainfall_mm_daily_avg": round(annual_avg(params.get("PRECTOTCORR", {})), 3),
                "rainfall_mm_annual": round(annual_avg(params.get("PRECTOTCORR", {})) * 365, 1),
                "source": "NASA POWER (climatology, long-term average)",
                "fetched_live": True,
            }
        except (httpx.HTTPError, KeyError, ValueError) as e:
            raise ClimateDataUnavailable(f"NASA POWER unreachable: {e}")


async def fetch_open_meteo_recent(lat: float, lon: float) -> dict:
    """
    Fetch Open-Meteo recent + forecast rainfall/ET for real-time recalculation.
    Free, no signup, genuinely live (updates daily).
    """
    url = (
        f"{OPEN_METEO_BASE}?latitude={lat}&longitude={lon}"
        f"&daily=precipitation_sum,temperature_2m_max,temperature_2m_min,"
        f"et0_fao_evapotranspiration,wind_speed_10m_max"
        f"&past_days=7&forecast_days=7&timezone=auto"
    )
    async with httpx.AsyncClient(timeout=15.0) as client:
        try:
            resp = await client.get(url)
            resp.raise_for_status()
            data = resp.json()
            daily = data["daily"]
            precip = daily.get("precipitation_sum", [])
            et0 = daily.get("et0_fao_evapotranspiration", [])
            return {
                "recent_7day_rainfall_mm": round(sum(p for p in precip[:7] if p is not None), 2),
                "recent_avg_et0_mm_day": round(
                    sum(e for e in et0 if e is not None) / max(len([e for e in et0 if e is not None]), 1), 2
                ),
                "dates": daily.get("time", []),
                "source": "Open-Meteo (live daily)",
                "fetched_live": True,
            }
        except (httpx.HTTPError, KeyError, ValueError, ZeroDivisionError) as e:
            raise ClimateDataUnavailable(f"Open-Meteo unreachable: {e}")


async def fetch_elevation(lat: float, lon: float) -> dict:
    """
    Fetch SRTM 30m elevation for a point via OpenTopoData (free, no signup).
    Used for: Penman-Monteith altitude input, flood-risk elevation factor.
    """
    url = f"{OPENTOPO_BASE}?locations={lat},{lon}"
    async with httpx.AsyncClient(timeout=15.0) as client:
        try:
            resp = await client.get(url)
            resp.raise_for_status()
            data = resp.json()
            elevation = data["results"][0]["elevation"]
            return {
                "altitude_m": round(elevation, 1) if elevation is not None else None,
                "source": "OpenTopoData SRTM30m",
                "fetched_live": True,
            }
        except (httpx.HTTPError, KeyError, IndexError, ValueError) as e:
            raise ClimateDataUnavailable(f"OpenTopoData unreachable: {e}")


async def collect_all_live_data(lat: float, lon: float) -> dict:
    """
    Master Step-1 collector: gathers all live point data in parallel.
    This is what Section 9 Step 1 ("Collect satellite data and field data")
    means in practice for our system — every taluk query re-runs this fresh.

    Falls back gracefully: if one source fails, others still populate, and
    the response carries a flag so the frontend can show "estimated" instead
    of silently presenting stale/fake numbers as live.
    """
    results = {"latitude": lat, "longitude": lon, "collected_at": datetime.utcnow().isoformat() + "Z"}
    warnings = []

    tasks = {
        "climatology": fetch_nasa_power_climatology(lat, lon),
        "recent": fetch_open_meteo_recent(lat, lon),
        "elevation": fetch_elevation(lat, lon),
    }
    outcomes = await asyncio.gather(*tasks.values(), return_exceptions=True)

    for key, outcome in zip(tasks.keys(), outcomes):
        if isinstance(outcome, Exception):
            warnings.append(f"{key} fetch failed: {str(outcome)}")
            results[key] = None
        else:
            results[key] = outcome

    results["warnings"] = warnings
    results["all_sources_live"] = len(warnings) == 0
    return results
