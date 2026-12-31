import json
import sqlite3
from datetime import datetime, timedelta, timezone
from uuid import uuid4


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
    CREATE TABLE IF NOT EXISTS operations (
        id TEXT PRIMARY KEY, type TEXT NOT NULL, status TEXT NOT NULL,
        idempotency_key TEXT UNIQUE, model_id TEXT, requested_revision TEXT,
        error TEXT, created_at TEXT NOT NULL, started_at TEXT, finished_at TEXT,
        request_id TEXT NOT NULL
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


def create_lease(connection, owner_id: str, resource: str, ttl_seconds: int) -> dict:
    now = datetime.now(timezone.utc)
    expires = now + timedelta(seconds=ttl_seconds)
    if connection.execute("SELECT id FROM leases WHERE resource = ?", (resource,)).fetchone():
        raise ValueError("lease_conflict")
    lease = {"id": str(uuid4()), "owner_id": owner_id, "resource": resource,
             "expires_at": expires.isoformat(), "heartbeat_at": now.isoformat(), "fencing_token": 1}
    connection.execute("INSERT INTO leases VALUES (?, ?, ?, ?, ?, ?)", tuple(lease.values()))
    connection.commit()
    return lease


def heartbeat_lease(connection, lease_id: str, ttl_seconds: int) -> dict | None:
    now = datetime.now(timezone.utc)
    expires = now + timedelta(seconds=ttl_seconds)
    connection.execute("UPDATE leases SET heartbeat_at = ?, expires_at = ?, fencing_token = fencing_token + 1 WHERE id = ?", (now.isoformat(), expires.isoformat(), lease_id))
    connection.commit()
    row = connection.execute("SELECT * FROM leases WHERE id = ?", (lease_id,)).fetchone()
    return dict(row) if row else None


def cancel_job(connection, job_id: str) -> dict | None:
    now = utc_now()
    connection.execute("UPDATE jobs SET status = 'CANCEL_REQUESTED', updated_at = ? WHERE id = ? AND status IN ('QUEUED', 'WAITING_RESOURCES', 'STARTING', 'RUNNING')", (now, job_id))
    connection.commit()
    return get_job(connection, job_id)


def create_operation(connection, operation_id: str, model_id: str, revision: str, key: str, request_id: str) -> dict:
    now = utc_now()
    connection.execute("INSERT INTO operations VALUES (?, 'model_activation', 'queued', ?, ?, ?, NULL, ?, NULL, NULL, ?)", (operation_id, key, model_id, revision, now, request_id))
    connection.commit()
    return get_operation(connection, operation_id)


def get_operation(connection, operation_id: str) -> dict | None:
    row = connection.execute("SELECT * FROM operations WHERE id = ?", (operation_id,)).fetchone()
    return dict(row) if row else None


def update_operation(connection, operation_id: str, status: str, *, error: str | None = None) -> dict | None:
    now = utc_now()
    if status == "running":
        connection.execute("UPDATE operations SET status = ?, started_at = ? WHERE id = ?", (status, now, operation_id))
    elif status in ("succeeded", "failed"):
        connection.execute("UPDATE operations SET status = ?, error = ?, finished_at = ? WHERE id = ?", (status, error, now, operation_id))
    else:
        connection.execute("UPDATE operations SET status = ?, error = ? WHERE id = ?", (status, error, operation_id))
    connection.commit()
    return get_operation(connection, operation_id)

