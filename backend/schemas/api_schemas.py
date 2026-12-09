"""Pydantic schemas for DriveGuard AI REST & WebSocket contracts."""

from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, Field


class SessionCreateRequest(BaseModel):
    driver_id: str = "DRV-001"
    driver_name: str = "Primary Driver"
    vehicle_type: str = "car"
    camera_label: str = "Front Facing Camera"


class SessionStopRequest(BaseModel):
    duration_seconds: float | None = None


class SettingsUpdateRequest(BaseModel):
    ear_threshold: float | None = Field(default=None, ge=0.12, le=0.35)
    ear_close_seconds: float | None = Field(default=None, ge=0.3, le=4.0)
    mar_threshold: float | None = Field(default=None, ge=0.35, le=0.95)
    yawn_seconds: float | None = Field(default=None, ge=0.4, le=4.0)
    yaw_threshold_deg: float | None = Field(default=None, ge=10.0, le=55.0)
    phone_detection_enabled: bool | None = None
    phone_confidence_threshold: float | None = Field(default=None, ge=0.15, le=0.9)
    audio_alerts_enabled: bool | None = None
    save_snapshots_on_critical: bool | None = None
    target_send_fps: int | None = Field(default=None, ge=2, le=20)


class DetectionItem(BaseModel):
    type: str
    label: str
    status: str
    confidence: float
    bbox: list[float] | None = None
    details: dict[str, Any] = Field(default_factory=dict)


class UnifiedFrameResponse(BaseModel):
    session_id: str
    timestamp: str
    driver_status: Literal["NORMAL", "WARNING", "CRITICAL"]
    detections: list[DetectionItem] = Field(default_factory=list)
    metrics: dict[str, Any] = Field(default_factory=dict)
    telemetry: dict[str, Any] = Field(default_factory=dict)
    alert: dict[str, Any] | None = None
    risk: dict[str, Any] = Field(default_factory=dict)
