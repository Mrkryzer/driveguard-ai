"""GPS input. The simulator is labelled simulated and never pretends to be a receiver."""

from __future__ import annotations

import math
import threading
import time

EARTH_RADIUS_M = 6_378_137.0


class GpsSimulator:
    def __init__(self, latitude: float, longitude: float, speed_kmh: float, heading_deg: float):
        self._lock = threading.Lock()
        self.latitude = float(latitude)
        self.longitude = float(longitude)
        self.speed_kmh = float(speed_kmh)
        self.heading_deg = float(heading_deg) % 360.0
        self.track = [(self.latitude, self.longitude)]
        self.running = False
        self.mode = "simulated"
        self._last = time.perf_counter()

    @classmethod
    def from_config(cls, config: dict) -> "GpsSimulator":
        gps = config["gps"]
        simulator = cls(
            latitude=gps["latitude"],
            longitude=gps["longitude"],
            speed_kmh=gps["speed_kmh"],
            heading_deg=gps["heading_deg"],
        )
        simulator.mode = gps.get("mode", "simulated")
        return simulator

    def start(self) -> None:
        with self._lock:
            self.running = True
            self._last = time.perf_counter()

    def stop(self) -> None:
        with self._lock:
            self.running = False

    def set_motion(self, speed_kmh: float, heading_deg: float) -> None:
        with self._lock:
            self.speed_kmh = float(speed_kmh)
            self.heading_deg = float(heading_deg) % 360.0

    def step(self) -> dict:
        """Advance the simulated fix by the time elapsed since the previous step."""
        with self._lock:
            now = time.perf_counter()
            dt = min(now - self._last, 2.0)
            self._last = now
            if self.running and self.mode == "simulated":
                self.latitude, self.longitude = move(
                    self.latitude, self.longitude, self.speed_kmh, self.heading_deg, dt
                )
                self.track.append((self.latitude, self.longitude))
                if len(self.track) > 500:
                    self.track = self.track[-500:]
            return self._state_locked()

    def snapshot(self) -> dict:
        with self._lock:
            return self._state_locked()

    def _state_locked(self) -> dict:
        return {
            "mode": self.mode,
            "running": self.running,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "speed_kmh": self.speed_kmh,
            "heading_deg": self.heading_deg,
            "track": list(self.track),
            "simulated": self.mode == "simulated",
        }


def move(latitude: float, longitude: float, speed_kmh: float, heading_deg: float, dt: float) -> tuple[float, float]:
    distance_m = (speed_kmh * 1000.0 / 3600.0) * dt
    heading = math.radians(heading_deg)
    d_lat = (distance_m * math.cos(heading)) / EARTH_RADIUS_M
    cos_lat = math.cos(math.radians(latitude))
    d_lon = 0.0 if abs(cos_lat) < 1e-6 else (distance_m * math.sin(heading)) / (EARTH_RADIUS_M * cos_lat)
    return latitude + math.degrees(d_lat), longitude + math.degrees(d_lon)


def parse_nmea_rmc(sentence: str) -> dict | None:
    """Parse standard $GPRMC / $GNRMC NMEA sentence into GPS metrics."""
    parts = sentence.strip().split(",")
    if len(parts) < 9 or not parts[0].endswith("RMC"):
        return None
    if parts[2] != "A":  # Status A = active/valid, V = void
        return None
    try:
        # Latitude ddmm.mm
        lat_raw = float(parts[3])
        lat_deg = int(lat_raw / 100)
        lat = lat_deg + (lat_raw - lat_deg * 100) / 60.0
        if parts[4] == "S":
            lat = -lat

        # Longitude dddmm.mm
        lon_raw = float(parts[5])
        lon_deg = int(lon_raw / 100)
        lon = lon_deg + (lon_raw - lon_deg * 100) / 60.0
        if parts[6] == "W":
            lon = -lon

        # Speed in knots -> km/h
        speed_knots = float(parts[7]) if parts[7] else 0.0
        speed_kmh = speed_knots * 1.852

        # Heading / Track angle
        heading_deg = float(parts[8]) if parts[8] else 0.0

        return {
            "latitude": round(lat, 6),
            "longitude": round(lon, 6),
            "speed_kmh": round(speed_kmh, 1),
            "heading_deg": round(heading_deg, 1),
        }
    except (ValueError, IndexError):
        return None

