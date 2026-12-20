from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

import httpx
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token as google_id_token

from .config import get_settings
from .database import SQLiteRepository, get_repository

security = HTTPBearer(auto_error=False)
_JWKS_CLIENTS: dict[str, jwt.PyJWKClient] = {}


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 200_000).hex()
    return f"pbkdf2_sha256${salt}${digest}"


def verify_password(password: str, stored_hash: Optional[str]) -> bool:
    if not stored_hash or "$" not in stored_hash:
        return False
    try:
        algo, salt, expected = stored_hash.split("$", 2)
        if algo != "pbkdf2_sha256":
            return False
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 200_000).hex()
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


def create_access_token(user_id: str, email: str) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "email": email,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(hours=settings.jwt_expire_hours)).timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict[str, Any]:
    settings = get_settings()
    if settings.cognito_user_pool_id:
        try:
            header = jwt.get_unverified_header(token)
            if header.get("alg") == "RS256" and header.get("kid"):
                issuer = f"https://cognito-idp.{settings.cognito_region}.amazonaws.com/{settings.cognito_user_pool_id}"
                jwks_url = f"{issuer}/.well-known/jwks.json"
                jwk_client = _JWKS_CLIENTS.get(jwks_url)
                if jwk_client is None:
                    jwk_client = jwt.PyJWKClient(jwks_url)
                    _JWKS_CLIENTS[jwks_url] = jwk_client
                signing_key = jwk_client.get_signing_key_from_jwt(token)
                claims = jwt.decode(
                    token,
                    signing_key.key,
                    algorithms=["RS256"],
                    issuer=issuer,
                    options={"verify_aud": False},
                )
                if settings.cognito_client_id:
                    aud = claims.get("aud") or claims.get("client_id")
                    if aud and aud != settings.cognito_client_id:
                        raise jwt.InvalidAudienceError("Invalid Cognito client ID.")
                return {**claims, "_provider": "cognito"}
        except HTTPException:
            raise
        except jwt.ExpiredSignatureError as exc:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired. Please sign in again.") from exc
        except Exception as exc:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=f"Invalid Cognito token: {exc}") from exc

    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired. Please sign in again.") from exc
    except jwt.InvalidTokenError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication token.") from exc


def sanitize_user(user: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": user["id"],
        "name": user["name"],
        "email": user["email"],
        "district": user.get("district", "India"),
        "preferred_language": user.get("preferred_language", "en"),
        "auth_provider": user.get("auth_provider", "local"),
        "avatar_url": user.get("avatar_url"),
        "created_at": user["created_at"],
    }


async def verify_google_oauth_payload(
    credential: Optional[str] = None,
    access_token: Optional[str] = None,
    code: Optional[str] = None,
    redirect_uri: Optional[str] = None,
) -> dict[str, Any]:
    settings = get_settings()
    client_id = settings.google_client_id
    client_secret = settings.google_client_secret

    if not client_id:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google Sign-In is not configured. Please use email and password.",
        )

    if credential:
        try:
            idinfo = google_id_token.verify_oauth2_token(
                credential,
                google_requests.Request(),
                client_id,
            )
            return {
                "email": idinfo["email"],
                "name": idinfo.get("name") or idinfo["email"].split("@")[0],
                "avatar_url": idinfo.get("picture"),
            }
        except Exception as exc:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=f"Google ID token verification failed: {exc}") from exc

    if code:
        if not client_secret:
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Google OAuth client credentials are not configured.")
        async with httpx.AsyncClient(timeout=15) as client:
            token_resp = await client.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "code": code,
                    "client_id": client_id,
                    "client_secret": client_secret,
                    "redirect_uri": redirect_uri or "postmessage",
                    "grant_type": "authorization_code",
                },
            )
            if token_resp.status_code != 200:
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Failed to exchange Google authorization code.")
            access_token = token_resp.json().get("access_token")

    if access_token:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(
                "https://www.googleapis.com/oauth2/v3/userinfo",
                headers={"Authorization": f"Bearer {access_token}"},
            )
            if resp.status_code != 200:
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Google access token is invalid.")
            info = resp.json()
            return {
                "email": info["email"],
                "name": info.get("name") or info["email"].split("@")[0],
                "avatar_url": info.get("picture"),
            }

    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing Google credential, access_token, or code.")


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    repo: Any = Depends(get_repository),
) -> dict[str, Any]:
    if not credentials or not credentials.credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required.")
    payload = decode_access_token(credentials.credentials)

    if payload.get("_provider") == "cognito":
        email = (payload.get("email") or payload.get("username") or "").lower()
        sub = payload.get("sub") or email
        user = repo.get_user_by_email(email) if email else repo.get_user_by_id(sub)
        if not user and email:
            user = repo.create_user(
                name=payload.get("name") or email.split("@")[0],
                email=email,
                password_hash=None,
                district="India",
                auth_provider="cognito",
            )
        if not user:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Cognito user account not provisioned.")
        return sanitize_user(user)

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Malformed authentication token.")
    user = repo.get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User account not found.")
    return sanitize_user(user)
