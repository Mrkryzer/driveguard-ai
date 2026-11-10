"""SQLite connection and schema."""

from __future__ import annotations

import sqlite3
import threading
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS vehicle_profiles (
    name TEXT PRIMARY KEY,
    label TEXT NOT NULL,
    object_detection INTEGER NOT NULL,
    pothole_detection INTEGER NOT NULL,
    window_monitoring INTEGER NOT NULL,
    drowsiness_detection INTEGER NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS detection_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    hazard_type TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    confidence REAL,
    vehicle_profile TEXT NOT NULL,
    latitude REAL,
    longitude REAL,
    gps_source TEXT,
    snapshot_path TEXT,
    severity TEXT NOT NULL,
    track_id TEXT,
    details TEXT
);

CREATE TABLE IF NOT EXISTS pothole_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    confidence REAL,
    vehicle_profile TEXT NOT NULL,
    speed_kmh REAL,
    latitude REAL,
    longitude REAL,
    gps_source TEXT,
    snapshot_path TEXT,
    severity TEXT NOT NULL,
    details TEXT
);

CREATE TABLE IF NOT EXISTS driver_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    hazard_type TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    confidence REAL,
    vehicle_profile TEXT NOT NULL,
    ear REAL,
    mar REAL,
    latitude REAL,
    longitude REAL,
    gps_source TEXT,
    snapshot_path TEXT,
    severity TEXT NOT NULL,
    details TEXT
);

CREATE TABLE IF NOT EXISTS system_config (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
"""


class Database:
    def __init__(self, path: Path):
        self.path = Path(path)
        self._lock = threading.RLock()

    def connect(self) -> sqlite3.Connection:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.path, timeout=10, check_same_thread=False)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA journal_mode=WAL;")
        connection.execute("PRAGMA foreign_keys=ON;")
        return connection

    def initialize(self) -> None:
        with self._lock:
            with self.connect() as connection:
                connection.executescript(SCHEMA)

    def status(self) -> dict:
        self.initialize()
        with self._lock:
            with self.connect() as connection:
                tables = [
                    "vehicle_profiles",
                    "detection_events",
                    "pothole_events",
                    "driver_events",
                    "system_config",
                ]
                counts = {}
                for table in tables:
                    counts[table] = connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        size = self.path.stat().st_size if self.path.exists() else 0
        return {"path": str(self.path), "bytes": size, "counts": counts}
