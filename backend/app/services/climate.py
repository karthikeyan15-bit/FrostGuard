from __future__ import annotations

import math
import time
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

import httpx

_CACHE: dict[str, tuple[float, Any]] = {}


def _cache_get(key: str, ttl_seconds: int = 300) -> Optional[Any]:
    item = _CACHE.get(key)
    if not item:
        return None
    ts, val = item
    if time.time() - ts > ttl_seconds:
        _CACHE.pop(key, None)
        return None
    return val


def _cache_set(key: str, val: Any) -> None:
    _CACHE[key] = (time.time(), val)


WMO_WEATHER_CODES = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    71: "Slight snow",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    95: "Thunderstorm",
}


def classify_india_agro_zone(lat: float, lon: float, location_name: str = "") -> str:
    """
    Maps coordinates and resolved Indian location names to one of India's
    15 official ICAR Agro-Climatic Zones.
    """
    loc = (location_name or "").lower()

    # 1. Exact State / Sub-region matching when location_name is available
    if any(k in loc for k in ["andaman", "nicobar", "lakshadweep", "port blair", "kavaratti"]):
        return "The Islands Region (Zone 15)"
    if any(k in loc for k in ["jammu", "kashmir", "srinagar", "ladakh", "leh", "kargil", "himachal", "shimla", "kullu", "manali", "uttarakhand", "dehradun", "nainital"]):
        return "Western Himalayan Region (Zone 1)"
    if any(k in loc for k in ["assam", "sikkim", "gangtok", "arunachal", "itanagar", "manipur", "imphal", "meghalaya", "shillong", "mizoram", "aizawl", "nagaland", "kohima", "tripura", "agartala", "darjeeling", "jalpaiguri", "cooch behar", "kalimpong"]):
        return "Eastern Himalayan Region (Zone 2)"
    if "west bengal" in loc or any(k in loc for k in ["kolkata", "howrah", "bardhaman", "burdwan", "nadia", "murshidabad"]):
        return "Lower Gangetic Plains Region (Zone 3)"
    if "bihar" in loc or any(k in loc for k in ["patna", "gaya", "muzaffarpur", "bhagalpur", "varanasi", "gorakhpur", "prayagraj", "allahabad", "ayodhya"]):
        return "Middle Gangetic Plains Region (Zone 4)"
    if "uttar pradesh" in loc or any(k in loc for k in ["lucknow", "agra", "meerut", "kanpur", "bareilly", "aligarh", "moradabad", "mathura"]):
        if "jhansi" in loc or "banda" in loc or "lalitpur" in loc or "chitrakoot" in loc:
            return "Central Plateau and Hills Region (Zone 8)"
        return "Upper Gangetic Plains Region (Zone 5)"
    if any(k in loc for k in ["punjab", "ludhiana", "amritsar", "jalandhar", "patiala", "haryana", "karnal", "hisar", "rohtak", "delhi", "chandigarh", "ganganagar"]):
        return "Trans-Gangetic Plains Region (Zone 6)"
    if any(k in loc for k in ["jharkhand", "ranchi", "jamshedpur", "dhanbad", "chhattisgarh", "raipur", "bilaspur", "nagpur", "amravati", "akola", "wardha", "chandrapur", "vidarbha", "sambalpur", "koraput", "rourkela"]):
        return "Eastern Plateau and Hills Region (Zone 7)"
    if any(k in loc for k in ["gujarat", "anand", "ahmedabad", "surat", "vadodara", "rajkot", "dadra", "nagar haveli", "daman", "diu"]):
        return "Gujarat Plains and Hills Region (Zone 13)"
    if any(k in loc for k in ["jaisalmer", "bikaner", "barmer", "jodhpur", "sikar", "churu", "nagaur", "jhunjhunu"]):
        return "Western Dry Region (Zone 14)"
    if any(k in loc for k in ["goa", "panaji", "kerala", "idukki", "kochi", "thiruvananthapuram", "kozhikode", "konkan", "ratnagiri", "sindhudurg", "mangaluru", "udupi", "kodagu", "coorg", "chikmagalur", "hassan", "nilgiris", "ooty", "kanyakumari"]):
        return "West Coast Plains and Ghats Region (Zone 12)"
    if any(k in loc for k in ["puducherry", "pondicherry", "chennai", "cuddalore", "thanjavur", "visakhapatnam", "vijayawada", "guntur", "kakinada", "nellore", "puri", "cuttack", "bhubaneswar"]):
        return "East Coast Plains and Hills Region (Zone 11)"
    if any(k in loc for k in ["telangana", "hyderabad", "warangal", "bengaluru", "bangalore", "kolar", "chikkaballapur", "mysuru", "mysore", "hubballi", "belagavi", "kurnool", "anantapur", "tirupati", "madurai", "coimbatore", "salem"]):
        return "Southern Plateau and Hills Region (Zone 10)"
    if "maharashtra" in loc or any(k in loc for k in ["nashik", "pune", "aurangabad", "chhatrapati sambhajinagar", "solapur", "satara", "sangli", "kolhapur", "indore", "ujjain", "dewas", "udaipur"]):
        return "Western Plateau and Hills Region (Zone 9)"
    if "madhya pradesh" in loc or "rajasthan" in loc or any(k in loc for k in ["bhopal", "gwalior", "jabalpur", "rewa", "sagar", "jaipur", "kota", "ajmer"]):
        return "Central Plateau and Hills Region (Zone 8)"
    if "odisha" in loc:
        return "East Coast Plains and Hills Region (Zone 11)" if lon >= 84.8 else "Eastern Plateau and Hills Region (Zone 7)"
    if "karnataka" in loc or "tamil nadu" in loc or "andhra pradesh" in loc:
        return "Southern Plateau and Hills Region (Zone 10)"

    # 2. Coordinate-based classification across all 15 zones
    if (lon >= 91.5 and lat <= 14.5) or (lon <= 74.2 and lat <= 12.5):
        return "The Islands Region (Zone 15)"
    if lat >= 32.2 or (lat >= 30.8 and 76.9 <= lon <= 81.0):
        return "Western Himalayan Region (Zone 1)"
    if (lat >= 26.2 and lon >= 88.0) or (lon >= 89.5 and lat >= 22.0):
        return "Eastern Himalayan Region (Zone 2)"
    if 21.5 <= lat <= 26.2 and 85.8 <= lon <= 89.5:
        return "Lower Gangetic Plains Region (Zone 3)"
    if 24.5 <= lat <= 27.6 and 81.8 <= lon <= 88.0:
        return "Middle Gangetic Plains Region (Zone 4)"
    if 26.2 <= lat <= 30.4 and 77.5 <= lon < 81.8:
        return "Upper Gangetic Plains Region (Zone 5)"
    if 28.0 <= lat <= 32.2 and 73.5 <= lon <= 77.8:
        return "Trans-Gangetic Plains Region (Zone 6)"
    if 20.0 <= lat <= 25.0 and 78.8 <= lon <= 86.2:
        return "Eastern Plateau and Hills Region (Zone 7)"
    if 23.0 <= lat <= 27.2 and 75.0 <= lon <= 81.5:
        return "Central Plateau and Hills Region (Zone 8)"
    if 24.0 <= lat <= 29.5 and lon < 75.0:
        return "Western Dry Region (Zone 14)"
    if 20.0 <= lat <= 24.5 and 68.0 <= lon <= 74.5:
        return "Gujarat Plains and Hills Region (Zone 13)"
    if 16.0 <= lat <= 23.0 and 73.5 <= lon <= 78.8:
        return "Western Plateau and Hills Region (Zone 9)"
    if lon <= 76.8 and lat <= 20.0:
        return "West Coast Plains and Ghats Region (Zone 12)"
    if lon >= 79.5 and lat <= 21.5:
        return "East Coast Plains and Hills Region (Zone 11)"
    return "Southern Plateau and Hills Region (Zone 10)"


async def search_india_locations(query: str, count: int = 10) -> list[dict[str, Any]]:
    """Searches villages, towns, cities, and districts across all of India."""
    q = query.strip()
    if len(q) < 2:
        return []
    key = f"search_in_v2:{q.lower()}"
    cached = _cache_get(key, ttl_seconds=3600)
    if cached is not None:
        return cached

    results: list[dict[str, Any]] = []
    seen: set[str] = set()

    async with httpx.AsyncClient(timeout=7.0) as client:
        # 1. Open-Meteo Geocoding (fast, clean district/state structure)
        try:
            resp = await client.get(
                "https://geocoding-api.open-meteo.com/v1/search",
                params={
                    "name": q,
                    "count": count,
                    "language": "en",
                    "format": "json",
                    "countryCode": "IN",
                },
            )
            if resp.status_code == 200:
                for item in resp.json().get("results", []):
                    parts = [item.get("name"), item.get("admin2"), item.get("admin1")]
                    clean_parts = []
                    for p in parts:
                        if p and p not in clean_parts:
                            clean_parts.append(p)
                    label = ", ".join(clean_parts) or item.get("name", q)
                    sig = f"{round(float(item['latitude']), 2)}:{round(float(item['longitude']), 2)}"
                    if sig not in seen:
                        seen.add(sig)
                        results.append(
                            {
                                "name": label,
                                "state": item.get("admin1", ""),
                                "district": item.get("admin2", ""),
                                "latitude": float(item["latitude"]),
                                "longitude": float(item["longitude"]),
                                "elevation_m": item.get("elevation"),
                            }
                        )
        except Exception:
            pass

        # 2. Nominatim India fallback/supplement for villages, taluks, and small towns
        if len(results) < 5:
            try:
                nom = await client.get(
                    "https://nominatim.openstreetmap.org/search",
                    params={
                        "q": q,
                        "countrycodes": "in",
                        "format": "jsonv2",
                        "addressdetails": 1,
                        "limit": 6,
                    },
                    headers={"User-Agent": "FrostGuard-AgriPlatform/1.1"},
                )
                if nom.status_code == 200:
                    for item in nom.json():
                        addr = item.get("address", {})
                        place = (
                            addr.get("village")
                            or addr.get("town")
                            or addr.get("city")
                            or addr.get("suburb")
                            or item.get("name")
                        )
                        dist = addr.get("state_district") or addr.get("county") or ""
                        state = addr.get("state") or ""
                        clean_parts = []
                        for p in [place, dist, state]:
                            if p and p not in clean_parts:
                                clean_parts.append(p)
                        label = ", ".join(clean_parts) or item.get("display_name", q)
                        lat = float(item["lat"])
                        lon = float(item["lon"])
                        sig = f"{round(lat, 2)}:{round(lon, 2)}"
                        if sig not in seen:
                            seen.add(sig)
                            results.append(
                                {
                                    "name": label,
                                    "state": state,
                                    "district": dist,
                                    "latitude": lat,
                                    "longitude": lon,
                                    "elevation_m": None,
                                }
                            )
            except Exception:
                pass

    if results:
        _cache_set(key, results[:count])
    return results[:count]


async def detect_live_ip_location(client_ip: Optional[str] = None) -> Optional[dict[str, Any]]:
    """Network IP geolocation fallback when browser GPS permission is denied or unavailable."""
    ip_arg = "" if not client_ip or client_ip in {"127.0.0.1", "::1", "localhost"} else f"{client_ip}/"
    try:
        async with httpx.AsyncClient(timeout=6.0) as client:
            resp = await client.get(f"https://ipapi.co/{ip_arg}json/", headers={"User-Agent": "FrostGuard/1.1"})
            if resp.status_code == 200:
                d = resp.json()
                if d.get("latitude") and d.get("longitude"):
                    parts = [d.get("city"), d.get("region")]
                    return {
                        "name": ", ".join([p for p in parts if p]) or "Live Network Location",
                        "latitude": float(d["latitude"]),
                        "longitude": float(d["longitude"]),
                        "source": "network_ip",
                    }
    except Exception:
        pass

    try:
        target = "" if not client_ip or client_ip in {"127.0.0.1", "::1", "localhost"} else client_ip
        async with httpx.AsyncClient(timeout=6.0) as client:
            resp = await client.get(f"http://ip-api.com/json/{target}")
            if resp.status_code == 200:
                d = resp.json()
                if d.get("status") == "success":
                    parts = [d.get("city"), d.get("regionName")]
                    return {
                        "name": ", ".join([p for p in parts if p]) or "Live Network Location",
                        "latitude": float(d["lat"]),
                        "longitude": float(d["lon"]),
                        "source": "network_ip",
                    }
    except Exception:
        pass
    return None


async def reverse_geocode(lat: float, lon: float) -> str:
    key = f"geo:{round(lat, 3)}:{round(lon, 3)}"
    cached = _cache_get(key, ttl_seconds=3600)
    if cached:
        return cached

    try:
        async with httpx.AsyncClient(timeout=6.0) as client:
            resp = await client.get(
                "https://nominatim.openstreetmap.org/reverse",
                params={"lat": lat, "lon": lon, "format": "jsonv2", "zoom": 10},
                headers={"User-Agent": "FrostGuard-AgriPlatform/1.0"},
            )
            if resp.status_code == 200:
                data = resp.json()
                addr = data.get("address", {})
                parts = [
                    addr.get("village")
                    or addr.get("town")
                    or addr.get("city")
                    or addr.get("county")
                    or addr.get("state_district"),
                    addr.get("state"),
                ]
                clean = ", ".join([p for p in parts if p])
                if clean:
                    _cache_set(key, clean)
                    return clean
    except Exception:
        pass

    fallback = f"{lat:.4f}°N, {lon:.4f}°E"
    _cache_set(key, fallback)
    return fallback


async def fetch_open_meteo_climate(lat: float, lon: float) -> dict[str, Any]:
    key = f"om:{round(lat, 3)}:{round(lon, 3)}"
    cached = _cache_get(key, ttl_seconds=180)
    if cached:
        return cached

    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": ",".join(
            [
                "temperature_2m",
                "relative_humidity_2m",
                "apparent_temperature",
                "dew_point_2m",
                "cloud_cover",
                "wind_speed_10m",
                "surface_pressure",
                "weather_code",
            ]
        ),
        "hourly": ",".join(
            [
                "temperature_2m",
                "relative_humidity_2m",
                "dew_point_2m",
                "wind_speed_10m",
                "cloud_cover",
                "soil_temperature_0cm",
                "soil_temperature_6cm",
                "soil_moisture_0_to_1cm",
                "shortwave_radiation",
                "vapor_pressure_deficit",
            ]
        ),
        "daily": ",".join(
            [
                "temperature_2m_min",
                "temperature_2m_max",
                "precipitation_sum",
                "wind_speed_10m_max",
                "shortwave_radiation_sum",
                "et0_fao_evapotranspiration",
            ]
        ),
        "past_days": 3,
        "forecast_days": 7,
        "timezone": "auto",
    }

    async with httpx.AsyncClient(timeout=12.0) as client:
        resp = await client.get(url, params=params)
        resp.raise_for_status()
        data = resp.json()

    current = data.get("current", {})
    hourly = data.get("hourly", {})
    daily = data.get("daily", {})

    hourly_times = hourly.get("time", [])
    current_time_str = current.get("time", "")
    hour_prefix = current_time_str[:13] if current_time_str else ""
    now_idx = 0
    for idx, t in enumerate(hourly_times):
        if t.startswith(hour_prefix):
            now_idx = idx
            break

    def _hval(arr_key: str, idx: int, default: float = 0.0) -> float:
        arr = hourly.get(arr_key, [])
        if 0 <= idx < len(arr) and arr[idx] is not None:
            return float(arr[idx])
        return default

    upcoming_hourly = []
    for i in range(now_idx, min(now_idx + 36, len(hourly_times))):
        upcoming_hourly.append(
            {
                "time": hourly_times[i],
                "temperature_c": _hval("temperature_2m", i),
                "dew_point_c": _hval("dew_point_2m", i),
                "humidity_pct": _hval("relative_humidity_2m", i),
                "wind_kmh": _hval("wind_speed_10m", i),
                "cloud_cover_pct": _hval("cloud_cover", i),
                "soil_temp_0cm": _hval("soil_temperature_0cm", i),
                "soil_temp_6cm": _hval("soil_temperature_6cm", i),
                "soil_moisture": _hval("soil_moisture_0_to_1cm", i),
                "vpd_kpa": _hval("vapor_pressure_deficit", i),
            }
        )

    daily_times = daily.get("time", [])
    daily_series = []
    for i, d_str in enumerate(daily_times):
        daily_series.append(
            {
                "date": d_str,
                "tmin_c": float(daily["temperature_2m_min"][i]),
                "tmax_c": float(daily["temperature_2m_max"][i]),
                "precip_mm": float(daily.get("precipitation_sum", [0] * len(daily_times))[i] or 0),
                "wind_max_kmh": float(daily.get("wind_speed_10m_max", [0] * len(daily_times))[i] or 0),
                "solar_mj_m2": float(daily.get("shortwave_radiation_sum", [0] * len(daily_times))[i] or 0),
                "et0_mm": float(daily.get("et0_fao_evapotranspiration", [0] * len(daily_times))[i] or 0),
            }
        )

    today_idx = min(3, max(0, len(daily_series) - 1))
    tomorrow_idx = min(today_idx + 1, len(daily_series) - 1)
    today_daily = daily_series[today_idx] if daily_series else {}
    tomorrow_daily = daily_series[tomorrow_idx] if daily_series else {}

    next_24h_temps = [h["temperature_c"] for h in upcoming_hourly[:24]] or [float(current.get("temperature_2m", 18.0))]
    next_24h_tmin = min(next_24h_temps)

    past_3_tmins = [d["tmin_c"] for d in daily_series[max(0, today_idx - 2) : today_idx + 1]]
    roll3_mean = sum(past_3_tmins) / len(past_3_tmins) if past_3_tmins else float(today_daily.get("tmin_c", 15.0))
    tmin_today = float(today_daily.get("tmin_c", current.get("temperature_2m", 15.0)))
    tmax_today = float(today_daily.get("tmax_c", tmin_today + 10.0))
    tmin_lag1 = float(daily_series[today_idx - 1]["tmin_c"]) if today_idx >= 1 else tmin_today
    dew_c = float(current.get("dew_point_2m", tmin_today - 3.0))
    wind_ms = float(current.get("wind_speed_10m", 6.0)) / 3.6
    doy = datetime.now(timezone.utc).timetuple().tm_yday

    ml_features = {
        "T2M_MIN": tmin_today,
        "T2M_MAX": tmax_today,
        "DIURNAL_RANGE": tmax_today - tmin_today,
        "T2MDEW": dew_c,
        "DEW_DEPRESSION": tmin_today - dew_c,
        "RH2M": float(current.get("relative_humidity_2m", 65.0)),
        "WS2M": wind_ms,
        "ALLSKY_SFC_SW_DWN": float(today_daily.get("solar_mj_m2", 18.0)),
        "PRECTOTCORR": float(today_daily.get("precip_mm", 0.0)),
        "TMIN_LAG1": tmin_lag1,
        "TMIN_ROLL3_MEAN": roll3_mean,
        "TMIN_ROLL3_DELTA": tmin_today - roll3_mean,
        "SIN_DOY": math.sin(2.0 * math.pi * doy / 365.25),
        "COS_DOY": math.cos(2.0 * math.pi * doy / 365.25),
    }

    wmo = int(current.get("weather_code", 0))
    result = {
        "source": "Live Meteorological & FAO-56 Agro-Telemetry",
        "agro_climatic_zone": classify_india_agro_zone(lat, lon),
        "timezone": data.get("timezone", "Asia/Kolkata"),
        "elevation_m": data.get("elevation"),
        "current": {
            "time": current.get("time"),
            "temperature_c": float(current.get("temperature_2m", 0)),
            "apparent_temperature_c": float(current.get("apparent_temperature", 0)),
            "humidity_pct": float(current.get("relative_humidity_2m", 0)),
            "dew_point_c": float(current.get("dew_point_2m", 0)),
            "wind_speed_kmh": float(current.get("wind_speed_10m", 0)),
            "wind_speed_ms": round(wind_ms, 2),
            "cloud_cover_pct": float(current.get("cloud_cover", 0)),
            "surface_pressure_hpa": float(current.get("surface_pressure", 1013)),
            "soil_temp_0cm": _hval("soil_temperature_0cm", now_idx, 18.0),
            "soil_temp_6cm": _hval("soil_temperature_6cm", now_idx, 19.0),
            "soil_moisture_m3": _hval("soil_moisture_0_to_1cm", now_idx, 0.22),
            "vpd_kpa": _hval("vapor_pressure_deficit", now_idx, 0.8),
            "et0_today_mm": round(float(today_daily.get("et0_mm", 3.5)), 2),
            "condition": WMO_WEATHER_CODES.get(wmo, "Clear / Fair"),
            "weather_code": wmo,
        },
        "tomorrow_forecast": {
            "date": tomorrow_daily.get("date"),
            "tmin_c": tomorrow_daily.get("tmin_c", next_24h_tmin),
            "tmax_c": tomorrow_daily.get("tmax_c", tmax_today),
            "next_24h_min_c": round(next_24h_tmin, 2),
            "wind_max_kmh": tomorrow_daily.get("wind_max_kmh", 0),
            "precip_mm": tomorrow_daily.get("precip_mm", 0),
            "et0_mm": round(float(tomorrow_daily.get("et0_mm", 3.5)), 2),
        },
        "hourly_forecast": upcoming_hourly,
        "daily_forecast": daily_series[today_idx:],
        "ml_features": ml_features,
    }
    _cache_set(key, result)
    return result


async def fetch_era5_nasa_historical_context(lat: float, lon: float) -> dict[str, Any]:
    key = f"hist:{round(lat, 2)}:{round(lon, 2)}"
    cached = _cache_get(key, ttl_seconds=3600)
    if cached:
        return cached

    end_dt = datetime.now(timezone.utc).date() - timedelta(days=5)
    start_dt = end_dt - timedelta(days=30)

    era5_summary: dict[str, Any] = {
        "source": "30-Day Reanalysis & Agro-Climatology Baseline",
        "period": f"{start_dt.isoformat()} to {end_dt.isoformat()}",
        "avg_tmin_c": None,
        "min_tmin_c": None,
        "cold_days_le_12c": 0,
        "nasa_power_recent_tmin_c": None,
    }

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(
                "https://archive-api.open-meteo.com/v1/archive",
                params={
                    "latitude": lat,
                    "longitude": lon,
                    "start_date": start_dt.isoformat(),
                    "end_date": end_dt.isoformat(),
                    "daily": "temperature_2m_min,temperature_2m_max",
                    "models": "era5_land",
                    "timezone": "auto",
                },
            )
            if resp.status_code == 200:
                tmins = [v for v in resp.json().get("daily", {}).get("temperature_2m_min", []) if v is not None]
                if tmins:
                    era5_summary["avg_tmin_c"] = round(sum(tmins) / len(tmins), 2)
                    era5_summary["min_tmin_c"] = round(min(tmins), 2)
                    era5_summary["cold_days_le_12c"] = sum(1 for v in tmins if v <= 12.0)
    except Exception:
        pass

    try:
        p_end = end_dt.strftime("%Y%m%d")
        p_start = (end_dt - timedelta(days=10)).strftime("%Y%m%d")
        async with httpx.AsyncClient(timeout=10.0) as client:
            r2 = await client.get(
                "https://power.larc.nasa.gov/api/temporal/daily/point",
                params={
                    "parameters": "T2M_MIN",
                    "community": "AG",
                    "longitude": lon,
                    "latitude": lat,
                    "start": p_start,
                    "end": p_end,
                    "format": "JSON",
                },
            )
            if r2.status_code == 200:
                vals = [
                    float(v)
                    for v in r2.json()["properties"]["parameter"]["T2M_MIN"].values()
                    if v is not None and v > -900
                ]
                if vals:
                    era5_summary["nasa_power_recent_tmin_c"] = round(sum(vals) / len(vals), 2)
    except Exception:
        pass

    _cache_set(key, era5_summary)
    return era5_summary
