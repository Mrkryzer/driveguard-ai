"""Application runtime container holding shared singletons for FastAPI routes & WebSocket."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from backend.database.sqlite_db import DMSDatabase
from backend.services.alert_service import AlertService
from backend.services.frame_processor import FrameProcessor
from backend.services.inference_service import InferenceService
from backend.services.risk_engine import RiskEngine

DEFAULT_SETTINGS: dict[str, Any] = {
    "ear_threshold": 0.235,
    "ear_close_seconds": 0.9,
    "mar_threshold": 0.58,
    "yawn_seconds": 0.9,
    "yaw_threshold_deg": 24.0,
    "phone_detection_enabled": True,
    "phone_confidence_threshold": 0.35,
    "audio_alerts_enabled": True,
    "save_snapshots_on_critical": False,
    "target_send_fps": 10,
}


class AppContainer:
    def __init__(self, root_dir: Path | None = None, db_path: Path | None = None):
        self.root_dir = Path(root_dir) if root_dir else Path(__file__).resolve().parents[1]
        resolved_db = Path(db_path) if db_path else (self.root_dir / "data" / "driveguard_dms.db")

        self.db = DMSDatabase(resolved_db)
        self.db.initialize()

        self.settings = self.db.get_settings(DEFAULT_SETTINGS)
        self.frame_processor = FrameProcessor(max_width=640, max_height=480)
        self.inference = InferenceService(self.root_dir, settings=self.settings)
        self.risk_engine = RiskEngine(settings=self.settings)
        self.alert_service = AlertService(self.db)

    def update_settings(self, updates: dict[str, Any]) -> dict[str, Any]:
        clean = {k: v for k, v in updates.items() if v is not None and k in DEFAULT_SETTINGS}
        if clean:
            self.db.update_settings(clean)
            self.settings = self.db.get_settings(DEFAULT_SETTINGS)
            self.inference.update_settings(self.settings)
            self.risk_engine.update_settings(self.settings)
        return dict(self.settings)


_container: AppContainer | None = None


def get_container() -> AppContainer:
    global _container
    if _container is None:
        _container = AppContainer()
    return _container


def set_container(container: AppContainer | None) -> None:
    global _container
    _container = container
