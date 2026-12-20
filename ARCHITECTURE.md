# FrostGuard Architecture

FrostGuard is an AI-powered crop protection and agricultural decision-support platform designed for Indian farmers. It supports both **local full-stack execution** (FastAPI + SQLite + Vite/React) and **serverless AWS deployment** (Amplify + API Gateway/Lambda + Cognito + DynamoDB + S3).

## Five Intelligence Layers

1. **Climate Intelligence (`backend/app/services/climate.py`)**
   - **Live & Forecast**: Open-Meteo Forecast API (`temperature_2m`, `relative_humidity_2m`, `dew_point_2m`, `wind_speed_10m`, `cloud_cover`, `soil_temperature_0cm/6cm`, `soil_moisture_0_to_1cm`).
   - **Historical Baselines**: Open-Meteo ERA5-Land Archive + NASA POWER AG Daily API.
   - **Real-Time Location**: Driven dynamically by browser Geolocation (`getCurrentPosition` / `watchPosition`) and interactive Google Map / Leaflet pin selection.

2. **Crop Intelligence (`backend/app/services/crop.py`)**
   - Scientific crop profiles for Tomato, Potato, Wheat, Grape, Banana, Chilli/Capsicum, Onion, and Coffee.
   - Encodes variety options, growth-stage critical cold-stress thresholds (`stress_c`, `critical_c`, `frost_c`), physiological mechanism explanations, and ICAR/IIHR/FAO precautions in **English** and **Kannada (ಕನ್ನಡ)**.

3. **Soil Intelligence (`backend/app/services/soil.py`)**
   - Queries ISRIC SoilGrids v2.0 (`clay`, `sand`, `silt`, `phh2o`, `soc`) with regional Deccan baseline fallback, paired with live Open-Meteo topsoil temperature and moisture to evaluate nocturnal radiative cooling buffer capacity.

4. **Predictive Risk Intelligence (`risk_ml.py` + `risk_rules.py`)**
   - **ML Model (`cold_stress_logreg.joblib`)**: Scikit-learn `StandardScaler + LogisticRegression` trained on 2016–2025 Karnataka NASA POWER observations predicting next-day $T_{\min} \le 12^\circ\text{C}$.
   - **Scientific Rules Engine**: Independent physics-based evaluation for crop-stage cold thresholds and radiative frost risk (calm wind, clear sky, narrow dew-point spread, dry topsoil).

5. **AI Agricultural Advisor (`backend/app/services/advisor.py`)**
   - Orchestrated using **Strands Agents** (`strands-agents`) + **Groq** (`llama-3.3-70b-versatile`) with a deterministic agronomic fallback.
   - Answers farmer questions grounded in live telemetry, soil conditions, ML probability, and scientific citations in **English** or **Kannada**.

## Local Development vs. AWS Production Mapping

| Component | Local Development | AWS Production Target |
| :--- | :--- | :--- |
| Frontend | Vite + React (`frontend/`) | AWS Amplify Hosting |
| Backend API | FastAPI + Uvicorn (`backend/app/main.py`) | AWS Lambda (`Mangum(app)`) + API Gateway |
| Auth | JWT + PBKDF2 + Google OAuth2 | Amazon Cognito + Google Identity Federation |
| Database | SQLite (`SQLiteRepository`) | Amazon DynamoDB (`Users`, `Farms`, `RiskAssessments`, `Alerts`) |
| ML Artifacts | Local `app/ml_artifacts/` | Amazon S3 bucket |
