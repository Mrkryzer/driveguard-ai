"""Pothole event records go through EventManager. This module only shapes them."""

from __future__ import annotations


def pothole_record(
    confidence: float,
    vehicle_profile: str,
    speed_kmh: float,
    latitude: float | None,
    longitude: float | None,
    gps_source: str,
    severity: str,
    snapshot_path: str | None = None,
) -> dict:
    return {
        "confidence": confidence,
        "vehicle_profile": vehicle_profile,
        "speed_kmh": speed_kmh,
        "latitude": latitude,
        "longitude": longitude,
        "gps_source": gps_source,
        "severity": severity,
        "snapshot_path": snapshot_path,
    }
