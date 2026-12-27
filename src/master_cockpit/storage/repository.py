import json
import sqlite3
from datetime import datetime, timezone


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def ensure_runtime_schema(connection: sqlite3.Connection) -> None:
    connection.executescript("""
    CREATE TABLE IF NOT EXISTS jobs (
        id TEXT PRIMARY KEY, job_type TEXT NOT NULL, provider TEXT NOT NULL,
        status TEXT NOT NULL, priority TEXT NOT NULL, idempotency_key TEXT UNIQUE,
        parameters TEXT NOT NULL, backend_id TEXT, error TEXT, created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS leases (
        id TEXT PRIMARY KEY, owner_id TEXT NOT NULL, resource TEXT NOT NULL,
        expires_at TEXT NOT NULL, heartbeat_at TEXT NOT NULL, fencing_token INTEGER NOT NULL,
        UNIQUE(owner_id, resource)
    );
    """)


def create_job(connection, job_id: str, payload: dict) -> dict:
    now = utc_now()
    connection.execute(
        "INSERT INTO jobs VALUES (?, ?, ?, ?, ?, ?, ?, NULL, NULL, ?, ?)",
        (job_id, payload["job_type"], payload["provider"], "QUEUED", payload.get("priority", "normal"),
         payload["idempotency_key"], json.dumps(payload.get("parameters", {})), now, now),
    )
    connection.commit()
    return get_job(connection, job_id)


def get_job(connection, job_id: str) -> dict | None:
    row = connection.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
    if row is None:
        return None
    result = dict(row)
    result["parameters"] = json.loads(result["parameters"])
    return result

