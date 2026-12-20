from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, EmailStr, Field

LanguageCode = Literal["en", "hi", "kn", "ta", "te", "mr", "bn", "gu", "pa", "ml", "or", "as", "ur"]


class SignupRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)
    district: str = "Maharashtra"
    preferred_language: LanguageCode = "en"


class LanguageUpdateRequest(BaseModel):
    preferred_language: LanguageCode


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1)


class GoogleAuthRequest(BaseModel):
    credential: Optional[str] = None
    access_token: Optional[str] = None
    code: Optional[str] = None
    redirect_uri: Optional[str] = None


class UserOut(BaseModel):
    id: str
    name: str
    email: str
    district: str = "Maharashtra"
    preferred_language: LanguageCode = "en"
    auth_provider: str = "local"
    avatar_url: Optional[str] = None
    created_at: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class FarmCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    location_name: str = Field(..., min_length=2, max_length=160)
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    area_acres: float = Field(default=2.5, gt=0, le=50000)
    crop_id: str = Field(..., min_length=2, max_length=50)
    variety: Optional[str] = None
    growth_stage: str = Field(..., min_length=2, max_length=60)
    irrigation_type: str = "Drip"


class FarmUpdate(BaseModel):
    name: Optional[str] = None
    location_name: Optional[str] = None
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)
    area_acres: Optional[float] = Field(default=None, gt=0, le=50000)
    crop_id: Optional[str] = None
    variety: Optional[str] = None
    growth_stage: Optional[str] = None
    irrigation_type: Optional[str] = None


class FarmOut(BaseModel):
    id: str
    user_id: str
    name: str
    location_name: str
    latitude: float
    longitude: float
    area_acres: float
    crop_id: str
    variety: str
    growth_stage: str
    irrigation_type: str
    created_at: str


class LiveAssessmentRequest(BaseModel):
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    crop_id: str = "tomato"
    variety: Optional[str] = None
    growth_stage: str = "Flowering"
    location_name: Optional[str] = None
    farm_id: Optional[str] = None
    is_user_live_location: bool = False
    language: LanguageCode = "en"
    save_history: bool = True


class TranslateBatchRequest(BaseModel):
    texts: list[str] = Field(..., min_length=1, max_length=500)
    language: LanguageCode = "en"


class AdvisorMessage(BaseModel):
    role: str
    content: str


class AdvisorChatRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=2000)
    latitude: float = Field(default=20.5937, ge=-90, le=90)
    longitude: float = Field(default=78.9629, ge=-180, le=180)
    location_name: Optional[str] = None
    crop_id: str = "tomato"
    growth_stage: str = "Flowering"
    farm_id: Optional[str] = None
    language: LanguageCode = "en"
    history: list[AdvisorMessage] = Field(default_factory=list)


class AlertAckRequest(BaseModel):
    acknowledged: bool = True
