"""End-to-end automated tests for DriveGuard AI FastAPI backend & AI detection modules."""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))
os.environ.setdefault("YOLO_CONFIG_DIR", str(ROOT_DIR / ".yolo"))

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

from backend.core_container import AppContainer, set_container
from backend.main import create_app


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    tmp_path = tmp_path_factory.mktemp("dms_suite")
    test_db = tmp_path / "test_dms.db"
    container = AppContainer(root_dir=ROOT_DIR, db_path=test_db)
    set_container(container)
    app = create_app()
    with TestClient(app) as tc:
        yield tc, container
    set_container(None)


def test_health_and_models_endpoints(client):
    tc, _ = client
    res = tc.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["models_loaded"] >= 2

    m_res = tc.get("/api/models")
    assert m_res.status_code == 200
    models = m_res.json()["models"]
    ids = {m["id"]: m for m in models}
    assert ids["mediapipe_face_landmarker"]["loaded"] is True
    assert ids["yolov8n_cabin_phone"]["loaded"] is True


def test_session_lifecycle_and_analytics(client):
    tc, _ = client
    create_res = tc.post("/api/sessions", json={"driver_id": "DRV-001", "vehicle_type": "car"})
    assert create_res.status_code == 200
    sid = create_res.json()["id"]

    list_res = tc.get("/api/sessions")
    assert list_res.status_code == 200
    assert any(s["id"] == sid for s in list_res.json()["sessions"])

    get_res = tc.get(f"/api/sessions/{sid}")
    assert get_res.status_code == 200
    assert get_res.json()["status"] == "ACTIVE"

    stop_res = tc.post(f"/api/sessions/{sid}/stop", json={"duration_seconds": 12.5})
    assert stop_res.status_code == 200
    assert stop_res.json()["status"] == "COMPLETED"

    rep_res = tc.get(f"/api/sessions/{sid}/report")
    assert rep_res.status_code == 200
    assert rep_res.json()["session"]["id"] == sid

    ana_res = tc.get("/api/analytics/summary")
    assert ana_res.status_code == 200
    assert ana_res.json()["total_sessions"] >= 1


def test_websocket_frame_processing_and_unified_schema(client):
    tc, _ = client
    sid = tc.post("/api/sessions", json={"vehicle_type": "car"}).json()["id"]

    # Read a real face frame from sample_cabin.mp4
    cap = cv2.VideoCapture(str(ROOT_DIR / "mobile" / "sample_cabin.mp4"))
    ret, frame = cap.read()
    cap.release()
    assert ret and frame is not None

    ok, buf = cv2.imencode(".jpg", frame)
    assert ok

    with tc.websocket_connect(f"/ws/monitor/{sid}") as ws:
        ws.send_bytes(buf.tobytes())
        msg = ws.receive_json()

    assert msg["session_id"] == sid
    assert msg["driver_status"] in ("NORMAL", "WARNING", "CRITICAL")
    assert isinstance(msg["detections"], list)
    assert "inference_ms" in msg["metrics"]
    assert "fps" in msg["metrics"]
    assert msg["telemetry"]["face_detected"] is True
    assert msg["telemetry"]["ear"] is not None


def test_blink_vs_prolonged_closure_yawn_looking_away_and_phone_risk(client):
    _, container = client
    risk = container.risk_engine

    # 1. Normal eyes open
    res_open = risk.evaluate(
        "S-TEST",
        face_res={"face_detected": True, "ear": 0.31, "mar": 0.28, "closed_duration_s": 0.0, "yawn_duration_s": 0.0, "perclos_pct": 0.0, "head_pose": {"pitch": 0.0, "yaw": 0.0, "nod_detected": False}},
        phone_detections=[],
        now=10.0,
    )
    assert res_open["driver_status"] == "NORMAL"
    assert len(res_open["active_events"]) == 0

    # 2. Brief blink (0.2s < ear_close_seconds) -> must stay NORMAL
    res_blink = risk.evaluate(
        "S-TEST",
        face_res={"face_detected": True, "ear": 0.16, "mar": 0.28, "closed_duration_s": 0.2, "yawn_duration_s": 0.0, "perclos_pct": 2.0, "head_pose": {"pitch": 0.0, "yaw": 0.0, "nod_detected": False}},
        phone_detections=[],
        now=10.2,
    )
    assert res_blink["driver_status"] == "NORMAL"

    # 3. Prolonged eye closure (>= 0.9s) -> CRITICAL
    res_sleep = risk.evaluate(
        "S-TEST",
        face_res={"face_detected": True, "ear": 0.15, "mar": 0.28, "closed_duration_s": 1.1, "yawn_duration_s": 0.0, "perclos_pct": 30.0, "head_pose": {"pitch": 0.0, "yaw": 0.0, "nod_detected": False}},
        phone_detections=[],
        now=11.1,
    )
    assert res_sleep["driver_status"] == "CRITICAL"
    assert any(e["event_type"] == "PROLONGED_EYE_CLOSURE" for e in res_sleep["active_events"])

    # 4. Yawning (>= 0.9s)
    res_yawn = risk.evaluate(
        "S-YAWN",
        face_res={"face_detected": True, "ear": 0.29, "mar": 0.72, "closed_duration_s": 0.0, "yawn_duration_s": 1.1, "perclos_pct": 0.0, "head_pose": {"pitch": 0.0, "yaw": 0.0, "nod_detected": False}},
        phone_detections=[],
        now=20.0,
    )
    assert res_yawn["driver_status"] == "WARNING"
    assert any(e["event_type"] == "YAWNING" for e in res_yawn["active_events"])

    # 5. Looking away (> 24 deg yaw for >= 1.5s)
    risk.evaluate(
        "S-AWAY",
        face_res={"face_detected": True, "ear": 0.29, "mar": 0.30, "closed_duration_s": 0.0, "yawn_duration_s": 0.0, "perclos_pct": 0.0, "head_pose": {"pitch": 0.0, "yaw": 34.0, "nod_detected": False}},
        phone_detections=[],
        now=30.0,
    )
    res_away = risk.evaluate(
        "S-AWAY",
        face_res={"face_detected": True, "ear": 0.29, "mar": 0.30, "closed_duration_s": 0.0, "yawn_duration_s": 0.0, "perclos_pct": 0.0, "head_pose": {"pitch": 0.0, "yaw": 35.0, "nod_detected": False}},
        phone_detections=[],
        now=31.7,
    )
    assert res_away["driver_status"] == "WARNING"
    assert any(e["event_type"] == "DISTRACTION" for e in res_away["active_events"])

    # 6. Sustained phone detection (>= 0.35s) + real ObjectDetector.detect_cabin_objects smoke check
    blank = np.zeros((320, 320, 3), dtype=np.uint8)
    assert container.inference.object_detector.detect_cabin_objects(blank) == []

    risk.evaluate(
        "S-PHONE",
        face_res={"face_detected": True, "ear": 0.30, "mar": 0.28, "closed_duration_s": 0.0, "yawn_duration_s": 0.0, "perclos_pct": 0.0, "head_pose": {"pitch": 0.0, "yaw": 0.0, "nod_detected": False}},
        phone_detections=[{"confidence": 0.82, "box": [10, 10, 80, 120]}],
        now=40.0,
    )
    res_phone = risk.evaluate(
        "S-PHONE",
        face_res={"face_detected": True, "ear": 0.30, "mar": 0.28, "closed_duration_s": 0.0, "yawn_duration_s": 0.0, "perclos_pct": 0.0, "head_pose": {"pitch": 0.0, "yaw": 0.0, "nod_detected": False}},
        phone_detections=[{"confidence": 0.85, "box": [10, 10, 80, 120]}],
        now=40.5,
    )
    assert res_phone["driver_status"] == "CRITICAL"
    assert any(e["event_type"] == "PHONE_USAGE" for e in res_phone["active_events"])
