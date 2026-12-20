from __future__ import annotations

import time
from typing import Any, Optional

import httpx

_SOIL_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}


def _classify_texture(clay_pct: float, sand_pct: float, silt_pct: float) -> tuple[str, str]:
    if sand_pct >= 65:
        return "Sandy Loam", "Low thermal inertia — cools rapidly on clear nights"
    if clay_pct >= 38:
        return "Clay / Black Cotton Soil", "High thermal retention when moist; cracks when dry"
    if silt_pct >= 45:
        return "Silty Loam", "Moderate-high heat capacity and moisture holding"
    return "Red Loam / Clay Loam", "Balanced drainage and moderate nocturnal heat release"


async def fetch_soil_intelligence(
    lat: float,
    lon: float,
    soil_temp_0cm: float,
    soil_temp_6cm: float,
    soil_moisture_m3: float,
) -> dict[str, Any]:
    """
    Combines ISRIC SoilGrids v2.0 properties (0-5cm / 5-15cm) with live Open-Meteo
    soil temperature & volumetric moisture to assess nocturnal heat retention.
    """
    key = f"soil:{round(lat, 2)}:{round(lon, 2)}"
    cached = _SOIL_CACHE.get(key)
    soilgrids_props: Optional[dict[str, float]] = None
    source_note = "ISRIC SoilGrids v2.0 + Open-Meteo Soil Telemetry"

    if cached and (time.time() - cached[0] < 86400):
        soilgrids_props = cached[1]
    else:
        try:
            async with httpx.AsyncClient(timeout=6.0) as client:
                resp = await client.get(
                    "https://rest.isric.org/soilgrids/v2.0/properties/query",
                    params=[
                        ("lon", round(lon, 4)),
                        ("lat", round(lat, 4)),
                        ("property", "clay"),
                        ("property", "sand"),
                        ("property", "silt"),
                        ("property", "phh2o"),
                        ("property", "soc"),
                        ("depth", "0-5cm"),
                        ("value", "mean"),
                    ],
                )
                if resp.status_code == 200:
                    layers = resp.json().get("properties", {}).get("layers", [])
                    parsed: dict[str, float] = {}
                    for lyr in layers:
                        name = lyr.get("name")
                        depths = lyr.get("depths", [])
                        if depths:
                            mean_val = depths[0].get("values", {}).get("mean")
                            if mean_val is not None:
                                parsed[name] = float(mean_val)
                    if "clay" in parsed and "sand" in parsed:
                        soilgrids_props = {
                            "clay_pct": round(parsed.get("clay", 260) / 10.0, 1),
                            "sand_pct": round(parsed.get("sand", 450) / 10.0, 1),
                            "silt_pct": round(parsed.get("silt", 290) / 10.0, 1),
                            "ph": round(parsed.get("phh2o", 65) / 10.0, 2),
                            "organic_carbon_g_kg": round(parsed.get("soc", 120) / 10.0, 1),
                        }
                        _SOIL_CACHE[key] = (time.time(), soilgrids_props)
        except Exception:
            pass

    if not soilgrids_props:
        # Karnataka/Deccan Plateau agronomic baseline fallback when SoilGrids is rate-limited
        source_note = "Deccan Red-Loam Baseline + Live Open-Meteo Soil Telemetry"
        soilgrids_props = {
            "clay_pct": 28.5,
            "sand_pct": 44.0,
            "silt_pct": 27.5,
            "ph": 6.6,
            "organic_carbon_g_kg": 11.4,
        }

    texture_name, thermal_behavior = _classify_texture(
        soilgrids_props["clay_pct"], soilgrids_props["sand_pct"], soilgrids_props["silt_pct"]
    )

    # Interpret moisture & thermal buffering
    if soil_moisture_m3 < 0.14:
        moisture_status = "Dry topsoil"
        radiative_cooling_modifier = "Increases nocturnal cooling risk (dry soil insulates poorly)"
    elif soil_moisture_m3 < 0.28:
        moisture_status = "Optimal moisture"
        radiative_cooling_modifier = "Moderate daytime heat storage and steady nighttime release"
    else:
        moisture_status = "Moist / High heat capacity"
        radiative_cooling_modifier = "Buffers air temperature near canopy by releasing latent heat"

    return {
        "source": source_note,
        "soil_temp_0cm_c": round(soil_temp_0cm, 1),
        "soil_temp_6cm_c": round(soil_temp_6cm, 1),
        "soil_moisture_m3": round(soil_moisture_m3, 3),
        "moisture_status": moisture_status,
        "texture": texture_name,
        "thermal_behavior": thermal_behavior,
        "radiative_cooling_modifier": radiative_cooling_modifier,
        **soilgrids_props,
    }
