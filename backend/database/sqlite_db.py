"""SQLite persistence layer for DriveGuard AI DMS backend.

Stores Drivers, Sessions, Detection Events, Alerts, Model Evaluation Metrics,
and configurable Settings. Does NOT store continuous raw video by default.
"""

from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS drivers (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    vehicle_label TEXT NOT NULL DEFAULT 'Passenger Vehicle',
    license_ref TEXT DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    driver_id TEXT NOT NULL,
    vehicle_type TEXT NOT NULL DEFAULT 'car',
    camera_label TEXT DEFAULT 'Front Facing Camera',
    status TEXT NOT NULL DEFAULT 'ACTIVE',
    started_at TEXT NOT NULL,
    ended_at TEXT,
    duration_seconds REAL DEFAULT 0.0,
    frames_processed INTEGER DEFAULT 0,
    avg_inference_ms REAL DEFAULT 0.0,
    avg_fps REAL DEFAULT 0.0,
    max_risk_score REAL DEFAULT 0.0,
    final_driver_status TEXT DEFAULT 'NORMAL',
    total_events INTEGER DEFAULT 0,
    drowsiness_events INTEGER DEFAULT 0,
    distraction_events INTEGER DEFAULT 0,
    yawning_events INTEGER DEFAULT 0,
    phone_events INTEGER DEFAULT 0,
    FOREIGN KEY (driver_id) REFERENCES drivers(id)
);

CREATE TABLE IF NOT EXISTS detection_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    event_type TEXT NOT NULL,
    severity TEXT NOT NULL,
    confidence REAL DEFAULT 0.0,
    ear REAL,
    mar REAL,
    head_pitch REAL,
    head_yaw REAL,
    duration_s REAL DEFAULT 0.0,
    risk_score REAL DEFAULT 0.0,
    metadata TEXT DEFAULT '{}',
    FOREIGN KEY (session_id) REFERENCES sessions(id)
);

CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    event_name TEXT NOT NULL,
    severity TEXT NOT NULL,
    confidence REAL DEFAULT 0.0,
    recommended_action TEXT NOT NULL,
    risk_score REAL DEFAULT 0.0,
    acknowledged INTEGER DEFAULT 0,
    metadata TEXT DEFAULT '{}',
    FOREIGN KEY (session_id) REFERENCES sessions(id)
);

CREATE TABLE IF NOT EXISTS model_evaluation_metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    model_name TEXT NOT NULL,
    model_version TEXT NOT NULL,
    evaluated_at TEXT NOT NULL,
    dataset_name TEXT NOT NULL,
    sample_count INTEGER NOT NULL,
    accuracy REAL NOT NULL,
    precision REAL NOT NULL,
    recall REAL NOT NULL,
    f1_score REAL NOT NULL,
    avg_latency_ms REAL NOT NULL,
    fps REAL NOT NULL,
    confusion_matrix TEXT NOT NULL,
    notes TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS app_settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_det_session ON detection_events(session_id, timestamp);
CREATE INDEX IF NOT EXISTS idx_alerts_session ON alerts(session_id, timestamp);
"""


class DMSDatabase:
    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self._lock = threading.RLock()

    def connect(self) -> sqlite3.Connection:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.db_path, timeout=15, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        return conn

    def initialize(self) -> None:
        with self._lock:
            with self.connect() as conn:
                conn.executescript(SCHEMA_SQL)
                # Ensure default driver exists
                conn.execute(
                    """
                    INSERT OR IGNORE INTO drivers (id, name, vehicle_label, license_ref, created_at)
                    VALUES ('DRV-001', 'Primary Driver', 'Passenger Vehicle', 'DEMO-PHASE3', ?)
                    """,
                    (utc_now_iso(),),
                )

    def ensure_driver(self, driver_id: str, name: str = "Primary Driver", vehicle_label: str = "Passenger Vehicle") -> dict:
        with self._lock:
            with self.connect() as conn:
                row = conn.execute("SELECT * FROM drivers WHERE id = ?", (driver_id,)).fetchone()
                if row is None:
                    now = utc_now_iso()
                    conn.execute(
                        "INSERT INTO drivers (id, name, vehicle_label, created_at) VALUES (?, ?, ?, ?)",
                        (driver_id, name, vehicle_label, now),
                    )
                    row = conn.execute("SELECT * FROM drivers WHERE id = ?", (driver_id,)).fetchone()
                return dict(row)

    def create_session(
        self,
        session_id: str,
        driver_id: str = "DRV-001",
        vehicle_type: str = "car",
        camera_label: str = "Front Facing Camera",
    ) -> dict:
        self.ensure_driver(driver_id)
        now = utc_now_iso()
        with self._lock:
            with self.connect() as conn:
                conn.execute(
                    """
                    INSERT INTO sessions (
                        id, driver_id, vehicle_type, camera_label, status, started_at
                    ) VALUES (?, ?, ?, ?, 'ACTIVE', ?)
                    """,
                    (session_id, driver_id, vehicle_type, camera_label, now),
                )
                row = conn.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
                return dict(row)

    def get_session(self, session_id: str) -> dict | None:
        with self._lock:
            with self.connect() as conn:
                row = conn.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
                return dict(row) if row else None

    def list_sessions(self, limit: int = 50) -> list[dict]:
        with self._lock:
            with self.connect() as conn:
                rows = conn.execute(
                    "SELECT * FROM sessions ORDER BY started_at DESC LIMIT ?",
                    (int(limit),),
                ).fetchall()
                return [dict(r) for r in rows]

    def update_session_metrics(
        self,
        session_id: str,
        frames_processed: int,
        avg_inference_ms: float,
        avg_fps: float,
        max_risk_score: float,
        driver_status: str,
        duration_seconds: float,
    ) -> None:
        with self._lock:
            with self.connect() as conn:
                conn.execute(
                    """
                    UPDATE sessions SET
                        frames_processed = ?,
                        avg_inference_ms = ?,
                        avg_fps = ?,
                        max_risk_score = MAX(max_risk_score, ?),
                        final_driver_status = ?,
                        duration_seconds = ?
                    WHERE id = ?
                    """,
                    (
                        int(frames_processed),
                        round(float(avg_inference_ms), 2),
                        round(float(avg_fps), 2),
                        round(float(max_risk_score), 2),
                        driver_status,
                        round(float(duration_seconds), 2),
                        session_id,
                    ),
                )

    def stop_session(
        self,
        session_id: str,
        duration_seconds: float | None = None,
        frames_processed: int | None = None,
        avg_inference_ms: float | None = None,
        avg_fps: float | None = None,
    ) -> dict | None:
        now = utc_now_iso()
        with self._lock:
            with self.connect() as conn:
                row = conn.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
                if row is None:
                    return None
                curr = dict(row)
                dur = duration_seconds if duration_seconds is not None else curr["duration_seconds"]
                if dur <= 0:
                    try:
                        t0 = datetime.fromisoformat(curr["started_at"])
                        t1 = datetime.fromisoformat(now)
                        dur = max(0.0, (t1 - t0).total_seconds())
                    except Exception:
                        dur = 0.0
                conn.execute(
                    """
                    UPDATE sessions SET
                        status = 'COMPLETED',
                        ended_at = ?,
                        duration_seconds = ?,
                        frames_processed = COALESCE(?, frames_processed),
                        avg_inference_ms = COALESCE(?, avg_inference_ms),
                        avg_fps = COALESCE(?, avg_fps)
                    WHERE id = ?
                    """,
                    (
                        now,
                        round(float(dur), 2),
                        frames_processed,
                        round(float(avg_inference_ms), 2) if avg_inference_ms is not None else None,
                        round(float(avg_fps), 2) if avg_fps is not None else None,
                        session_id,
                    ),
                )
                updated = conn.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
                return dict(updated) if updated else None

    def record_detection_event(
        self,
        session_id: str,
        event_type: str,
        severity: str,
        confidence: float = 0.0,
        ear: float | None = None,
        mar: float | None = None,
        head_pitch: float | None = None,
        head_yaw: float | None = None,
        duration_s: float = 0.0,
        risk_score: float = 0.0,
        metadata: dict[str, Any] | None = None,
        timestamp: str | None = None,
    ) -> int:
        ts = timestamp or utc_now_iso()
        meta_json = json.dumps(metadata or {})
        with self._lock:
            with self.connect() as conn:
                cur = conn.execute(
                    """
                    INSERT INTO detection_events (
                        session_id, timestamp, event_type, severity, confidence,
                        ear, mar, head_pitch, head_yaw, duration_s, risk_score, metadata
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        session_id,
                        ts,
                        event_type,
                        severity,
                        round(float(confidence), 3),
                        ear,
                        mar,
                        head_pitch,
                        head_yaw,
                        round(float(duration_s), 2),
                        round(float(risk_score), 1),
                        meta_json,
                    ),
                )
                # Increment session counters
                drowsy_inc = 1 if event_type in ("PROLONGED_EYE_CLOSURE", "DROWSINESS", "MICRO_SLEEP", "HEAD_NOD_OFF") else 0
                dist_inc = 1 if event_type in ("DISTRACTION", "LOOKING_AWAY") else 0
                yawn_inc = 1 if event_type == "YAWNING" else 0
                phone_inc = 1 if event_type == "PHONE_USAGE" else 0
                conn.execute(
                    """
                    UPDATE sessions SET
                        total_events = total_events + 1,
                        drowsiness_events = drowsiness_events + ?,
                        distraction_events = distraction_events + ?,
                        yawning_events = yawning_events + ?,
                        phone_events = phone_events + ?
                    WHERE id = ?
                    """,
                    (drowsy_inc, dist_inc, yawn_inc, phone_inc, session_id),
                )
                return int(cur.lastrowid)

    def record_alert(
        self,
        session_id: str,
        event_name: str,
        severity: str,
        confidence: float,
        recommended_action: str,
        risk_score: float,
        metadata: dict[str, Any] | None = None,
        timestamp: str | None = None,
    ) -> int:
        ts = timestamp or utc_now_iso()
        meta_json = json.dumps(metadata or {})
        with self._lock:
            with self.connect() as conn:
                cur = conn.execute(
                    """
                    INSERT INTO alerts (
                        session_id, timestamp, event_name, severity, confidence,
                        recommended_action, risk_score, metadata
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        session_id,
                        ts,
                        event_name,
                        severity,
                        round(float(confidence), 3),
                        recommended_action,
                        round(float(risk_score), 1),
                        meta_json,
                    ),
                )
                return int(cur.lastrowid)

    def get_session_events(self, session_id: str, limit: int = 200) -> list[dict]:
        with self._lock:
            with self.connect() as conn:
                rows = conn.execute(
                    "SELECT * FROM detection_events WHERE session_id = ? ORDER BY id DESC LIMIT ?",
                    (session_id, int(limit)),
                ).fetchall()
                return [self._parse_meta(dict(r)) for r in rows]

    def get_session_alerts(self, session_id: str, limit: int = 100) -> list[dict]:
        with self._lock:
            with self.connect() as conn:
                rows = conn.execute(
                    "SELECT * FROM alerts WHERE session_id = ? ORDER BY id DESC LIMIT ?",
                    (session_id, int(limit)),
                ).fetchall()
                return [self._parse_meta(dict(r)) for r in rows]

    def get_recent_alerts(self, limit: int = 50) -> list[dict]:
        with self._lock:
            with self.connect() as conn:
                rows = conn.execute(
                    "SELECT * FROM alerts ORDER BY id DESC LIMIT ?",
                    (int(limit),),
                ).fetchall()
                return [self._parse_meta(dict(r)) for r in rows]

    def acknowledge_alert(self, alert_id: int) -> bool:
        with self._lock:
            with self.connect() as conn:
                cur = conn.execute("UPDATE alerts SET acknowledged = 1 WHERE id = ?", (alert_id,))
                return cur.rowcount > 0

    def get_analytics_summary(self) -> dict[str, Any]:
        with self._lock:
            with self.connect() as conn:
                sess_agg = conn.execute(
                    """
                    SELECT
                        COUNT(*) AS total_sessions,
                        COALESCE(SUM(duration_seconds), 0.0) AS total_duration_seconds,
                        COALESCE(SUM(frames_processed), 0) AS total_frames_processed,
                        COALESCE(AVG(NULLIF(avg_inference_ms, 0)), 0.0) AS mean_inference_ms,
                        COALESCE(AVG(NULLIF(avg_fps, 0)), 0.0) AS mean_fps,
                        COALESCE(SUM(total_events), 0) AS total_events,
                        COALESCE(SUM(drowsiness_events), 0) AS drowsiness_events,
                        COALESCE(SUM(distraction_events), 0) AS distraction_events,
                        COALESCE(SUM(yawning_events), 0) AS yawning_events,
                        COALESCE(SUM(phone_events), 0) AS phone_events
                    FROM sessions
                    """
                ).fetchone()
                agg = dict(sess_agg) if sess_agg else {}

                dist_rows = conn.execute(
                    "SELECT event_type, COUNT(*) AS count FROM detection_events GROUP BY event_type ORDER BY count DESC"
                ).fetchall()
                distribution = [dict(r) for r in dist_rows]

                sev_rows = conn.execute(
                    "SELECT severity, COUNT(*) AS count FROM alerts GROUP BY severity"
                ).fetchall()
                severity_breakdown = {r["severity"]: r["count"] for r in sev_rows}

                recent_sessions = [
                    dict(r)
                    for r in conn.execute(
                        """
                        SELECT id, started_at, ended_at, status, duration_seconds,
                               frames_processed, avg_inference_ms, avg_fps,
                               max_risk_score, final_driver_status, total_events,
                               drowsiness_events, distraction_events, yawning_events, phone_events
                        FROM sessions
                        ORDER BY started_at DESC
                        LIMIT 20
                        """
                    ).fetchall()
                ]

                risk_trend = [
                    {
                        "session_id": s["id"],
                        "started_at": s["started_at"],
                        "max_risk_score": s["max_risk_score"],
                        "total_events": s["total_events"],
                    }
                    for s in reversed(recent_sessions)
                ]

                return {
                    **agg,
                    "event_distribution": distribution,
                    "severity_breakdown": severity_breakdown,
                    "session_history": recent_sessions,
                    "risk_trend": risk_trend,
                }

    def save_evaluation_metric(self, metric: dict[str, Any]) -> int:
        with self._lock:
            with self.connect() as conn:
                cur = conn.execute(
                    """
                    INSERT INTO model_evaluation_metrics (
                        model_name, model_version, evaluated_at, dataset_name,
                        sample_count, accuracy, precision, recall, f1_score,
                        avg_latency_ms, fps, confusion_matrix, notes
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        metric["model_name"],
                        metric["model_version"],
                        metric.get("evaluated_at") or utc_now_iso(),
                        metric["dataset_name"],
                        int(metric["sample_count"]),
                        round(float(metric["accuracy"]), 4),
                        round(float(metric["precision"]), 4),
                        round(float(metric["recall"]), 4),
                        round(float(metric["f1_score"]), 4),
                        round(float(metric["avg_latency_ms"]), 2),
                        round(float(metric["fps"]), 2),
                        json.dumps(metric["confusion_matrix"]),
                        metric.get("notes", ""),
                    ),
                )
                return int(cur.lastrowid)

    def get_latest_evaluations(self) -> list[dict]:
        with self._lock:
            with self.connect() as conn:
                rows = conn.execute(
                    """
                    SELECT m1.* FROM model_evaluation_metrics m1
                    INNER JOIN (
                        SELECT model_name, MAX(id) AS max_id
                        FROM model_evaluation_metrics
                        GROUP BY model_name
                    ) m2 ON m1.id = m2.max_id
                    ORDER BY m1.id ASC
                    """
                ).fetchall()
                result = []
                for r in rows:
                    item = dict(r)
                    try:
                        item["confusion_matrix"] = json.loads(item["confusion_matrix"])
                    except Exception:
                        pass
                    result.append(item)
                return result

    def get_settings(self, defaults: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            with self.connect() as conn:
                rows = conn.execute("SELECT key, value FROM app_settings").fetchall()
                merged = dict(defaults)
                for r in rows:
                    try:
                        merged[r["key"]] = json.loads(r["value"])
                    except Exception:
                        merged[r["key"]] = r["value"]
                return merged

    def update_settings(self, updates: dict[str, Any]) -> None:
        now = utc_now_iso()
        with self._lock:
            with self.connect() as conn:
                for k, v in updates.items():
                    conn.execute(
                        """
                        INSERT INTO app_settings (key, value, updated_at)
                        VALUES (?, ?, ?)
                        ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at
                        """,
                        (k, json.dumps(v), now),
                    )

    def clear_all_demo_data(self) -> None:
        with self._lock:
            with self.connect() as conn:
                conn.execute("DELETE FROM alerts")
                conn.execute("DELETE FROM detection_events")
                conn.execute("DELETE FROM sessions")

    @staticmethod
    def _parse_meta(item: dict) -> dict:
        raw = item.get("metadata")
        if isinstance(raw, str):
            try:
                item["metadata"] = json.loads(raw)
            except Exception:
                item["metadata"] = {}
        return item
