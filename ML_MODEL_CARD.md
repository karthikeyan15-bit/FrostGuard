# FrostGuard ML Model Card — Pan-India Next-Day Cold-Stress Classifier

## Model Overview
- **Model Type**: `StandardScaler` + `LogisticRegression` (`scikit-learn`, `C=5.0`, calibrated decision threshold `0.15`)
- **Coverage**: Pan-India Agro-Climatic Zones (8 representative stations across North, West, Central, South, East, and Himalayan India)
- **Prediction Target**: Probability of next-day 2m minimum air temperature at or below `12.0°C` ($T_{\min,\text{next}} \le 12.0^\circ\text{C}$)
- **Artifact**: `backend/app/ml_artifacts/cold_stress_logreg.joblib`
- **Training Data**: NASA POWER AG Daily Weather Observations (`2016-01-01` to `2025-12-31`):
  - Ludhiana, Punjab (`30.9010°N, 75.8573°E`)
  - Agra, Uttar Pradesh (`27.1767°N, 78.0081°E`)
  - Shimla, Himachal Pradesh (`31.1048°N, 77.1734°E`)
  - Sikar, Rajasthan (`27.6094°N, 75.1398°E`)
  - Indore, Madhya Pradesh (`22.7196°N, 75.8577°E`)
  - Nashik, Maharashtra (`19.9975°N, 73.7898°E`)
  - Kolar, Karnataka (`13.1367°N, 78.1292°E`)
  - Darjeeling, West Bengal (`27.0410°N, 88.2663°E`)

## Temporal Split & Measured Performance
No future leakage: features on day $t$ predict day $t+1$ minimum temperature.

| Split | Period | Samples | Cold Events ($T_{\min} \le 12^\circ\text{C}$) | ROC-AUC | Recall (@ 0.15) | Precision (@ 0.15) | Brier Score |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Train** | 2016–2021 | 17,520 | 3,285 (18.75%) | 0.9923 | 0.9756 | 0.7823 | 0.0271 |
| **Validation** | 2022–2023 | 5,840 | 1,092 (18.70%) | 0.9939 | 0.9734 | 0.8035 | 0.0245 |
| **Test** | 2024–2025 | 5,840 | 1,204 (20.62%) | 0.9932 | 0.9759 | 0.8322 | 0.0272 |

## Scope & Scientific Separation from Frost Rules
- **What this model predicts**: The probability of a meteorological cold-weather event ($T_{\min} \le 12.0^\circ\text{C}$), NOT direct biological crop loss.
- **Frost Rules Engine**: Crop-stage physiological thresholds (including sub-zero thresholds for temperate crops like Apple and Wheat) and radiative frost physics (clear sky, calm wind, dew-point depression, dry topsoil) are evaluated separately in `backend/app/services/risk_rules.py`.
