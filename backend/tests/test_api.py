from __future__ import annotations

import os
import tempfile

import pytest
from fastapi.testclient import TestClient

_tmp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp_db.close()
os.environ["DATABASE_PATH"] = _tmp_db.name

from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_health_crops_and_all_india_search(client: TestClient):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"

    crops_res = client.get("/api/crops")
    assert crops_res.status_code == 200
    crop_ids = [c["id"] for c in crops_res.json()]
    for expected in ["tomato", "potato", "wheat", "mustard", "apple", "grape"]:
        assert expected in crop_ids

    loc_res = client.get("/api/locations/search", params={"q": "Nashik"})
    assert loc_res.status_code == 200
    assert len(loc_res.json()) >= 1

    ben_res = client.get("/api/locations/search", params={"q": "ben"})
    assert ben_res.status_code == 200
    assert len(ben_res.json()) >= 1

    rev_res = client.get("/api/locations/reverse", params={"lat": 19.9975, "lon": 73.7898})
    assert rev_res.status_code == 200
    assert "agro_climatic_zone" in rev_res.json()


def test_signup_login_farm_and_live_assessment(client: TestClient):
    su = client.post(
        "/api/auth/signup",
        json={
            "name": "Aarav Sharma",
            "email": "aarav.sharma@frostguard.in",
            "password": "Password123!",
            "district": "Ludhiana, Punjab",
        },
    )
    assert su.status_code == 200
    token = su.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    li = client.post(
        "/api/auth/login",
        json={"email": "aarav.sharma@frostguard.in", "password": "Password123!"},
    )
    assert li.status_code == 200

    farm_res = client.post(
        "/api/farms",
        headers=headers,
        json={
            "name": "Ludhiana Wheat Plot",
            "location_name": "Ludhiana, Punjab",
            "latitude": 30.9010,
            "longitude": 75.8573,
            "area_acres": 4.0,
            "crop_id": "wheat",
            "growth_stage": "Booting",
            "irrigation_type": "Surface",
        },
    )
    assert farm_res.status_code == 201
    farm_id = farm_res.json()["id"]

    assess_res = client.post(
        "/api/intelligence/assess",
        headers=headers,
        json={
            "latitude": 30.9010,
            "longitude": 75.8573,
            "crop_id": "wheat",
            "growth_stage": "Booting",
            "farm_id": farm_id,
            "save_history": True,
        },
    )
    assert assess_res.status_code == 200
    body = assess_res.json()
    assert "climate" in body
    assert "agro_climatic_zone" in body["climate"]
    assert "soil" in body
    assert "ml_prediction" in body
    assert "risk_assessment" in body
    assert "remedy_plan" in body["risk_assessment"]
    assert len(body["risk_assessment"]["remedy_plan"]["remedies"]) >= 1
    assert 0.0 <= body["ml_prediction"]["probability"] <= 1.0

    hist = client.get("/api/risk-history", headers=headers)
    assert hist.status_code == 200
    assert len(hist.json()) >= 1

    # Map browsing (not live location, not registered farm) must NOT generate alerts
    alerts_before = client.get("/api/alerts", headers=headers).json()
    browse_res = client.post(
        "/api/intelligence/assess",
        headers=headers,
        json={
            "latitude": 34.1526,
            "longitude": 77.5771,
            "crop_id": "tomato",
            "growth_stage": "Flowering",
            "is_user_live_location": False,
            "save_history": False,
        },
    )
    assert browse_res.status_code == 200
    alerts_after_browse = client.get("/api/alerts", headers=headers).json()
    assert len(alerts_after_browse) == len(alerts_before)

    # User's live location with cold risk DOES generate a live_location alert
    live_res = client.post(
        "/api/intelligence/assess",
        headers=headers,
        json={
            "latitude": 34.1526,
            "longitude": 77.5771,
            "crop_id": "tomato",
            "growth_stage": "Flowering",
            "location_name": "Leh, Ladakh",
            "is_user_live_location": True,
            "save_history": False,
        },
    )
    assert live_res.status_code == 200
    alerts_after_live = client.get("/api/alerts", headers=headers).json()
    if live_res.json()["risk_assessment"]["alert_required"]:
        assert any(a.get("source_type") == "live_location" for a in alerts_after_live)

    adv = client.post(
        "/api/advisor/chat",
        headers=headers,
        json={
            "question": "Should I irrigate my wheat crop this evening to protect against cold stress?",
            "latitude": 30.9010,
            "longitude": 75.8573,
            "crop_id": "wheat",
            "growth_stage": "Booting",
            "farm_id": farm_id,
            "history": [],
        },
    )
    assert adv.status_code == 200
    assert len(adv.json()["answer"]) > 40

    # Multi-language AI Advisor check (Hindi & Tamil)
    adv_hi = client.post(
        "/api/advisor/chat",
        headers=headers,
        json={
            "question": "क्या मुझे आज शाम सिंचाई करनी चाहिए?",
            "latitude": 30.9010,
            "longitude": 75.8573,
            "crop_id": "wheat",
            "growth_stage": "Booting",
            "farm_id": farm_id,
            "language": "hi",
            "history": [],
        },
    )
    assert adv_hi.status_code == 200
    assert len(adv_hi.json()["answer"]) > 20

    lang_res = client.patch("/api/auth/language", headers=headers, json={"preferred_language": "ta"})
    assert lang_res.status_code == 200
    assert lang_res.json()["preferred_language"] == "ta"

    # Full UI batch translation check (>150 items passing schema limit with cached UI keys)
    ui_batch = (["Home", "Register Farm"] * 98)[:195]
    ui_res = client.post(
        "/api/translate/ui",
        json={
            "language": "hi",
            "texts": ui_batch,
        },
    )
    assert ui_res.status_code == 200
    ui_translations = ui_res.json()["translations"]
    assert isinstance(ui_translations, list) and len(ui_translations) == len(ui_batch)

    # Live assessment in Hindi + existing assessment translation + alerts translation
    assess_hi = client.post(
        "/api/intelligence/assess",
        headers=headers,
        json={
            "latitude": 30.9010,
            "longitude": 75.8573,
            "crop_id": "wheat",
            "growth_stage": "Booting",
            "farm_id": farm_id,
            "save_history": False,
            "language": "hi",
        },
    )
    assert assess_hi.status_code == 200
    hi_body = assess_hi.json()
    assert len(hi_body["risk_assessment"]["reasons"]) >= 1

    tr_assess_res = client.post(
        "/api/translate/assessment",
        json={"assessment": body, "language": "hi"},
    )
    assert tr_assess_res.status_code == 200
    assert "remedy_plan" in tr_assess_res.json()["risk_assessment"]

    alerts_hi = client.get("/api/alerts", headers=headers, params={"language": "hi"})
    assert alerts_hi.status_code == 200

    # Clear risk history endpoint
    clr_res = client.delete("/api/risk-history", headers=headers)
    assert clr_res.status_code == 200
    assert clr_res.json()["cleared"] is True
    assert client.get("/api/risk-history", headers=headers).json() == []
