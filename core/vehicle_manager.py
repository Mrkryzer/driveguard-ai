"""Vehicle profile selection."""

from __future__ import annotations

from core.config_manager import MODULE_KEYS, ConfigManager


class VehicleManager:
    def __init__(self, config: ConfigManager):
        self.config = config

    def profiles(self) -> list[dict]:
        data = self.config.snapshot()
        rows = []
        for key, profile in data["profiles"].items():
            rows.append(
                {
                    "id": key,
                    "label": profile.get("label", key),
                    "modules": dict(profile["modules"]),
                    "active": key == data["vehicle_type"],
                }
            )
        return rows

    def active(self) -> dict:
        data = self.config.snapshot()
        key = data["vehicle_type"]
        profile = data["profiles"][key]
        return {
            "id": key,
            "label": profile.get("label", key),
            "default_modules": dict(profile["modules"]),
            "modules": {name: bool(data["modules"][name]) for name in MODULE_KEYS},
        }

    def select(self, vehicle_type: str, use_profile_modules: bool = True) -> dict:
        self.config.apply_vehicle(vehicle_type, use_profile_modules=use_profile_modules)
        self.config.save()
        return self.active()

    def set_modules(self, modules: dict[str, bool]) -> dict:
        self.config.update_modules(modules)
        self.config.save()
        return self.active()
