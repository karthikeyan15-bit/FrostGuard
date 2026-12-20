from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Query, Request, status
from fastapi.middleware.cors import CORSMiddleware
from mangum import Mangum

from .auth import (
    create_access_token,
    get_current_user,
    hash_password,
    sanitize_user,
    verify_google_oauth_payload,
    verify_password,
)
from .config import get_settings
from .database import RiskHistoryRepository, SQLiteRepository, get_repository
from .models import (
    AdvisorChatRequest,
    AlertAckRequest,
    FarmCreate,
    FarmUpdate,
    GoogleAuthRequest,
    LanguageCode,
    LanguageUpdateRequest,
    LiveAssessmentRequest,
    LoginRequest,
    SignupRequest,
    TranslateBatchRequest,
)
from .services.advisor import generate_advisor_response
from .services.climate import (
    classify_india_agro_zone,
    detect_live_ip_location,
    fetch_era5_nasa_historical_context,
    fetch_open_meteo_climate,
    reverse_geocode,
    search_india_locations,
)
from .services.crop import get_crop_profile, list_crops
from .services.risk_ml import load_ml_bundle, predict_cold_stress_probability
from .services.risk_rules import evaluate_scientific_risk
from .services.soil import fetch_soil_intelligence
from .services.translator import translate_alerts_list, translate_assessment_bundle, translate_texts


@asynccontextmanager
async def lifespan(_app: FastAPI):
    get_repository()
    load_ml_bundle()
    yield


app = FastAPI(
    title="FrostGuard API",
    description="Pan-India Crop Climate & Cold-Stress Decision-Support Platform",
    version="1.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health_check() -> dict[str, Any]:
    settings = get_settings()
    _, metrics = load_ml_bundle()
    return {
        "status": "ok",
        "service": "FrostGuard API",
        "ml_model_loaded": bool(metrics),
        "google_oauth_enabled": bool(settings.google_client_id),
    }


@app.get("/api/auth/config")
def auth_config() -> dict[str, Any]:
    settings = get_settings()
    return {
        "google_oauth_enabled": bool(settings.google_client_id),
        "google_client_id": settings.google_client_id or None,
        "cognito_enabled": bool(settings.cognito_user_pool_id and settings.cognito_client_id),
        "cognito_user_pool_id": settings.cognito_user_pool_id or None,
        "cognito_client_id": settings.cognito_client_id or None,
        "cognito_region": settings.cognito_region,
    }


# ---------------- AUTHENTICATION ---------------- #


@app.post("/api/auth/signup")
def signup(req: SignupRequest, repo: SQLiteRepository = Depends(get_repository)) -> dict[str, Any]:
    if repo.get_user_by_email(req.email):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists.")
    user = repo.create_user(
        name=req.name.strip(),
        email=req.email,
        password_hash=hash_password(req.password),
        district=req.district,
        preferred_language=req.preferred_language,
        auth_provider="local",
    )
    token = create_access_token(user["id"], user["email"])
    return {"access_token": token, "token_type": "bearer", "user": sanitize_user(user)}


@app.post("/api/auth/login")
def login(req: LoginRequest, repo: SQLiteRepository = Depends(get_repository)) -> dict[str, Any]:
    user = repo.get_user_by_email(req.email)
    if not user or not verify_password(req.password, user.get("password_hash")):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")
    token = create_access_token(user["id"], user["email"])
    return {"access_token": token, "token_type": "bearer", "user": sanitize_user(user)}


@app.post("/api/auth/google")
async def google_login(req: GoogleAuthRequest, repo: SQLiteRepository = Depends(get_repository)) -> dict[str, Any]:
    g_info = await verify_google_oauth_payload(
        credential=req.credential,
        access_token=req.access_token,
        code=req.code,
        redirect_uri=req.redirect_uri,
    )
    user = repo.get_user_by_email(g_info["email"])
    if not user:
        user = repo.create_user(
            name=g_info["name"],
            email=g_info["email"],
            password_hash=None,
            district="India",
            auth_provider="google",
            avatar_url=g_info.get("avatar_url"),
        )
    token = create_access_token(user["id"], user["email"])
    return {"access_token": token, "token_type": "bearer", "user": sanitize_user(user)}


@app.get("/api/auth/me")
def get_me(current_user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    return current_user


@app.patch("/api/auth/language")
def update_language(
    req: LanguageUpdateRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
    repo: SQLiteRepository = Depends(get_repository),
) -> dict[str, Any]:
    updated = repo.update_user_language(current_user["id"], req.preferred_language)
    if not updated:
        raise HTTPException(status_code=404, detail="User not found.")
    return sanitize_user(updated)


# ---------------- LOCATIONS & CROPS ---------------- #


@app.get("/api/locations/search")
async def search_locations(q: str = Query(..., min_length=2, max_length=100)) -> list[dict[str, Any]]:
    return await search_india_locations(q)


@app.get("/api/locations/detect")
async def detect_location(request: Request) -> dict[str, Any]:
    forwarded = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
    client_ip = forwarded or (request.client.host if request.client else None)
    detected = await detect_live_ip_location(client_ip)
    if not detected:
        raise HTTPException(status_code=503, detail="Unable to detect network location.")
    detected["agro_climatic_zone"] = classify_india_agro_zone(
        detected["latitude"], detected["longitude"], detected["name"]
    )
    return detected


@app.get("/api/locations/reverse")
async def reverse_location(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
) -> dict[str, Any]:
    name = await reverse_geocode(lat, lon)
    return {
        "name": name,
        "latitude": round(lat, 5),
        "longitude": round(lon, 5),
        "agro_climatic_zone": classify_india_agro_zone(lat, lon, name),
    }


@app.post("/api/translate/ui")
async def translate_ui_batch(req: TranslateBatchRequest) -> dict[str, Any]:
    translated = await translate_texts(req.texts, req.language)
    return {"language": req.language, "translations": translated}


@app.post("/api/translate/assessment")
async def translate_existing_assessment(payload: dict[str, Any]) -> dict[str, Any]:
    bundle = payload.get("assessment") or {}
    lang = payload.get("language", "en")
    return await translate_assessment_bundle(bundle, lang)


@app.get("/api/crops")
def get_crops() -> list[dict[str, Any]]:
    return list_crops()


@app.get("/api/ml/model-card")
def get_ml_model_card() -> dict[str, Any]:
    _, metrics = load_ml_bundle()
    return metrics


# ---------------- FARMS ---------------- #


@app.get("/api/farms")
def get_farms(
    current_user: dict[str, Any] = Depends(get_current_user),
    repo: SQLiteRepository = Depends(get_repository),
) -> list[dict[str, Any]]:
    return repo.list_farms(current_user["id"])


@app.post("/api/farms", status_code=status.HTTP_201_CREATED)
async def create_farm(
    req: FarmCreate,
    current_user: dict[str, Any] = Depends(get_current_user),
    repo: SQLiteRepository = Depends(get_repository),
) -> dict[str, Any]:
    data = req.model_dump()
    if not data.get("location_name"):
        data["location_name"] = await reverse_geocode(req.latitude, req.longitude)
    crop = get_crop_profile(req.crop_id, req.growth_stage)
    data["crop_id"] = crop["id"]
    data["growth_stage"] = crop["selected_stage"]
    if not data.get("variety"):
        data["variety"] = crop["varieties"][0]
    farm = repo.create_farm(current_user["id"], data)

    # Immediately evaluate registered farm so any active cold-stress/frost alert appears
    try:
        bundle = await _run_full_assessment(
            lat=farm["latitude"],
            lon=farm["longitude"],
            crop_id=farm["crop_id"],
            growth_stage=farm["growth_stage"],
            location_name=farm["location_name"],
        )
        risk = bundle["risk_assessment"]
        ml_pred = bundle["ml_prediction"]
        if risk["alert_required"]:
            repo.create_alert(
                current_user["id"],
                {
                    "farm_id": farm["id"],
                    "source_type": "farm",
                    "location_name": farm["location_name"],
                    "latitude": farm["latitude"],
                    "longitude": farm["longitude"],
                    "crop_id": farm["crop_id"],
                    "growth_stage": farm["growth_stage"],
                    "severity": risk["overall_risk_level"],
                    "title": f"{crop['name']} ({crop['selected_stage']}) — {farm['name']}",
                    "message": f"Overnight low {risk['forecast_tmin_c']}°C vs {crop['thresholds']['stress_c']}°C crop limit.",
                    "ml_probability": ml_pred["probability"],
                },
            )
    except Exception:
        pass

    return farm


@app.patch("/api/farms/{farm_id}")
def update_farm(
    farm_id: str,
    req: FarmUpdate,
    current_user: dict[str, Any] = Depends(get_current_user),
    repo: SQLiteRepository = Depends(get_repository),
) -> dict[str, Any]:
    updated = repo.update_farm(current_user["id"], farm_id, req.model_dump(exclude_unset=True))
    if not updated:
        raise HTTPException(status_code=404, detail="Farm not found.")
    return updated


@app.delete("/api/farms/{farm_id}")
def delete_farm(
    farm_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
    repo: SQLiteRepository = Depends(get_repository),
) -> dict[str, bool]:
    deleted = repo.delete_farm(current_user["id"], farm_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Farm not found.")
    return {"deleted": True}


# ---------------- LIVE INTELLIGENCE & RISK ASSESSMENT ---------------- #


async def _run_full_assessment(
    lat: float,
    lon: float,
    crop_id: str,
    growth_stage: str,
    location_name: str | None = None,
) -> dict[str, Any]:
    resolved_name = location_name or await reverse_geocode(lat, lon)
    climate = await fetch_open_meteo_climate(lat, lon)
    climate["agro_climatic_zone"] = classify_india_agro_zone(lat, lon, resolved_name)
    historical = await fetch_era5_nasa_historical_context(lat, lon)
    crop_profile = get_crop_profile(crop_id, growth_stage)
    soil = await fetch_soil_intelligence(
        lat,
        lon,
        climate["current"]["soil_temp_0cm"],
        climate["current"]["soil_temp_6cm"],
        climate["current"]["soil_moisture_m3"],
    )
    ml_result = predict_cold_stress_probability(climate["ml_features"])
    rules_risk = evaluate_scientific_risk(climate, crop_profile, soil, ml_result)

    return {
        "location": {
            "name": resolved_name,
            "latitude": round(lat, 5),
            "longitude": round(lon, 5),
        },
        "climate": climate,
        "historical_climate": historical,
        "crop": crop_profile,
        "soil": soil,
        "ml_prediction": ml_result,
        "risk_assessment": rules_risk,
    }


@app.get("/api/weather/live")
async def get_live_weather_only(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
) -> dict[str, Any]:
    location_name = await reverse_geocode(lat, lon)
    climate = await fetch_open_meteo_climate(lat, lon)
    climate["agro_climatic_zone"] = classify_india_agro_zone(lat, lon, location_name)
    return {
        "location": {"name": location_name, "latitude": round(lat, 5), "longitude": round(lon, 5)},
        "climate": climate,
    }


@app.post("/api/intelligence/assess")
async def assess_live_location(
    req: LiveAssessmentRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
    repo: SQLiteRepository = Depends(get_repository),
) -> dict[str, Any]:
    bundle = await _run_full_assessment(
        lat=req.latitude,
        lon=req.longitude,
        crop_id=req.crop_id,
        growth_stage=req.growth_stage,
        location_name=req.location_name,
    )

    risk = bundle["risk_assessment"]
    ml_pred = bundle["ml_prediction"]
    loc = bundle["location"]
    crop = bundle["crop"]

    valid_farm = repo.get_farm(current_user["id"], req.farm_id) if req.farm_id else None

    if req.save_history:
        repo.save_risk_assessment(
            current_user["id"],
            {
                "farm_id": valid_farm["id"] if valid_farm else None,
                "location_name": loc["name"],
                "latitude": loc["latitude"],
                "longitude": loc["longitude"],
                "crop_id": crop["id"],
                "growth_stage": crop["selected_stage"],
                "ml_probability": ml_pred["probability"],
                "overall_risk_level": risk["overall_risk_level"],
                "rules_frost_risk": risk["frost_rules_status"],
                "forecast_tmin_c": risk["forecast_tmin_c"],
                "current_temp_c": risk["current_temp_c"],
                "summary": {
                    "risk_score": risk["risk_score"],
                    "reasons": risk["reasons"],
                    "soil_temp_0cm": bundle["soil"]["soil_temp_0cm_c"],
                },
            },
        )

    # Cold-Stress & Frost Alerts are generated ONLY for registered farms or the user's live location
    if risk["alert_required"] and (valid_farm is not None or req.is_user_live_location):
        source_type = "farm" if valid_farm is not None else "live_location"
        title_place = valid_farm["name"] if valid_farm is not None else loc["name"].split(",")[0]
        repo.create_alert(
            current_user["id"],
            {
                "farm_id": valid_farm["id"] if valid_farm else None,
                "source_type": source_type,
                "location_name": loc["name"],
                "latitude": loc["latitude"],
                "longitude": loc["longitude"],
                "crop_id": crop["id"],
                "growth_stage": crop["selected_stage"],
                "severity": risk["overall_risk_level"],
                "title": f"{crop['name']} ({crop['selected_stage']}) — {title_place}",
                "message": f"Overnight low {risk['forecast_tmin_c']}°C vs {crop['thresholds']['stress_c']}°C crop limit.",
                "ml_probability": ml_pred["probability"],
            },
        )

    return await translate_assessment_bundle(bundle, req.language)


@app.get("/api/farms/overview")
async def get_farms_risk_overview(
    current_user: dict[str, Any] = Depends(get_current_user),
    repo: SQLiteRepository = Depends(get_repository),
) -> list[dict[str, Any]]:
    farms = repo.list_farms(current_user["id"])
    results = []
    for farm in farms:
        climate = await fetch_open_meteo_climate(farm["latitude"], farm["longitude"])
        crop_profile = get_crop_profile(farm["crop_id"], farm["growth_stage"])
        soil = await fetch_soil_intelligence(
            farm["latitude"],
            farm["longitude"],
            climate["current"]["soil_temp_0cm"],
            climate["current"]["soil_temp_6cm"],
            climate["current"]["soil_moisture_m3"],
        )
        ml_result = predict_cold_stress_probability(climate["ml_features"])
        rules_risk = evaluate_scientific_risk(climate, crop_profile, soil, ml_result)
        results.append(
            {
                "farm": farm,
                "current_weather": climate["current"],
                "tomorrow_forecast": climate["tomorrow_forecast"],
                "ml_prediction": ml_result,
                "risk_assessment": rules_risk,
            }
        )
    return results


# ---------------- HISTORY & ALERTS ---------------- #


@app.get("/api/risk-history")
def get_risk_history(
    limit: int = Query(default=25, ge=1, le=100),
    current_user: dict[str, Any] = Depends(get_current_user),
    repo: RiskHistoryRepository = Depends(get_repository),
) -> list[dict[str, Any]]:
    return repo.list_risk_history(current_user["id"], limit=limit)


@app.delete("/api/risk-history")
def clear_risk_history(
    current_user: dict[str, Any] = Depends(get_current_user),
    repo: RiskHistoryRepository = Depends(get_repository),
) -> dict[str, Any]:
    deleted = repo.clear_risk_history(current_user["id"])
    return {"cleared": True, "deleted_count": deleted}


@app.get("/api/alerts")
async def get_alerts(
    limit: int = Query(default=30, ge=1, le=100),
    language: LanguageCode = Query(default="en"),
    current_user: dict[str, Any] = Depends(get_current_user),
    repo: SQLiteRepository = Depends(get_repository),
) -> list[dict[str, Any]]:
    alerts = repo.list_alerts(current_user["id"], limit=limit)
    return await translate_alerts_list(alerts, language)


@app.patch("/api/alerts/{alert_id}")
def ack_alert(
    alert_id: str,
    req: AlertAckRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
    repo: SQLiteRepository = Depends(get_repository),
) -> dict[str, bool]:
    ok = repo.acknowledge_alert(current_user["id"], alert_id, req.acknowledged)
    if not ok:
        raise HTTPException(status_code=404, detail="Alert not found.")
    return {"acknowledged": req.acknowledged}


# ---------------- AI AGRICULTURAL ADVISOR ---------------- #


@app.post("/api/advisor/chat")
async def advisor_chat(
    req: AdvisorChatRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    bundle = await _run_full_assessment(
        lat=req.latitude,
        lon=req.longitude,
        crop_id=req.crop_id,
        growth_stage=req.growth_stage,
        location_name=req.location_name,
    )
    return await generate_advisor_response(
        question=req.question,
        language=req.language,
        location_name=bundle["location"]["name"],
        climate=bundle["climate"],
        crop_profile=bundle["crop"],
        soil=bundle["soil"],
        ml_result=bundle["ml_prediction"],
        rules_risk=bundle["risk_assessment"],
        history=[h.model_dump() for h in req.history],
    )


handler = Mangum(app)
