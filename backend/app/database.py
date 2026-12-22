"""
SQLite database layer for prediction and dataset history.

Uses the stdlib sqlite3 module - no external ORM required.
"""

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Iterator, List, Optional

from app.config import DB_PATH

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

-- Phase 13 entities (paper-faithful schema on SQLite)
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role          TEXT NOT NULL DEFAULT 'viewer',
    created_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS model_versions (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    version         TEXT NOT NULL,
    track           TEXT NOT NULL,           -- closed_set | open_set | ood | fusion
    artifact_path   TEXT NOT NULL,
    metrics_json    TEXT,                    -- AUROC, F1, temperatures, weights
    git_commit      TEXT,
    created_at      TEXT NOT NULL,
    is_active       INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_model_versions_track ON model_versions(track, is_active);

CREATE TABLE IF NOT EXISTS prediction_scores (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    prediction_id  INTEGER NOT NULL REFERENCES predictions(id),
    msp            REAL,
    cmaha          REAL,
    energy         REAL,
    knn            REAL,
    rawmaha        REAL,
    classmaha      REAL,
    vim            REAL,
    fused_ood      REAL
);
CREATE INDEX IF NOT EXISTS idx_prediction_scores_pred ON prediction_scores(prediction_id);

CREATE TABLE IF NOT EXISTS experiments (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    name         TEXT NOT NULL,
    description  TEXT,
    config_json  TEXT,                       -- hyperparams, seeds, feature schema version
    status       TEXT NOT NULL DEFAULT 'running',
    metrics_json TEXT,
    created_at   TEXT NOT NULL,
    finished_at  TEXT
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp  TEXT NOT NULL,
    user       TEXT,
    action     TEXT NOT NULL,                -- predict, upload, train, config_change
    detail     TEXT,
    ip         TEXT
);
CREATE INDEX IF NOT EXISTS idx_audit_logs_ts ON audit_logs(timestamp);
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
        # timestamps are full ISO datetimes — compare against the start of
        # the next day so the entire "to" date is included
        try:
            end = datetime.fromisoformat(date_to).date() + timedelta(days=1)
            where.append("timestamp < ?")
            params.append(end.isoformat())
        except ValueError:
            pass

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


# ----------------------------------------------------------------------
# Phase 13 entities: users, model versions, prediction scores,
# experiments, audit logs
# ----------------------------------------------------------------------
def insert_user(username: str, password_hash: str, role: str = "viewer") -> int:
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO users (username, password_hash, role, created_at) VALUES (?, ?, ?, ?)",
            (username, password_hash, role, utc_now()),
        )
        return int(cur.lastrowid)


def get_user(username: str) -> Optional[dict]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        return dict(row) if row else None


def insert_model_version(version: str, track: str, artifact_path: str,
                         metrics: Optional[dict] = None,
                         git_commit: Optional[str] = None,
                         is_active: bool = False) -> int:
    import json as _json
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO model_versions (version, track, artifact_path, metrics_json, "
            "git_commit, created_at, is_active) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (version, track, artifact_path,
             _json.dumps(metrics) if metrics else None,
             git_commit, utc_now(), int(is_active)),
        )
        return int(cur.lastrowid)


def list_model_versions(track: Optional[str] = None) -> List[dict]:
    with get_conn() as conn:
        if track:
            rows = conn.execute(
                "SELECT * FROM model_versions WHERE track = ? ORDER BY id DESC",
                (track,)).fetchall()
        else:
            rows = conn.execute("SELECT * FROM model_versions ORDER BY id DESC").fetchall()
        return [dict(r) for r in rows]


def insert_prediction_scores(prediction_id: int, signals: dict) -> int:
    """signals keys: msp, cmaha, energy, knn, rawmaha, classmaha, vim, fused_ood"""
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO prediction_scores (prediction_id, msp, cmaha, energy, knn, "
            "rawmaha, classmaha, vim, fused_ood) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (prediction_id,
             signals.get("msp"), signals.get("cmaha"), signals.get("energy"),
             signals.get("knn"), signals.get("rawmaha"), signals.get("classmaha"),
             signals.get("vim"), signals.get("fused_ood")),
        )
        return int(cur.lastrowid)


def get_prediction_scores(prediction_id: int) -> Optional[dict]:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM prediction_scores WHERE prediction_id = ?",
            (prediction_id,)).fetchone()
        return dict(row) if row else None


def insert_experiment(name: str, description: Optional[str] = None,
                      config: Optional[dict] = None) -> int:
    import json as _json
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO experiments (name, description, config_json, status, created_at) "
            "VALUES (?, ?, ?, 'running', ?)",
            (name, description, _json.dumps(config) if config else None, utc_now()),
        )
        return int(cur.lastrowid)


def finish_experiment(exp_id: int, status: str, metrics: Optional[dict] = None) -> None:
    import json as _json
    with get_conn() as conn:
        conn.execute(
            "UPDATE experiments SET status = ?, metrics_json = ?, finished_at = ? WHERE id = ?",
            (status, _json.dumps(metrics) if metrics else None, utc_now(), exp_id),
        )


def list_experiments() -> List[dict]:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM experiments ORDER BY id DESC").fetchall()
        return [dict(r) for r in rows]


def insert_audit_log(action: str, user: Optional[str] = None,
                     detail: Optional[str] = None, ip: Optional[str] = None) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO audit_logs (timestamp, user, action, detail, ip) VALUES (?, ?, ?, ?, ?)",
            (utc_now(), user, action, detail, ip),
        )
        return int(cur.lastrowid)
