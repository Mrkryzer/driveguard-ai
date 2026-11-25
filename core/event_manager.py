"""Persist incidents. This module does not invent detections."""

from __future__ import annotations

import json
from pathlib import Path

from database.db import Database
from database.models import row_to_dict, utc_now


class EventManager:
    def __init__(self, database: Database):
        self.database = database

    def sync_profiles(self, profiles: list[dict]) -> None:
        stamp = utc_now()
        with self.database.connect() as connection:
            for profile in profiles:
                modules = profile["modules"]
                connection.execute(
                    """
                    INSERT INTO vehicle_profiles (
                        name, label, object_detection, pothole_detection,
                        window_monitoring, drowsiness_detection, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(name) DO UPDATE SET
                        label = excluded.label,
                        object_detection = excluded.object_detection,
                        pothole_detection = excluded.pothole_detection,
                        window_monitoring = excluded.window_monitoring,
                        drowsiness_detection = excluded.drowsiness_detection,
                        updated_at = excluded.updated_at
                    """,
                    (
                        profile["id"],
                        profile["label"],
                        int(modules["object_detection"]),
                        int(modules["pothole_detection"]),
                        int(modules["window_monitoring"]),
                        int(modules["drowsiness_detection"]),
                        stamp,
                    ),
                )

    def log_detection(self, **fields) -> int:
        return self._insert(
            """
            INSERT INTO detection_events (
                hazard_type, timestamp, confidence, vehicle_profile, latitude,
                longitude, gps_source, snapshot_path, severity, track_id, details
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                fields["hazard_type"],
                fields.get("timestamp") or utc_now(),
                fields.get("confidence"),
                fields["vehicle_profile"],
                fields.get("latitude"),
                fields.get("longitude"),
                fields.get("gps_source"),
                fields.get("snapshot_path"),
                fields["severity"],
                fields.get("track_id"),
                _details(fields.get("details")),
            ),
        )

    def log_pothole(self, **fields) -> int:
        return self._insert(
            """
            INSERT INTO pothole_events (
                timestamp, confidence, vehicle_profile, speed_kmh, latitude,
                longitude, gps_source, snapshot_path, severity, details
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                fields.get("timestamp") or utc_now(),
                fields.get("confidence"),
                fields["vehicle_profile"],
                fields.get("speed_kmh"),
                fields.get("latitude"),
                fields.get("longitude"),
                fields.get("gps_source"),
                fields.get("snapshot_path"),
                fields["severity"],
                _details(fields.get("details")),
            ),
        )

    def log_driver(self, **fields) -> int:
        return self._insert(
            """
            INSERT INTO driver_events (
                hazard_type, timestamp, confidence, vehicle_profile, ear, mar,
                latitude, longitude, gps_source, snapshot_path, severity, details
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                fields["hazard_type"],
                fields.get("timestamp") or utc_now(),
                fields.get("confidence"),
                fields["vehicle_profile"],
                fields.get("ear"),
                fields.get("mar"),
                fields.get("latitude"),
                fields.get("longitude"),
                fields.get("gps_source"),
                fields.get("snapshot_path"),
                fields["severity"],
                _details(fields.get("details")),
            ),
        )

    def remember_config(self, payload: str) -> None:
        stamp = utc_now()
        with self.database.connect() as connection:
            connection.execute(
                """
                INSERT INTO system_config (key, value, updated_at)
                VALUES ('last_save', ?, ?)
                ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at
                """,
                (payload, stamp),
            )

    def last_save(self) -> str | None:
        with self.database.connect() as connection:
            row = connection.execute(
                "SELECT updated_at FROM system_config WHERE key = 'last_save'"
            ).fetchone()
        return None if row is None else row["updated_at"]

    def log_system(self, message: str, vehicle_profile: str) -> int:
        """Record a real operator action, such as a voice test. Not a road hazard."""
        return self.log_detection(
            hazard_type="system",
            vehicle_profile=vehicle_profile,
            severity="info",
            confidence=None,
            details={"message": message},
        )

    def counts(self) -> dict:
        with self.database.connect() as connection:
            hazards = connection.execute(
                """
                SELECT
                    (SELECT COUNT(*) FROM detection_events WHERE hazard_type != 'system')
                    + (SELECT COUNT(*) FROM pothole_events)
                    + (SELECT COUNT(*) FROM driver_events)
                """
            ).fetchone()[0]
            critical = connection.execute(
                """
                SELECT
                    (SELECT COUNT(*) FROM detection_events WHERE severity = 'danger')
                    + (SELECT COUNT(*) FROM pothole_events WHERE severity = 'danger')
                    + (SELECT COUNT(*) FROM driver_events WHERE severity = 'danger')
                """
            ).fetchone()[0]
        return {"hazards": hazards, "critical": critical}

    def recent(self, limit: int = 20, severity: str | None = None, hazard_type: str | None = None) -> list[dict]:
        query = """
            SELECT * FROM (
                SELECT id, 'object' AS source, hazard_type, timestamp, confidence,
                       vehicle_profile, latitude, longitude, gps_source, snapshot_path,
                       severity, details
                FROM detection_events
                UNION ALL
                SELECT id, 'pothole' AS source, 'pothole' AS hazard_type, timestamp, confidence,
                       vehicle_profile, latitude, longitude, gps_source, snapshot_path,
                       severity, details
                FROM pothole_events
                UNION ALL
                SELECT id, 'driver' AS source, hazard_type, timestamp, confidence,
                       vehicle_profile, latitude, longitude, gps_source, snapshot_path,
                       severity, details
                FROM driver_events
            )
            WHERE 1 = 1
        """
        parameters: list = []
        if severity and severity != "all":
            query += " AND severity = ?"
            parameters.append(severity)
        if hazard_type and hazard_type != "all":
            query += " AND hazard_type = ?"
            parameters.append(hazard_type)
        query += " ORDER BY timestamp DESC LIMIT ?"
        parameters.append(int(limit))
        with self.database.connect() as connection:
            rows = connection.execute(query, parameters).fetchall()
        return [row_to_dict(row) for row in rows]

    def clear_history(self, delete_snapshots: bool = True) -> int:
        """Erase all recorded detection, pothole, and driver events and associated snapshots."""
        with self.database.connect() as connection:
            c1 = connection.execute("DELETE FROM detection_events;").rowcount
            c2 = connection.execute("DELETE FROM pothole_events;").rowcount
            c3 = connection.execute("DELETE FROM driver_events;").rowcount
            connection.commit()
            connection.execute("VACUUM;")
        total_deleted = max(0, c1) + max(0, c2) + max(0, c3)

        if delete_snapshots:
            snap_dir = Path("snapshots")
            if snap_dir.exists():
                for ext in ("*.jpg", "*.jpeg", "*.png"):
                    for p in snap_dir.glob(ext):
                        try:
                            p.unlink()
                        except Exception:
                            pass
        return total_deleted

    def _insert(self, sql: str, parameters: tuple) -> int:
        with self.database.connect() as connection:
            cursor = connection.execute(sql, parameters)
            return int(cursor.lastrowid)


def _details(value) -> str | None:
    if value is None:
        return None
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=True)
