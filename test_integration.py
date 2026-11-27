"""Comprehensive end-to-end test suite for DriveGuard AI platform."""

from __future__ import annotations

import sys
import time
from pathlib import Path
import numpy as np
import cv2

print("=" * 60)
print("DRIVEGUARD AI — FULL SYSTEM INTEGRATION TEST SUITE")
print("=" * 60)

# 1. Config & Vehicle Profiles
print("\n[TEST 1] Testing ConfigManager and VehicleManager...")
from core.config_manager import ConfigManager
from core.vehicle_manager import VehicleManager

cfg_mgr = ConfigManager(Path("config.yaml"))
vm = VehicleManager(cfg_mgr)
profiles = vm.profiles()
assert len(profiles) == 4, f"Expected 4 profiles, found {len(profiles)}"
active = vm.active()
print(f"  Active profile: {active['label']} ({active['id']})")
print(f"  Active modules: {active['modules']}")
print("  PASSED")

# 2. Database & EventManager
print("\n[TEST 2] Testing SQLite Database and EventManager...")
from database.db import Database
from core.event_manager import EventManager

db = Database(Path("data/driveguard.db"))
db.initialize()
em = EventManager(db)
em.sync_profiles(profiles)

initial_counts = em.counts()
print(f"  Current DB record counts: {initial_counts}")

test_id = em.log_detection(
    hazard_type="test_vehicle",
    confidence=0.88,
    vehicle_profile=active["id"],
    severity="caution",
    latitude=12.9716,
    longitude=77.5946,
    details={"test": True},
)
assert test_id > 0, "Failed to insert test detection"
print(f"  Logged test detection event #{test_id}")
recent = em.recent(limit=5)
assert len(recent) > 0, "Recent query returned no records"
print(f"  Recent event check passed ({len(recent)} items)")
print("  PASSED")

# 3. Object Detector
print("\n[TEST 3] Testing ObjectDetector (YOLOv8 + Distance)...")
from modules.object_detection.detector import ObjectDetector

obj_det = ObjectDetector(cfg_mgr.snapshot())
ready, reason = obj_det.ready()
print(f"  ObjectDetector ready: {ready} ({reason})")
assert ready, f"Object detector failed to report ready: {reason}"

blank_frame = np.zeros((480, 640, 3), dtype=np.uint8)
objs = obj_det.detect(blank_frame)
assert isinstance(objs, list), "Expected list output from detect()"
print(f"  Detection inference on blank test frame succeeded ({len(objs)} objects)")
print("  PASSED")

# 4. Pothole Detector
print("\n[TEST 4] Testing PotholeDetector (YOLOv8 Road Distress + Speed TTC)...")
from modules.pothole_detection.detector import PotholeDetector

pothole_det = PotholeDetector(cfg_mgr.snapshot())
ready, reason = pothole_det.ready()
print(f"  PotholeDetector ready: {ready} ({reason})")
assert ready, f"Pothole detector failed to report ready: {reason}"

potholes = pothole_det.detect(blank_frame, speed_kmh=45.0)
assert isinstance(potholes, list), "Expected list output from detect()"
print(f"  Pothole inference on blank test frame succeeded ({len(potholes)} potholes)")
print("  PASSED")

# 5. Face Detector (MediaPipe Tasks FaceLandmarker)
print("\n[TEST 5] Testing FaceDetector (MediaPipe Tasks EAR/MAR)...")
from modules.drowsiness_detection.face_detector import FaceDetector

face_det = FaceDetector(cfg_mgr.snapshot())
ready, reason = face_det.ready()
print(f"  FaceDetector ready: {ready} ({reason})")
assert ready, f"Face detector failed to report ready: {reason}"

face_res = face_det.analyze(blank_frame)
assert "face_detected" in face_res
assert "ear" in face_res
assert "mar" in face_res
print(f"  Face analyze on blank frame: face_detected={face_res['face_detected']}")
print("  PASSED")

# 6. Pose Detector (MediaPipe Tasks PoseLandmarker)
print("\n[TEST 6] Testing PoseDetector (MediaPipe Tasks Window Intrusion)...")
from modules.window_monitoring.pose_detector import PoseDetector

pose_det = PoseDetector(cfg_mgr.snapshot())
ready, reason = pose_det.ready()
print(f"  PoseDetector ready: {ready} ({reason})")
assert ready, f"Pose detector failed to report ready: {reason}"

pose_res = pose_det.analyze(blank_frame)
assert isinstance(pose_res, list)
print(f"  Pose analyze on blank frame: intrusions={len(pose_res)}")

# Verify passenger intrusion detections on cabin test video
cap_test = cv2.VideoCapture("mobile/sample_cabin.mp4")
cap_test.set(cv2.CAP_PROP_POS_FRAMES, 65)
ret_hand, f_hand = cap_test.read()
if ret_hand and f_hand is not None:
    hand_hazards = pose_det.analyze(f_hand)
    assert any(h["hazard_type"] == "window_hand" for h in hand_hazards), "Failed to detect hand intrusion!"
    print(f"  Passenger Hand Intrusion verified: {hand_hazards[0]['hazard_type']} in {hand_hazards[0]['region']}")

cap_test.set(cv2.CAP_PROP_POS_FRAMES, 105)
ret_head, f_head = cap_test.read()
if ret_head and f_head is not None:
    head_hazards = pose_det.analyze(f_head)
    assert any(h["hazard_type"] == "window_head" for h in head_hazards), "Failed to detect head intrusion!"
    print(f"  Passenger Head Intrusion verified: {head_hazards[0]['hazard_type']} in {head_hazards[0]['region']}")
cap_test.release()
print("  PASSED")

# 7. AlertManager & Local Snapshots
print("\n[TEST 7] Testing AlertManager and Snapshot Writer...")
from alerts.voice_alert import VoiceAlert
from alerts.alert_manager import AlertManager

voice = VoiceAlert()
alerts = AlertManager(voice, em)

# Test dispatching a simulated danger hazard with snapshot
test_frame = np.ones((480, 640, 3), dtype=np.uint8) * 128
cv2.putText(test_frame, "TEST INCIDENT SNAPSHOT", (50, 240), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 2)

dispatched = alerts.dispatch_hazard(
    hazard_type="test_hazard",
    severity="danger",
    vehicle_profile=active["id"],
    cooldown_s=0.1,
    voice_enabled=False,  # Don't play loud audio in automated test
    confidence=0.95,
    frame=test_frame,
    gps={"latitude": 12.9716, "longitude": 77.5946, "mode": "simulated"},
)
assert dispatched, "AlertManager failed to dispatch hazard"
recent_check = em.recent(limit=1, severity="danger")
assert len(recent_check) > 0
print(f"  Dispatched and stored incident #{recent_check[0]['id']} with snapshot: {recent_check[0]['snapshot_path']}")
if recent_check[0]["snapshot_path"]:
    assert Path(recent_check[0]["snapshot_path"]).exists(), "Snapshot file does not exist on disk"
    print("  Snapshot verified on disk!")
print("  PASSED")

# 8. Central SafetyEngine Full Pipeline
print("\n[TEST 8] Testing Central SafetyEngine Orchestration...")
from core.engine import SafetyEngine

engine = SafetyEngine(cfg_mgr, alerts=alerts)
mod_rows = engine.module_rows()
print("  Engine Module Status:")
for r in mod_rows:
    print(f"    - {r['name']}: enabled={r['enabled']}, ready={r['ready']} ({r['reason']})")
    if r["enabled"]:
        assert r["ready"], f"Expected enabled module {r['name']} to be ready!"

# Test processing pipeline
fwd_annotated, fwd_hazards = engine._process_forward(test_frame)
assert fwd_annotated is not None
assert fwd_annotated.shape == test_frame.shape
print(f"  Processed forward frame: shape={fwd_annotated.shape}, hazards={len(fwd_hazards)}")

cab_annotated, cab_hazards = engine._process_cabin(test_frame)
assert cab_annotated is not None
assert cab_annotated.shape == test_frame.shape
print(f"  Processed cabin frame: shape={cab_annotated.shape}, hazards={len(cab_hazards)}")
print("  PASSED")

# Cleanup test records
em.clear_history(delete_snapshots=True)
print("  Test database records & snapshots cleaned.")

print("\n" + "=" * 60)
print("ALL 8 SYSTEM INTEGRATION TESTS PASSED PERFECTLY!")
print("=" * 60)

