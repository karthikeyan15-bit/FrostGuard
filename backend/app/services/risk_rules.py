from __future__ import annotations

from typing import Any


def _build_actionable_remedies(
    crop_profile: dict[str, Any],
    forecast_tmin: float,
    stress_c: float,
    critical_c: float,
    frost_c: float,
    wind_ms: float,
    cloud_cover: float,
    soil_moisture: float,
    humidity_pct: float,
    frost_risk: str,
    overall_level: str,
) -> dict[str, Any]:
    """
    Generates condition-driven, time-bound field remedies tailored to the exact
    cold-stress or radiative-frost issue forecast to arise.
    """
    crop_name = crop_profile["name"]
    crop_id = crop_profile["id"]
    stage = crop_profile["selected_stage"]
    category = crop_profile.get("category", "")
    sub_category = crop_profile.get("sub_category", "")

    deficit = round(stress_c - forecast_tmin, 1)
    if forecast_tmin <= frost_c or frost_risk == "SEVERE_FROST_WATCH":
        anticipated_problem = (
            f"Frost danger for {crop_name} ({stage}): Night temperature ({forecast_tmin:.1f}°C) may freeze leaves and flowers (safe limit: {stress_c:.1f}°C)."
        )
    elif forecast_tmin <= critical_c:
        anticipated_problem = (
            f"Strong cold warning for {crop_name} ({stage}): Night temperature ({forecast_tmin:.1f}°C) is {deficit:.1f}°C below the safe limit ({stress_c:.1f}°C)."
        )
    elif forecast_tmin <= stress_c:
        anticipated_problem = (
            f"Cold stress likely for {crop_name} ({stage}): Night temperature ({forecast_tmin:.1f}°C) falls below the {stress_c:.1f}°C safe limit — flowers or fruit may drop."
        )
    elif overall_level in {"GUARDED", "MODERATE"}:
        anticipated_problem = (
            f"Chilly night ahead for {crop_name} ({stage}): Low ({forecast_tmin:.1f}°C) is close to the {stress_c:.1f}°C limit, so a clear calm night can chill tender shoots."
        )
    else:
        anticipated_problem = (
            f"Safe night temperature ({forecast_tmin:.1f}°C vs {stress_c:.1f}°C safe limit). Follow regular watering and field care."
        )

    remedies: list[dict[str, str]] = []
    at_risk = overall_level in {"GUARDED", "MODERATE", "HIGH", "CRITICAL"} or frost_risk != "MINIMAL"

    # 1. Soil-Moisture-Aware Thermal Irrigation Remedy (plain farmer steps)
    if at_risk:
        if soil_moisture < 0.28:
            remedies.append(
                {
                    "id": "rem_irrigation",
                    "priority": "URGENT" if overall_level in {"HIGH", "CRITICAL"} else "RECOMMENDED",
                    "timing": "Today, 4:00 – 5:30 PM",
                    "title": "Give Light Evening Watering",
                    "action": (
                        f"Turn on drip or run light water into rows for 15–20 minutes before sunset so the top soil feels damp (not flooded)."
                    ),
                    "dosage_or_metric": "15–20 min light watering (damp top soil)",
                    "why_it_works": "Damp soil stores daytime sun heat and slowly keeps the air around plants 1–2°C warmer overnight.",
                    "expected_gain": "Keeps plants 1–2°C warmer",
                }
            )
        else:
            remedies.append(
                {
                    "id": "rem_hold_water",
                    "priority": "RECOMMENDED",
                    "timing": "Tonight",
                    "title": "Skip Watering Tonight (Soil Already Wet)",
                    "action": (
                        f"Do not water this evening — the soil is already wet and air humidity is {humidity_pct:.0f}%. Standing cold water around roots can cause rot."
                    ),
                    "dosage_or_metric": "Keep drains open; no extra water",
                    "why_it_works": "Wet soil already holds warmth. Adding more water pushes air out of the roots and invites fungus.",
                    "expected_gain": "Stops root rot & mildew",
                }
            )

    # 2. Plain Nutrient / Protection Spray (easy sprayer tank measurements)
    if at_risk:
        if crop_id in {"mustard", "cumin", "coriander_seed", "fennel", "fenugreek_seed"}:
            spray_title = "Crop-Safe Anti-Frost Tank Spray"
            spray_dosage = "30 g Potash (0:0:50) OR 30 g Thiourea in 15 L sprayer tank"
        elif category == "Flowers":
            spray_title = "Flower Strength Spray & Curtain Closure"
            spray_dosage = "45 g Potash (0:0:50) in 15 L tank + close side curtains by 4:30 PM"
        else:
            spray_title = "Potash Strength Spray for Leaves & Flowers"
            spray_dosage = "75 g Potash (0:0:50 or 13:0:45) in one 15 L backpack tank"

        remedies.append(
            {
                "id": "rem_foliar",
                "priority": "URGENT" if overall_level in {"MODERATE", "HIGH", "CRITICAL"} else "PREVENTIVE",
                "timing": "Today, 3:00 – 5:00 PM",
                "title": spray_title,
                "action": (
                    f"Mix into clean water and spray evenly on {crop_name} leaves and flowers while it is still bright so leaves dry before night."
                ),
                "dosage_or_metric": spray_dosage,
                "why_it_works": "Potash strengthens leaf sap (just like thicker juice freezes slower), helping flowers stay on the plant in cold air.",
                "expected_gain": "Protects flowers & young fruit",
            }
        )

    # 3. Simple Mulch & Cold-Wind Cover
    if at_risk and (cloud_cover <= 45 or wind_ms <= 2.5 or forecast_tmin <= stress_c):
        if sub_category in {"Solanaceous", "Gourds & Melons", "Loose Flowers", "Cut Flowers"} or crop_id in {"tomato", "chilli", "capsicum", "strawberry"}:
            cover_action = (
                "Spread a 2-inch (5 cm) layer of dry straw or dry grass around plant roots, and put a gunny sack, plastic sheet, or shade net along the cold north wind side."
            )
            cover_metric = "2-inch dry straw mulch + wind-side cover"
        elif crop_id in {"banana", "papaya"}:
            cover_action = "Cover young fruit bunches with breathable bags and tie dry leaves around outer border stems."
            cover_metric = "Bunch bags + dry leaf wrap on border plants"
        else:
            cover_action = "Cover bare soil near plant roots with dry straw or crop stalks to keep ground warmth trapped inside."
            cover_metric = "2-inch dry straw mulch on ridges / root base"

        remedies.append(
            {
                "id": "rem_mulch_windbreak",
                "priority": "RECOMMENDED",
                "timing": "Before Sunset (5:00 – 6:00 PM)",
                "title": "Cover Soil & Block Cold Wind",
                "action": cover_action,
                "dosage_or_metric": cover_metric,
                "why_it_works": "Straw works like a warm blanket over the soil, and side screens stop chilly wind from blowing directly onto leaves.",
                "expected_gain": "Holds warmth near roots",
            }
        )

    # 4. Early Morning Emergency Frost Shield
    if frost_risk in {"SEVERE_FROST_WATCH", "RADIATIVE_FROST_POSSIBLE"} or forecast_tmin <= 4.0:
        remedies.append(
            {
                "id": "rem_predawn_frost",
                "priority": "URGENT",
                "timing": "Early Morning, 2:00 – 6:00 AM",
                "title": "Early Morning Smoke or Sprinkler Shield",
                "action": (
                    "Light small, safe dry-grass/leaf smudge piles at the windward field edge for a light smoke screen between 2–6 AM, or run brief sprinkler cycles."
                ),
                "dosage_or_metric": "Smoke screen or short sprinkler bursts at 0–2°C",
                "why_it_works": "A thin smoke layer traps ground warmth under the clear night sky so ice does not burn tender leaves at sunrise.",
                "expected_gain": "Stops leaf burn at dawn",
            }
        )

    # 5. Routine Care when risk is LOW
    if not remedies:
        remedies = [
            {
                "id": "rem_potash_routine",
                "priority": "ROUTINE",
                "timing": "Normal Schedule",
                "title": "Continue Normal Water & Fertilizer Care",
                "action": f"Keep {crop_name} ({stage}) healthy with regular watering and light dry mulch around root zones.",
                "dosage_or_metric": "No emergency frost treatment needed tonight",
                "why_it_works": "Healthy crops handle sudden cool nights much better when soil moisture and potash are balanced.",
                "expected_gain": "Keeps crop strong",
            },
            {
                "id": "rem_monitor_evening",
                "priority": "PREVENTIVE",
                "timing": "Daily at 5:00 PM",
                "title": "Quick 5 PM Temperature Check",
                "action": "Check FrostGuard again around 5 PM if the sky becomes clear and wind stops, as open fields cool faster after sunset.",
                "dosage_or_metric": f"Watch if night low drops near {stress_c:.1f}°C",
                "why_it_works": "Checking before sunset leaves enough time to give light evening drip watering if needed.",
                "expected_gain": "Early warning before cold snaps",
            },
        ]

    return {
        "anticipated_problem": anticipated_problem,
        "estimated_protection_buffer": "About 1–2°C warmer" if at_risk else "Safe tonight",
        "remedies": remedies,
    }


def evaluate_scientific_risk(
    climate: dict[str, Any],
    crop_profile: dict[str, Any],
    soil: dict[str, Any],
    ml_result: dict[str, Any],
) -> dict[str, Any]:
    """
    Scientific Rules Engine for crop cold-stress & radiative frost conditions across India.
    Combines crop-stage physiological thresholds, radiative cooling physics,
    soil thermal inertia, next-day cold-event probability, and actionable field remedies.
    """
    current = climate["current"]
    tomorrow = climate["tomorrow_forecast"]
    thresholds = crop_profile["thresholds"]

    forecast_tmin = float(min(tomorrow["tmin_c"], tomorrow.get("next_24h_min_c", tomorrow["tmin_c"])))
    current_temp = float(current["temperature_c"])
    dew_point = float(current["dew_point_c"])
    wind_ms = float(current["wind_speed_ms"])
    cloud_cover = float(current["cloud_cover_pct"])
    humidity_pct = float(current["humidity_pct"])
    soil_moisture = float(soil["soil_moisture_m3"])

    stress_c = float(thresholds["stress_c"])
    critical_c = float(thresholds["critical_c"])
    frost_c = float(thresholds["frost_c"])

    radiative_factors: list[str] = []
    radiative_score = 0
    if cloud_cover <= 30:
        radiative_score += 1
        radiative_factors.append(f"Clear sky ({cloud_cover:.0f}% cloud cover) accelerates overnight longwave heat loss")
    if wind_ms <= 2.2:
        radiative_score += 1
        radiative_factors.append(f"Calm winds ({wind_ms:.1f} m/s) allow cold air pooling at crop canopy")
    if soil_moisture < 0.16:
        radiative_score += 1
        radiative_factors.append(f"Dry topsoil ({soil_moisture:.3f} m³/m³) provides low overnight heat buffering")
    if (forecast_tmin - dew_point) <= 3.0:
        radiative_score += 1
        radiative_factors.append(f"Narrow dew-point spread (Tmin {forecast_tmin:.1f}°C vs Dew {dew_point:.1f}°C) favors heavy dew/frost")

    if forecast_tmin <= frost_c or (forecast_tmin <= 4.0 and radiative_score >= 3):
        frost_risk = "SEVERE_FROST_WATCH"
    elif forecast_tmin <= 6.0 and radiative_score >= 2:
        frost_risk = "RADIATIVE_FROST_POSSIBLE"
    elif radiative_score >= 2 and forecast_tmin <= stress_c:
        frost_risk = "COOLING_AMPLIFIED"
    else:
        frost_risk = "MINIMAL"

    ml_prob = float(ml_result["probability"])
    reasons: list[str] = []

    if forecast_tmin <= frost_c:
        overall_level = "CRITICAL"
        score = 92
    elif forecast_tmin <= critical_c:
        overall_level = "HIGH"
        score = 78
    elif forecast_tmin <= stress_c or ml_prob >= 0.65:
        overall_level = "MODERATE" if forecast_tmin > critical_c + 1.0 else "HIGH"
        score = 58 if overall_level == "MODERATE" else 74
    elif ml_prob >= 0.35 or forecast_tmin <= stress_c + 2.0:
        overall_level = "GUARDED"
        score = 35
    else:
        overall_level = "LOW"
        score = 15

    score = min(99, score + (radiative_score * 3 if forecast_tmin <= stress_c + 3.0 else 0))

    crop_name = crop_profile["name"]
    stage = crop_profile["selected_stage"]

    if forecast_tmin <= stress_c:
        reasons.append(
            f"Overnight low of {forecast_tmin:.1f}°C drops below the {crop_name} ({stage}) cold limit of {stress_c:.1f}°C."
        )
    elif frost_risk in {"SEVERE_FROST_WATCH", "RADIATIVE_FROST_POSSIBLE"}:
        reasons.append(
            f"Overnight low of {forecast_tmin:.1f}°C with clear, calm conditions — light frost watch active."
        )
    else:
        reasons.append(
            f"Overnight low of {forecast_tmin:.1f}°C stays safely above the {stress_c:.1f}°C limit for {crop_name} ({stage})."
        )

    reasons.append(f"Next-day cold-event probability (Tmin ≤ 12°C): {ml_result['probability_pct']}%.")
    reasons.extend(radiative_factors)

    alert_required = overall_level in {"MODERATE", "HIGH", "CRITICAL"} or frost_risk in {
        "RADIATIVE_FROST_POSSIBLE",
        "SEVERE_FROST_WATCH",
    }

    remedy_plan = _build_actionable_remedies(
        crop_profile=crop_profile,
        forecast_tmin=forecast_tmin,
        stress_c=stress_c,
        critical_c=critical_c,
        frost_c=frost_c,
        wind_ms=wind_ms,
        cloud_cover=cloud_cover,
        soil_moisture=soil_moisture,
        humidity_pct=humidity_pct,
        frost_risk=frost_risk,
        overall_level=overall_level,
    )

    return {
        "overall_risk_level": overall_level,
        "risk_score": int(score),
        "frost_rules_status": frost_risk,
        "alert_required": alert_required,
        "forecast_tmin_c": round(forecast_tmin, 1),
        "current_temp_c": round(current_temp, 1),
        "crop_thresholds_c": thresholds,
        "radiative_cooling_factors": radiative_factors,
        "reasons": reasons,
        "precautions": crop_profile["precautions"],
        "remedy_plan": remedy_plan,
        "references": crop_profile["references"],
    }
