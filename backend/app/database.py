from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Iterator, Optional, Protocol

from .config import get_settings


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class RiskHistoryRepository(Protocol):
    """Segregated repository contract for risk history management (ISP / DIP)."""

    def list_risk_history(self, user_id: str, limit: int = 25) -> list[dict[str, Any]]: ...
    def clear_risk_history(self, user_id: str) -> int: ...


class SQLiteRepository:
    """
    Local SQLite repository mirroring the AWS DynamoDB FrostGuard schema:
    - Users (PK: id, GSI: email)
    - Farms (PK: user_id, SK: id)
    - RiskAssessments (PK: user_id, SK: assessed_at#id)
    - Alerts (PK: user_id, SK: created_at#id)
    """

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        self._init_schema()

    @contextmanager
    def _conn(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._conn() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    password_hash TEXT,
                    district TEXT NOT NULL DEFAULT 'India',
                    preferred_language TEXT NOT NULL DEFAULT 'en',
                    phone_number TEXT,
                    sms_alerts_enabled INTEGER NOT NULL DEFAULT 1,
                    email_alerts_enabled INTEGER NOT NULL DEFAULT 1,
                    auth_provider TEXT NOT NULL DEFAULT 'local',
                    avatar_url TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS farms (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    location_name TEXT NOT NULL,
                    latitude REAL NOT NULL,
                    longitude REAL NOT NULL,
                    area_acres REAL NOT NULL DEFAULT 2.5,
                    crop_id TEXT NOT NULL,
                    variety TEXT NOT NULL,
                    growth_stage TEXT NOT NULL,
                    irrigation_type TEXT NOT NULL DEFAULT 'Drip',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS risk_assessments (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    farm_id TEXT,
                    location_name TEXT NOT NULL,
                    latitude REAL NOT NULL,
                    longitude REAL NOT NULL,
                    crop_id TEXT NOT NULL,
                    growth_stage TEXT NOT NULL,
                    ml_probability REAL NOT NULL,
                    overall_risk_level TEXT NOT NULL,
                    rules_frost_risk TEXT NOT NULL,
                    forecast_tmin_c REAL NOT NULL,
                    current_temp_c REAL NOT NULL,
                    summary_json TEXT NOT NULL,
                    assessed_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS alerts (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    farm_id TEXT,
                    source_type TEXT NOT NULL DEFAULT 'legacy',
                    location_name TEXT NOT NULL,
                    latitude REAL NOT NULL,
                    longitude REAL NOT NULL,
                    crop_id TEXT NOT NULL,
                    growth_stage TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    title TEXT NOT NULL,
                    message TEXT NOT NULL,
                    ml_probability REAL NOT NULL,
                    acknowledged INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS alert_deliveries (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    alert_id TEXT,
                    channel TEXT NOT NULL,
                    recipient TEXT NOT NULL,
                    subject TEXT NOT NULL,
                    body TEXT NOT NULL,
                    status TEXT NOT NULL,
                    provider_detail TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                );
                """
            )
            cols = {r["name"] for r in conn.execute("PRAGMA table_info(alerts)").fetchall()}
            if "source_type" not in cols:
                conn.execute("ALTER TABLE alerts ADD COLUMN source_type TEXT NOT NULL DEFAULT 'legacy'")
            u_cols = {r["name"] for r in conn.execute("PRAGMA table_info(users)").fetchall()}
            if "preferred_language" not in u_cols:
                conn.execute("ALTER TABLE users ADD COLUMN preferred_language TEXT NOT NULL DEFAULT 'en'")
            if "phone_number" not in u_cols:
                conn.execute("ALTER TABLE users ADD COLUMN phone_number TEXT")
            if "sms_alerts_enabled" not in u_cols:
                conn.execute("ALTER TABLE users ADD COLUMN sms_alerts_enabled INTEGER NOT NULL DEFAULT 1")
            if "email_alerts_enabled" not in u_cols:
                conn.execute("ALTER TABLE users ADD COLUMN email_alerts_enabled INTEGER NOT NULL DEFAULT 1")

    # --- Users ---
    def get_user_by_email(self, email: str) -> Optional[dict[str, Any]]:
        with self._conn() as conn:
            row = conn.execute("SELECT * FROM users WHERE LOWER(email) = LOWER(?)", (email,)).fetchone()
            return dict(row) if row else None

    def get_user_by_id(self, user_id: str) -> Optional[dict[str, Any]]:
        with self._conn() as conn:
            row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
            return dict(row) if row else None

    def create_user(
        self,
        name: str,
        email: str,
        password_hash: Optional[str],
        district: str = "India",
        preferred_language: str = "en",
        auth_provider: str = "local",
        avatar_url: Optional[str] = None,
    ) -> dict[str, Any]:
        user_id = f"usr_{uuid.uuid4().hex[:12]}"
        created_at = utc_now_iso()
        with self._conn() as conn:
            conn.execute(
                """
                INSERT INTO users (id, name, email, password_hash, district, preferred_language, auth_provider, avatar_url, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (user_id, name, email.lower(), password_hash, district, preferred_language, auth_provider, avatar_url, created_at),
            )
        return self.get_user_by_id(user_id)  # type: ignore

    def update_user_language(self, user_id: str, lang: str) -> Optional[dict[str, Any]]:
        with self._conn() as conn:
            conn.execute("UPDATE users SET preferred_language = ? WHERE id = ?", (lang, user_id))
        return self.get_user_by_id(user_id)

    # --- Farms ---
    def list_farms(self, user_id: str) -> list[dict[str, Any]]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM farms WHERE user_id = ? ORDER BY created_at ASC",
                (user_id,),
            ).fetchall()
            return [dict(r) for r in rows]

    def get_farm(self, user_id: str, farm_id: str) -> Optional[dict[str, Any]]:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT * FROM farms WHERE id = ? AND user_id = ?",
                (farm_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_farm(self, user_id: str, data: dict[str, Any]) -> dict[str, Any]:
        farm_id = f"frm_{uuid.uuid4().hex[:10]}"
        created_at = utc_now_iso()
        with self._conn() as conn:
            conn.execute(
                """
                INSERT INTO farms (id, user_id, name, location_name, latitude, longitude, area_acres, crop_id, variety, growth_stage, irrigation_type, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    farm_id,
                    user_id,
                    data["name"],
                    data["location_name"],
                    float(data["latitude"]),
                    float(data["longitude"]),
                    float(data.get("area_acres", 2.5)),
                    data["crop_id"],
                    data.get("variety") or "Standard Local",
                    data["growth_stage"],
                    data.get("irrigation_type", "Drip"),
                    created_at,
                ),
            )
        return self.get_farm(user_id, farm_id)  # type: ignore

    def update_farm(self, user_id: str, farm_id: str, updates: dict[str, Any]) -> Optional[dict[str, Any]]:
        existing = self.get_farm(user_id, farm_id)
        if not existing:
            return None
        allowed = {"name", "location_name", "latitude", "longitude", "area_acres", "crop_id", "variety", "growth_stage", "irrigation_type"}
        fields = {k: v for k, v in updates.items() if k in allowed and v is not None}
        if not fields:
            return existing
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        values = list(fields.values()) + [farm_id, user_id]
        with self._conn() as conn:
            conn.execute(f"UPDATE farms SET {set_clause} WHERE id = ? AND user_id = ?", values)
        return self.get_farm(user_id, farm_id)

    def delete_farm(self, user_id: str, farm_id: str) -> bool:
        with self._conn() as conn:
            cur = conn.execute("DELETE FROM farms WHERE id = ? AND user_id = ?", (farm_id, user_id))
            return cur.rowcount > 0

    # --- Risk History ---
    def save_risk_assessment(self, user_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        rec_id = f"rsk_{uuid.uuid4().hex[:10]}"
        assessed_at = utc_now_iso()
        with self._conn() as conn:
            conn.execute(
                """
                INSERT INTO risk_assessments (
                    id, user_id, farm_id, location_name, latitude, longitude, crop_id, growth_stage,
                    ml_probability, overall_risk_level, rules_frost_risk, forecast_tmin_c, current_temp_c,
                    summary_json, assessed_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    rec_id,
                    user_id,
                    payload.get("farm_id"),
                    payload["location_name"],
                    float(payload["latitude"]),
                    float(payload["longitude"]),
                    payload["crop_id"],
                    payload["growth_stage"],
                    float(payload["ml_probability"]),
                    payload["overall_risk_level"],
                    payload["rules_frost_risk"],
                    float(payload["forecast_tmin_c"]),
                    float(payload["current_temp_c"]),
                    json.dumps(payload.get("summary", {})),
                    assessed_at,
                ),
            )
        return {
            "id": rec_id,
            "user_id": user_id,
            "assessed_at": assessed_at,
            **payload,
        }

    def list_risk_history(self, user_id: str, limit: int = 25) -> list[dict[str, Any]]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM risk_assessments WHERE user_id = ? ORDER BY assessed_at DESC LIMIT ?",
                (user_id, limit),
            ).fetchall()
            result = []
            for r in rows:
                d = dict(r)
                try:
                    d["summary"] = json.loads(d.pop("summary_json", "{}"))
                except Exception:
                    d["summary"] = {}
                result.append(d)
            return result

    def clear_risk_history(self, user_id: str) -> int:
        with self._conn() as conn:
            cur = conn.execute("DELETE FROM risk_assessments WHERE user_id = ?", (user_id,))
            return int(cur.rowcount or 0)

    # --- Alerts ---
    def create_alert(self, user_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        alert_id = f"alt_{uuid.uuid4().hex[:10]}"
        created_at = utc_now_iso()
        source_type = payload.get("source_type") or ("farm" if payload.get("farm_id") else "live_location")
        with self._conn() as conn:
            # Update existing unacknowledged alert for the same registered farm or live location instead of duplicating
            if payload.get("farm_id"):
                existing = conn.execute(
                    """
                    SELECT id FROM alerts
                    WHERE user_id = ? AND farm_id = ? AND crop_id = ? AND severity = ? AND acknowledged = 0
                    LIMIT 1
                    """,
                    (user_id, payload["farm_id"], payload["crop_id"], payload["severity"]),
                ).fetchone()
            else:
                existing = conn.execute(
                    """
                    SELECT id FROM alerts
                    WHERE user_id = ? AND farm_id IS NULL AND source_type = 'live_location'
                      AND location_name = ? AND crop_id = ? AND severity = ? AND acknowledged = 0
                    LIMIT 1
                    """,
                    (user_id, payload["location_name"], payload["crop_id"], payload["severity"]),
                ).fetchone()

            if existing:
                conn.execute(
                    """
                    UPDATE alerts
                    SET title = ?, message = ?, ml_probability = ?, created_at = ?
                    WHERE id = ?
                    """,
                    (payload["title"], payload["message"], float(payload["ml_probability"]), created_at, existing["id"]),
                )
                return {
                    "id": existing["id"],
                    "user_id": user_id,
                    "source_type": source_type,
                    "acknowledged": False,
                    "created_at": created_at,
                    **payload,
                }

            conn.execute(
                """
                INSERT INTO alerts (
                    id, user_id, farm_id, source_type, location_name, latitude, longitude, crop_id, growth_stage,
                    severity, title, message, ml_probability, acknowledged, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?)
                """,
                (
                    alert_id,
                    user_id,
                    payload.get("farm_id"),
                    source_type,
                    payload["location_name"],
                    float(payload["latitude"]),
                    float(payload["longitude"]),
                    payload["crop_id"],
                    payload["growth_stage"],
                    payload["severity"],
                    payload["title"],
                    payload["message"],
                    float(payload["ml_probability"]),
                    created_at,
                ),
            )
        return {
            "id": alert_id,
            "user_id": user_id,
            "source_type": source_type,
            "acknowledged": False,
            "created_at": created_at,
            **payload,
        }

    def list_alerts(self, user_id: str, limit: int = 30) -> list[dict[str, Any]]:
        with self._conn() as conn:
            rows = conn.execute(
                """
                SELECT * FROM alerts
                WHERE user_id = ? AND (farm_id IS NOT NULL OR source_type = 'live_location')
                ORDER BY created_at DESC LIMIT ?
                """,
                (user_id, limit),
            ).fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["acknowledged"] = bool(d["acknowledged"])
                out.append(d)
            return out

    def acknowledge_alert(self, user_id: str, alert_id: str, ack: bool = True) -> bool:
        with self._conn() as conn:
            cur = conn.execute(
                "UPDATE alerts SET acknowledged = ? WHERE id = ? AND user_id = ?",
                (1 if ack else 0, alert_id, user_id),
            )
            return cur.rowcount > 0


_repo_instance: Optional[Any] = None


def _to_ddb(val: Any) -> Any:
    if isinstance(val, float):
        return Decimal(str(val))
    if isinstance(val, dict):
        return {k: _to_ddb(v) for k, v in val.items() if v is not None}
    if isinstance(val, list):
        return [_to_ddb(v) for v in val]
    return val


def _from_ddb(val: Any) -> Any:
    if isinstance(val, Decimal):
        return int(val) if val % 1 == 0 else float(val)
    if isinstance(val, dict):
        return {k: _from_ddb(v) for k, v in val.items()}
    if isinstance(val, list):
        return [_from_ddb(v) for v in val]
    return val


class DynamoDBRepository:
    """
    AWS DynamoDB repository honoring the exact same contract as SQLiteRepository (LSP / DIP).
    Adapts cleanly to whatever sort key name was created in AWS Console (e.g. farm_id or id).
    """

    def __init__(self, settings: Any) -> None:
        import boto3  # type: ignore

        self._ddb = boto3.resource("dynamodb", region_name=settings.aws_region)
        self._users = self._ddb.Table(settings.dynamodb_users_table)
        self._farms = self._ddb.Table(settings.dynamodb_farms_table)
        self._history = self._ddb.Table(settings.dynamodb_history_table)
        self._alerts = self._ddb.Table(settings.dynamodb_alerts_table)
        self._sk_cache: dict[str, Optional[str]] = {}

    def _sort_key_name(self, table: Any, fallback: Optional[str]) -> Optional[str]:
        name = table.table_name
        if name in self._sk_cache:
            return self._sk_cache[name]
        try:
            for ks in table.key_schema:
                if ks.get("KeyType") == "RANGE":
                    self._sk_cache[name] = ks["AttributeName"]
                    return ks["AttributeName"]
        except Exception:
            pass
        self._sk_cache[name] = fallback
        return fallback

    def _hash_key_name(self, table: Any, fallback: str) -> str:
        try:
            for ks in table.key_schema:
                if ks.get("KeyType") == "HASH":
                    return ks["AttributeName"]
        except Exception:
            pass
        return fallback

    # --- Users ---
    def get_user_by_email(self, email: str) -> Optional[dict[str, Any]]:
        from boto3.dynamodb.conditions import Attr  # type: ignore

        resp = self._users.scan(FilterExpression=Attr("email").eq(email.lower()))
        items = resp.get("Items", [])
        return _from_ddb(items[0]) if items else None

    def get_user_by_id(self, user_id: str) -> Optional[dict[str, Any]]:
        hk = self._hash_key_name(self._users, "id")
        resp = self._users.get_item(Key={hk: user_id})
        item = resp.get("Item")
        return _from_ddb(item) if item else None

    def create_user(
        self,
        name: str,
        email: str,
        password_hash: Optional[str],
        district: str = "India",
        preferred_language: str = "en",
        auth_provider: str = "local",
        avatar_url: Optional[str] = None,
    ) -> dict[str, Any]:
        user_id = f"usr_{uuid.uuid4().hex[:12]}"
        hk = self._hash_key_name(self._users, "id")
        item = {
            hk: user_id,
            "id": user_id,
            "user_id": user_id,
            "name": name,
            "email": email.lower(),
            "password_hash": password_hash,
            "district": district,
            "preferred_language": preferred_language,
            "auth_provider": auth_provider,
            "avatar_url": avatar_url,
            "created_at": utc_now_iso(),
        }
        self._users.put_item(Item=_to_ddb(item))
        return item

    def update_user_language(self, user_id: str, lang: str) -> Optional[dict[str, Any]]:
        hk = self._hash_key_name(self._users, "id")
        self._users.update_item(
            Key={hk: user_id},
            UpdateExpression="SET preferred_language = :l",
            ExpressionAttributeValues={":l": lang},
        )
        return self.get_user_by_id(user_id)

    # --- Farms ---
    def list_farms(self, user_id: str) -> list[dict[str, Any]]:
        from boto3.dynamodb.conditions import Key  # type: ignore

        resp = self._farms.query(KeyConditionExpression=Key("user_id").eq(user_id))
        items = [_from_ddb(i) for i in resp.get("Items", [])]
        for it in items:
            if "id" not in it and "farm_id" in it:
                it["id"] = it["farm_id"]
        items.sort(key=lambda x: x.get("created_at", ""))
        return items

    def get_farm(self, user_id: str, farm_id: str) -> Optional[dict[str, Any]]:
        sk = self._sort_key_name(self._farms, "farm_id") or "farm_id"
        resp = self._farms.get_item(Key={"user_id": user_id, sk: farm_id})
        item = resp.get("Item")
        if not item:
            return None
        d = _from_ddb(item)
        d.setdefault("id", d.get("farm_id", farm_id))
        return d

    def create_farm(self, user_id: str, data: dict[str, Any]) -> dict[str, Any]:
        farm_id = f"frm_{uuid.uuid4().hex[:10]}"
        item = {
            "user_id": user_id,
            "farm_id": farm_id,
            "id": farm_id,
            "name": data["name"],
            "location_name": data["location_name"],
            "latitude": float(data["latitude"]),
            "longitude": float(data["longitude"]),
            "area_acres": float(data.get("area_acres", 2.5)),
            "crop_id": data["crop_id"],
            "variety": data.get("variety") or "Standard Local",
            "growth_stage": data["growth_stage"],
            "irrigation_type": data.get("irrigation_type", "Drip"),
            "created_at": utc_now_iso(),
        }
        self._farms.put_item(Item=_to_ddb(item))
        return item

    def update_farm(self, user_id: str, farm_id: str, updates: dict[str, Any]) -> Optional[dict[str, Any]]:
        existing = self.get_farm(user_id, farm_id)
        if not existing:
            return None
        allowed = {"name", "location_name", "latitude", "longitude", "area_acres", "crop_id", "variety", "growth_stage", "irrigation_type"}
        for k, v in updates.items():
            if k in allowed and v is not None:
                existing[k] = v
        self._farms.put_item(Item=_to_ddb(existing))
        return existing

    def delete_farm(self, user_id: str, farm_id: str) -> bool:
        sk = self._sort_key_name(self._farms, "farm_id") or "farm_id"
        self._farms.delete_item(Key={"user_id": user_id, sk: farm_id})
        return True

    # --- Risk History ---
    def save_risk_assessment(self, user_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        rec_id = f"rsk_{uuid.uuid4().hex[:10]}"
        assessed_at = utc_now_iso()
        item = {
            "user_id": user_id,
            "id": rec_id,
            "record_id": rec_id,
            "assessed_at": assessed_at,
            **payload,
        }
        self._history.put_item(Item=_to_ddb(item))
        return item

    def list_risk_history(self, user_id: str, limit: int = 25) -> list[dict[str, Any]]:
        from boto3.dynamodb.conditions import Key  # type: ignore

        resp = self._history.query(KeyConditionExpression=Key("user_id").eq(user_id))
        items = [_from_ddb(i) for i in resp.get("Items", [])]
        items.sort(key=lambda x: x.get("assessed_at", ""), reverse=True)
        return items[:limit]

    def clear_risk_history(self, user_id: str) -> int:
        from boto3.dynamodb.conditions import Key  # type: ignore

        sk = self._sort_key_name(self._history, "assessed_at")
        resp = self._history.query(KeyConditionExpression=Key("user_id").eq(user_id))
        items = resp.get("Items", [])
        with self._history.batch_writer() as batch:
            for it in items:
                key = {"user_id": it["user_id"]}
                if sk and sk in it:
                    key[sk] = it[sk]
                batch.delete_item(Key=key)
        return len(items)

    # --- Alerts ---
    def create_alert(self, user_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        alert_id = f"alt_{uuid.uuid4().hex[:10]}"
        created_at = utc_now_iso()
        source_type = payload.get("source_type") or ("farm" if payload.get("farm_id") else "live_location")
        item = {
            "user_id": user_id,
            "alert_id": alert_id,
            "id": alert_id,
            "source_type": source_type,
            "acknowledged": False,
            "created_at": created_at,
            **payload,
        }
        self._alerts.put_item(Item=_to_ddb(item))
        return item

    def list_alerts(self, user_id: str, limit: int = 30) -> list[dict[str, Any]]:
        from boto3.dynamodb.conditions import Key  # type: ignore

        resp = self._alerts.query(KeyConditionExpression=Key("user_id").eq(user_id))
        items = [
            _from_ddb(i)
            for i in resp.get("Items", [])
            if i.get("farm_id") is not None or i.get("source_type") == "live_location"
        ]
        for it in items:
            it.setdefault("id", it.get("alert_id"))
            it["acknowledged"] = bool(it.get("acknowledged", False))
        items.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        return items[:limit]

    def acknowledge_alert(self, user_id: str, alert_id: str, ack: bool = True) -> bool:
        sk = self._sort_key_name(self._alerts, "alert_id") or "alert_id"
        self._alerts.update_item(
            Key={"user_id": user_id, sk: alert_id},
            UpdateExpression="SET acknowledged = :a",
            ExpressionAttributeValues={":a": bool(ack)},
        )
        return True


def get_repository() -> Any:
    global _repo_instance
    if _repo_instance is None:
        settings = get_settings()
        if settings.use_dynamodb:
            _repo_instance = DynamoDBRepository(settings)
        else:
            _repo_instance = SQLiteRepository(settings.database_path)
    return _repo_instance
