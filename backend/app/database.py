"""
SQLite database layer for prediction and dataset history.

Uses the stdlib sqlite3 module - no external ORM required.
"""

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator, List, Optional

from backend.app.config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS datasets (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    filename    TEXT NOT NULL,
    uploaded_at TEXT NOT NULL,
    n_rows      INTEGER,
    n_features  INTEGER,
    status      TEXT DEFAULT 'uploaded'
);

CREATE TABLE IF NOT EXISTS predictions (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    dataset_id    INTEGER,
    timestamp     TEXT NOT NULL,
    src_ip        TEXT,
    dst_ip        TEXT,
    proto         TEXT,
    attack_class  INTEGER,
    attack_name   TEXT,
    confidence    REAL,
    ood_score     REAL,
    decision      TEXT,
    reason        TEXT
);

CREATE INDEX IF NOT EXISTS idx_predictions_timestamp ON predictions(timestamp);
CREATE INDEX IF NOT EXISTS idx_predictions_decision  ON predictions(decision);
CREATE INDEX IF NOT EXISTS idx_predictions_dataset   ON predictions(dataset_id);
"""


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create tables if they don't exist."""
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    with _connect() as conn:
        conn.executescript(SCHEMA)


@contextmanager
def get_conn() -> Iterator[sqlite3.Connection]:
    conn = _connect()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


# ----------------------------------------------------------------------
# Dataset records
# ----------------------------------------------------------------------
def insert_dataset(filename: str, n_rows: int, n_features: int) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO datasets (filename, uploaded_at, n_rows, n_features, status) "
            "VALUES (?, ?, ?, ?, 'uploaded')",
            (filename, utc_now(), n_rows, n_features),
        )
        return int(cur.lastrowid)


def get_dataset(dataset_id: int) -> Optional[dict]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM datasets WHERE id = ?", (dataset_id,)).fetchone()
        return dict(row) if row else None


def list_datasets(limit: int = 50) -> List[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM datasets ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in rows]


# ----------------------------------------------------------------------
# Prediction records
# ----------------------------------------------------------------------
def insert_prediction(record: dict) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO predictions
                (dataset_id, timestamp, src_ip, dst_ip, proto,
                 attack_class, attack_name, confidence, ood_score,
                 decision, reason)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record.get("dataset_id"),
                record.get("timestamp", utc_now()),
                record.get("src_ip"),
                record.get("dst_ip"),
                record.get("proto"),
                record.get("attack_class"),
                record.get("attack_name"),
                record.get("confidence"),
                record.get("ood_score"),
                record.get("decision"),
                record.get("reason"),
            ),
        )
        return int(cur.lastrowid)


def insert_predictions(records: List[dict]) -> int:
    """Bulk insert; returns number of rows inserted."""
    if not records:
        return 0
    rows = [
        (
            r.get("dataset_id"),
            r.get("timestamp", utc_now()),
            r.get("src_ip"),
            r.get("dst_ip"),
            r.get("proto"),
            r.get("attack_class"),
            r.get("attack_name"),
            r.get("confidence"),
            r.get("ood_score"),
            r.get("decision"),
            r.get("reason"),
        )
        for r in records
    ]
    with get_conn() as conn:
        conn.executemany(
            """
            INSERT INTO predictions
                (dataset_id, timestamp, src_ip, dst_ip, proto,
                 attack_class, attack_name, confidence, ood_score,
                 decision, reason)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            rows,
        )
        return len(rows)


def list_predictions(
    page: int = 1,
    page_size: int = 50,
    decision: Optional[str] = None,
    attack_name: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
) -> dict:
    """Paginated, filterable prediction history."""
    where, params = [], []
    if decision:
        where.append("decision = ?")
        params.append(decision.upper())
    if attack_name:
        where.append("attack_name = ?")
        params.append(attack_name)
    if date_from:
        where.append("timestamp >= ?")
        params.append(date_from)
    if date_to:
        where.append("timestamp <= ?")
        params.append(date_to)

    clause = f"WHERE {' AND '.join(where)}" if where else ""

    with get_conn() as conn:
        total = conn.execute(
            f"SELECT COUNT(*) AS c FROM predictions {clause}", params
        ).fetchone()["c"]
        offset = (page - 1) * page_size
        rows = conn.execute(
            f"SELECT * FROM predictions {clause} ORDER BY id DESC LIMIT ? OFFSET ?",
            params + [page_size, offset],
        ).fetchall()

    return {
        "total": int(total),
        "page": page,
        "page_size": page_size,
        "pages": max(1, (int(total) + page_size - 1) // page_size),
        "items": [dict(r) for r in rows],
    }


def get_prediction(pred_id: int) -> Optional[dict]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM predictions WHERE id = ?", (pred_id,)).fetchone()
        return dict(row) if row else None


# ----------------------------------------------------------------------
# Dashboard aggregates
# ----------------------------------------------------------------------
def dashboard_summary() -> dict:
    with get_conn() as conn:
        total = conn.execute("SELECT COUNT(*) AS c FROM predictions").fetchone()["c"]
        by_decision = {
            r["decision"]: r["c"]
            for r in conn.execute(
                "SELECT decision, COUNT(*) AS c FROM predictions GROUP BY decision"
            ).fetchall()
        }
        by_attack = {
            r["attack_name"]: r["count"]
            for r in conn.execute(
                "SELECT attack_name, COUNT(*) AS count FROM predictions GROUP BY attack_name"
            ).fetchall()
        }
        datasets = conn.execute("SELECT COUNT(*) AS c FROM datasets").fetchone()["c"]

    return {
        "total_predictions": int(total),
        "total_datasets": int(datasets),
        "decision_counts": by_decision,
        "attack_counts": by_attack,
    }


def decision_distribution() -> List[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT decision, COUNT(*) AS count FROM predictions GROUP BY decision"
        ).fetchall()
    return [{"decision": r["decision"], "count": int(r["count"])} for r in rows]


def attack_distribution() -> List[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT attack_name, COUNT(*) AS count FROM predictions GROUP BY attack_name"
        ).fetchall()
    return [{"attack_name": r["attack_name"], "count": int(r["count"])} for r in rows]


def proto_distribution() -> List[dict]:
    """'Device' distribution proxy - TON_IoT has no device column, so we
    group by L4 protocol (proto)."""
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT COALESCE(proto, 'unknown') AS proto, COUNT(*) AS count "
            "FROM predictions GROUP BY proto ORDER BY count DESC"
        ).fetchall()
    return [{"proto": r["proto"], "count": int(r["count"])} for r in rows]


def timeline(days: int = 30) -> List[dict]:
    """Predictions per day for the last `days` days."""
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT substr(timestamp, 1, 10) AS day, COUNT(*) AS count
            FROM predictions
            GROUP BY day
            ORDER BY day DESC
            LIMIT ?
            """,
            (days,),
        ).fetchall()
    return [{"date": r["day"], "count": int(r["count"])} for r in reversed(rows)]
