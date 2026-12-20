# FrostGuard — All-India Crop Climate Intelligence & Frost Protection Platform

**FrostGuard** is an AI-powered agricultural climate intelligence and decision-support platform built for Indian farmers across all **36 States & Union Territories** and **15 official Indian Agro-Climatic Zones**.

Instead of showing raw temperature numbers alone, FrostGuard connects real-time hyperlocal weather, soil conditions, crop growth-stage sensitivity, a calibrated Machine Learning cold-stress model, scientific frost physics, and an interactive multilingual AI Advisor to deliver practical crop-protection guidance.

- **Live Web App (AWS Amplify):** https://frostguard.amplify.app
- **Source Repository:** https://github.com/karthikeyan15-bit/FrostGuard

---

## Core Intelligence Layers

1. **Climate Intelligence (`backend/app/services/climate.py`)**
   - Live weather & overnight hourly forecasts via **Open-Meteo** (`temperature_2m`, `relative_humidity_2m`, `dew_point_2m`, `wind_speed_10m`, `cloud_cover`, topsoil temperature & moisture).
   - Historical climate context via **Open-Meteo ERA5-Land** and **NASA POWER**.
   - Real-time GPS detection, pan-India district/village search, reverse geocoding, and interactive **Google Maps / Leaflet** field pinning.

2. **Crop Intelligence (`backend/app/services/crop.py`)**
   - **126 crop profiles** across Vegetables, Spices, Fruits, and Flowers (`GET /api/crops`).
   - Encodes growth-stage cold-stress and frost thresholds (`stress_c`, `critical_c`, `frost_c`), vulnerability explanations, and actionable field precautions.

3. **Soil Intelligence (`backend/app/services/soil.py`)**
   - Integrates **ISRIC SoilGrids v2.0** (`clay`, `sand`, `silt`, `phh2o`, `soc`) with regional baseline fallbacks and live topsoil moisture/temperature to evaluate nocturnal radiative cooling buffer capacity.

4. **Predictive Risk Intelligence (`backend/app/services/risk_ml.py` + `backend/app/services/risk_rules.py`)**
   - **ML Cold-Stress Classifier (`cold_stress_logreg.joblib`):** Scikit-learn `StandardScaler` + `LogisticRegression` trained on 10 years (`2016–2025`) of NASA POWER AG daily observations across 8 pan-India stations (Ludhiana, Agra, Shimla, Sikar, Indore, Nashik, Kolar, Darjeeling) predicting next-day $T_{\min} \le 12.0^\circ\text{C}$.
   - **Scientific Rules Engine (`risk_rules.py`):** Evaluates crop-stage thresholds (including sub-zero temperate thresholds) and radiative frost physics (calm wind, clear skies, narrow dew-point depression, dry topsoil).

5. **AI Agricultural Advisor (`backend/app/services/advisor.py`)**
   - Powered by **Strands Agents** + **Groq** (`llama-3.3-70b-versatile`) with a deterministic agronomic fallback.
   - Answers farmer questions grounded in live plot telemetry, soil conditions, ML probability, and practical remedies (`RemedyPanel.js`).

---

## Application Features

- **Home Overview (`HomePage.js`):** Explains how cold stress and radiative frost damage crops and walks through the FrostGuard workflow.
- **Live Map & Risk (`FrostGuardMap.js`):** Interactive Google Map / Leaflet pin placement, pan-India state/district search, live GPS lock, overnight temperature curve (`Recharts`), soil & climate cards, and stage-specific remedies.
- **My Farms (`FarmModal.js`):** Register and manage multiple farm plots with crop, variety, growth stage, irrigation type, and coordinates.
- **Alerts & Risk History:** View and acknowledge farm/live-location cold-stress alerts and review or clear historical risk assessments.
- **AI Advisor Chatbot (`AdvisorPanel.js`):** Context-aware conversational assistant with fresh-session controls and chat history clearing.
- **13 Indian Languages (`frontend/src/i18n.js`, `backend/app/services/translator.py`):**
  English (`en`), Hindi (`hi`), Kannada (`kn`), Tamil (`ta`), Telugu (`te`), Marathi (`mr`), Bengali (`bn`), Gujarati (`gu`), Punjabi (`pa`), Malayalam (`ml`), Odia (`or`), Assamese (`as`), and Urdu (`ur`).

---

## ML Model Performance (`ML_MODEL_CARD.md`)

Strict chronological split (no future leakage; day $t$ features predict day $t+1$ $T_{\min} \le 12.0^\circ\text{C}$, `C=5.0`, threshold `0.15`):

| Split | Period | Samples | Cold Events | ROC-AUC | Recall (@ 0.15) | Precision (@ 0.15) | Brier Score |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Train** | 2016–2021 | 17,520 | 3,285 (18.75%) | 0.9923 | 0.9756 | 0.7823 | 0.0271 |
| **Validation** | 2022–2023 | 5,840 | 1,092 (18.70%) | 0.9939 | 0.9734 | 0.8035 | 0.0245 |
| **Test** | 2024–2025 | 5,840 | 1,204 (20.62%) | 0.9932 | 0.9759 | 0.8322 | 0.0272 |

---

## Tech Stack & Cloud Architecture

| Layer | Local Development | AWS Production (`us-east-1`) |
| :--- | :--- | :--- |
| **Frontend** | React 18 + Vite 6 + Google Maps / Leaflet + Recharts | **AWS Amplify Gen 3** (`frontend/amplify.jsonc`) |
| **Backend API** | Python 3.13 + FastAPI + Uvicorn | **AWS Lambda Container (`Mangum`)** + **Amazon ECR** (`backend/Dockerfile`) |
| **Authentication** | PBKDF2 + JWT / Google OAuth2 | **Amazon Cognito** (`USER_PASSWORD_AUTH`) |
| **Database** | SQLite (`SQLiteRepository`) | **Amazon DynamoDB** (`FrostGuardUsers`, `FrostGuardFarms`, `FrostGuardRiskHistory`, `FrostGuardAlerts`) |
| **ML Artifacts** | Local `backend/app/ml_artifacts/` | **Amazon S3** (`cold_stress_logreg.joblib`, `model_metrics.json`) |

---

## Project Structure

```text
ForstGuard/
├── ARCHITECTURE.md
├── ML_MODEL_CARD.md
├── amplify.yml
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── train_ml_model.py
│   ├── .env.example
│   ├── app/
│   │   ├── main.py                # FastAPI routes + Mangum handler
│   │   ├── config.py              # Environment & AWS configuration
│   │   ├── auth.py                # JWT, Google OAuth2 & Cognito verification
│   │   ├── database.py            # SQLiteRepository & DynamoDBRepository (LSP/DIP)
│   │   ├── models.py              # Pydantic request/response schemas
│   │   ├── ml_artifacts/          # cold_stress_logreg.joblib & model_metrics.json
│   │   └── services/              # climate, crop, soil, risk_ml, risk_rules, advisor, translator
│   └── tests/
│       └── test_api.py
└── frontend/
    ├── amplify.jsonc              # Amplify Gen 3 build & SPA fallback config
    ├── package.json
    ├── vite.config.js
    ├── .env.example
    └── src/
        ├── App.js
        ├── api.js                 # Backend + Cognito API client
        ├── i18n.js                # 13-language translation hook
        ├── data/                  # India regions & UI translations
        └── components/            # AuthPage, HomePage, FrostGuardMap, FarmModal, RemedyPanel, AdvisorPanel
```

---

## Local Development Setup

### Prerequisites
- **Python 3.11+** (tested with Python 3.13)
- **Node.js 20+** (Vite 6)

### 1. Backend (FastAPI)

```bash
cd backend
python -m venv .venv

# Windows PowerShell
.\.venv\Scripts\Activate.ps1
# macOS / Linux
# source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env   # Add GROQ_API_KEY (optional; fallback advisor works without it)
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Run backend tests:

```bash
cd backend
pytest -v
```

*(Optional)* Retrain the pan-India ML model from NASA POWER data:

```bash
cd backend
python train_ml_model.py
```

### 2. Frontend (React + Vite)

```bash
cd frontend
npm install
cp .env.example .env   # Optional: set VITE_GOOGLE_MAPS_API_KEY
npm run dev -- --host 127.0.0.1 --port 5173
```

Open `http://127.0.0.1:5173` (Vite proxies `/api` requests to `http://127.0.0.1:8000`).

---

## Key API Endpoints

- `GET /api/health` — API health & ML model status
- `GET /api/auth/config`, `POST /api/auth/signup`, `POST /api/auth/login`, `POST /api/auth/google`, `GET /api/auth/me`, `PATCH /api/auth/language`
- `GET /api/locations/search`, `GET /api/locations/detect`, `GET /api/locations/reverse`
- `GET /api/crops`, `GET /api/ml/model-card`
- `GET/POST/PATCH/DELETE /api/farms` & `GET /api/farms/overview`
- `GET /api/weather/live`, `POST /api/intelligence/assess`
- `GET/DELETE /api/risk-history`
- `GET /api/alerts`, `PATCH /api/alerts/{alert_id}`
- `POST /api/advisor/chat`
- `POST /api/translate/ui`, `POST /api/translate/assessment`

---

## License

Built for agricultural climate resilience and crop protection across India.
