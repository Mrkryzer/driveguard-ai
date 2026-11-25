"""Configuration load, validation, and save."""

from __future__ import annotations

import copy
import threading
from pathlib import Path

import yaml

MODULE_KEYS = (
    "object_detection",
    "pothole_detection",
    "window_monitoring",
    "drowsiness_detection",
)

VEHICLE_TYPES = ("bus", "car", "truck", "two_wheeler")

CAMERA_MODES = ("webcam", "video", "off")
GPS_MODES = ("simulated", "nmea", "off")
DEVICES = ("cpu", "cuda:0")


class ConfigError(ValueError):
    """The configuration file is missing a required value or has the wrong type."""


class ConfigManager:
    """Thread-safe reader and writer for config.yaml."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self._lock = threading.RLock()
        self.data: dict = {}
        self.load()

    def load(self) -> dict:
        with self._lock:
            if not self.path.exists():
                raise ConfigError(f"Configuration file not found: {self.path}")
            with self.path.open("r", encoding="utf-8") as handle:
                loaded = yaml.safe_load(handle) or {}
            if not isinstance(loaded, dict):
                raise ConfigError("Configuration root must be a mapping.")
            self._validate(loaded)
            self.data = loaded
            return copy.deepcopy(self.data)

    def save(self, data: dict | None = None) -> None:
        with self._lock:
            if data is not None:
                self._validate(data)
                self.data = copy.deepcopy(data)
            else:
                self._validate(self.data)
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.path.with_suffix(".yaml.tmp")
            with temporary.open("w", encoding="utf-8") as handle:
                yaml.safe_dump(self.data, handle, sort_keys=False, allow_unicode=True)
            temporary.replace(self.path)

    def snapshot(self) -> dict:
        with self._lock:
            return copy.deepcopy(self.data)

    def vehicle_type(self) -> str:
        return self.snapshot()["vehicle_type"]

    def profile(self, vehicle_type: str | None = None) -> dict:
        data = self.snapshot()
        key = vehicle_type or data["vehicle_type"]
        try:
            return copy.deepcopy(data["profiles"][key])
        except KeyError as exc:
            raise ConfigError(f"Unknown vehicle profile: {key}") from exc

    def modules(self) -> dict[str, bool]:
        return dict(self.snapshot()["modules"])

    def module_enabled(self, name: str) -> bool:
        return bool(self.modules().get(name, False))

    def apply_vehicle(self, vehicle_type: str, use_profile_modules: bool = True) -> None:
        """Select a vehicle and, by default, load that profile's module switches."""
        with self._lock:
            if vehicle_type not in self.data["profiles"]:
                raise ConfigError(f"Unknown vehicle profile: {vehicle_type}")
            self.data["vehicle_type"] = vehicle_type
            if use_profile_modules:
                defaults = self.data["profiles"][vehicle_type]["modules"]
                self.data["modules"] = {key: bool(defaults[key]) for key in MODULE_KEYS}
            self._validate(self.data)

    def update_modules(self, modules: dict[str, bool]) -> None:
        with self._lock:
            self.data["modules"] = {key: bool(modules[key]) for key in MODULE_KEYS}
            self._validate(self.data)

    def apply_changes(self, changes: dict) -> None:
        with self._lock:
            for dotted, value in changes.items():
                self._assign(dotted, value)
            self._validate(self.data)

    def _assign(self, dotted: str, value) -> None:
        node = self.data
        keys = dotted.split(".")
        for key in keys[:-1]:
            child = node.get(key)
            if not isinstance(child, dict):
                raise ConfigError(f"Cannot set {dotted}: {key} is not a mapping.")
            node = child
        node[keys[-1]] = value

    def _validate(self, data: dict) -> None:
        vehicle = data.get("vehicle_type")
        if vehicle not in VEHICLE_TYPES:
            raise ConfigError(f"vehicle_type must be one of {VEHICLE_TYPES}.")
        profiles = data.get("profiles")
        if not isinstance(profiles, dict):
            raise ConfigError("profiles must be a mapping.")
        for name in VEHICLE_TYPES:
            profile = profiles.get(name)
            if not isinstance(profile, dict) or "modules" not in profile:
                raise ConfigError(f"Profile {name} is missing modules.")
            modules = profile["modules"]
            for key in MODULE_KEYS:
                if key not in modules or not isinstance(modules[key], bool):
                    raise ConfigError(f"Profile {name} module {key} must be true or false.")
        active = data.get("modules")
        if not isinstance(active, dict):
            raise ConfigError("modules must be a mapping.")
        for key in MODULE_KEYS:
            if key not in active or not isinstance(active[key], bool):
                raise ConfigError(f"Module {key} must be true or false.")
        settings = data.get("settings") or {}
        warning = float(settings.get("warning_distance_m", 0))
        critical = float(settings.get("critical_distance_m", 0))
        if warning <= critical:
            raise ConfigError("warning_distance_m must be greater than critical_distance_m.")
        confidence = float(settings.get("confidence_threshold", 0))
        if not 0.05 <= confidence <= 0.95:
            raise ConfigError("confidence_threshold must be between 0.05 and 0.95.")
        device = settings.get("device", "cpu")
        if device not in DEVICES:
            raise ConfigError(f"device must be one of {DEVICES}.")
        for camera_name in ("forward", "cabin"):
            camera = (data.get("cameras") or {}).get(camera_name) or {}
            mode = camera.get("mode", "off")
            if mode is False:
                mode = "off"
                camera["mode"] = "off"
            if mode not in CAMERA_MODES:
                raise ConfigError(f"cameras.{camera_name}.mode is invalid.")
        gps_mode = (data.get("gps") or {}).get("mode", "off")
        if gps_mode is False:
            gps_mode = "off"
            if "gps" in data and isinstance(data["gps"], dict):
                data["gps"]["mode"] = "off"
        if gps_mode not in GPS_MODES:
            raise ConfigError(f"gps.mode must be one of {GPS_MODES}.")
        pothole = data.get("pothole_detection") or {}
        if float(pothole.get("caution_ttc_s", 3)) <= float(pothole.get("danger_ttc_s", 1)):
            raise ConfigError("caution_ttc_s must be greater than danger_ttc_s.")
