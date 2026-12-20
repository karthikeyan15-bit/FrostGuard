from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel

BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")


class Settings(BaseModel):
    app_env: str = os.getenv("APP_ENV", "development")
    jwt_secret: str = os.getenv("JWT_SECRET", "frostguard-dev-secret")
    jwt_algorithm: str = "HS256"
    jwt_expire_hours: int = 72
    google_client_id: str = os.getenv("GOOGLE_CLIENT_ID", "")
    google_client_secret: str = os.getenv("GOOGLE_CLIENT_SECRET", "")
    groq_api_key: str = os.getenv("GROQ_API_KEY", "")
    groq_model: str = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    database_path: str = str(
        Path("/tmp/frostguard.db")
        if os.getenv("AWS_LAMBDA_FUNCTION_NAME") and not os.getenv("DATABASE_PATH")
        else (
            (BACKEND_DIR / os.getenv("DATABASE_PATH", "frostguard.db")).resolve()
            if not Path(os.getenv("DATABASE_PATH", "frostguard.db")).is_absolute()
            else Path(os.getenv("DATABASE_PATH", "frostguard.db"))
        )
    )
    use_dynamodb: bool = os.getenv("USE_DYNAMODB", "false").lower() == "true"
    aws_region: str = os.getenv("AWS_REGION", "us-east-1")
    dynamodb_users_table: str = os.getenv("DYNAMODB_USERS_TABLE", "FrostGuardUsers")
    dynamodb_farms_table: str = os.getenv("DYNAMODB_FARMS_TABLE", "FrostGuardFarms")
    dynamodb_history_table: str = os.getenv("DYNAMODB_HISTORY_TABLE", "FrostGuardRiskHistory")
    dynamodb_alerts_table: str = os.getenv("DYNAMODB_ALERTS_TABLE", "FrostGuardAlerts")
    s3_bucket: str = os.getenv("S3_BUCKET", "")
    s3_ml_model_key: str = os.getenv("S3_ML_MODEL_KEY", "cold_stress_logreg.joblib")
    s3_ml_metrics_key: str = os.getenv("S3_ML_METRICS_KEY", "model_metrics.json")
    cognito_user_pool_id: str = os.getenv("COGNITO_USER_POOL_ID", "")
    cognito_client_id: str = os.getenv("COGNITO_CLIENT_ID", "")
    cognito_region: str = os.getenv("COGNITO_REGION", os.getenv("AWS_REGION", "us-east-1"))
    ml_model_path: Path = BACKEND_DIR / "app" / "ml_artifacts" / "cold_stress_logreg.joblib"
    ml_metrics_path: Path = BACKEND_DIR / "app" / "ml_artifacts" / "model_metrics.json"


@lru_cache
def get_settings() -> Settings:
    return Settings()
