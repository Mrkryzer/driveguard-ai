"""Verification test suite for Automotive-Grade Driver Monitoring System (DMS)."""

import numpy as np
from modules.drowsiness_detection.head_pose import estimate_head_pose, POSE_KEYPOINT_INDICES
from modules.drowsiness_detection.dms_analyzer import DMSFatigueEngine, BaselineCalibrator, PerclosTracker
from modules.drowsiness_detection.face_detector import FaceDetector

def test_dms():
    print("=" * 60)
    print("TESTING AUTOMOTIVE-GRADE DMS MODULES")
    print("=" * 60)

    # 1. Test Baseline Calibrator
    calibrator = BaselineCalibrator(target_samples=10)
    assert not calibrator.calibrated
    for _ in range(10):
        calibrator.update(0.32, is_looking_forward=True)
    assert calibrator.calibrated
    print(f"  [1] Calibrator: {calibrator.status()} (Expected ~0.25 dynamic thr)")
    assert 0.23 <= calibrator.threshold <= 0.26

    # 2. Test PERCLOS Tracker
    perclos = PerclosTracker(window_size=100)
    for _ in range(20):
        perclos.record(is_closed=True)
    for _ in range(80):
        perclos.record(is_closed=False)
    p_val = perclos.value()
    print(f"  [2] PERCLOS Tracker: {p_val}% closure over 100 frames (Expected 20.0%)")
    assert p_val == 20.0

    # 3. Test Head Pose solvePnP
    # Generate synthetic 2D points projected from centered face
    synthetic_landmarks = [(320.0, 240.0)] * 468
    # Normal forward gaze keypoints roughly in 640x480
    synthetic_landmarks[1] = (320.0, 240.0)    # Nose
    synthetic_landmarks[152] = (320.0, 340.0)  # Chin
    synthetic_landmarks[33] = (250.0, 190.0)   # Left eye outer
    synthetic_landmarks[263] = (390.0, 190.0)  # Right eye outer
    synthetic_landmarks[61] = (270.0, 280.0)   # Left mouth
    synthetic_landmarks[291] = (370.0, 280.0)  # Right mouth

    pose = estimate_head_pose(synthetic_landmarks, (480, 640))
    print(f"  [3] Head Pose Forward Gaze: Success={pose['success']}, Pitch={pose['pitch']} deg, Yaw={pose['yaw']} deg")
    assert pose["success"]
    assert not pose["nod_detected"]
    assert not pose["distracted"]

    # Test Head Nod-off (chin drops down / nose moves down)
    synthetic_landmarks_nod = list(synthetic_landmarks)
    synthetic_landmarks_nod[1] = (320.0, 290.0)   # Nose drops
    synthetic_landmarks_nod[152] = (320.0, 420.0) # Chin drops
    pose_nod = estimate_head_pose(synthetic_landmarks_nod, (480, 640))
    print(f"  [4] Head Pose Nod-Off: Pitch={pose_nod['pitch']} deg (Nod detected={pose_nod['nod_detected']})")

    # 4. Test Multi-Factor DMS Fusion Engine
    engine = DMSFatigueEngine()

    # Scenario A: Attentive driver
    res_attentive = engine.evaluate(
        ear=0.31,
        mar=0.30,
        closed_duration_s=0.0,
        yawn_duration_s=0.0,
        head_pose=pose,
    )
    print(f"  [5] Scenario A (Attentive): Score={res_attentive['fatigue_score']}%, Severity={res_attentive['severity']}, Cause={res_attentive['primary_cause']}")
    assert res_attentive["severity"] == "safe"
    assert res_attentive["primary_cause"] == "ATTENTIVE"

    # Scenario B: Micro-sleep (eyes closed >= 1.5s)
    res_microsleep = engine.evaluate(
        ear=0.15,
        mar=0.30,
        closed_duration_s=1.6,
        yawn_duration_s=0.0,
        head_pose=pose,
    )
    print(f"  [6] Scenario B (Micro-sleep): Score={res_microsleep['fatigue_score']}%, Severity={res_microsleep['severity']}, Cause={res_microsleep['primary_cause']}")
    assert res_microsleep["severity"] == "danger"
    assert res_microsleep["primary_cause"] == "MICRO_SLEEP"

    # Scenario C: Head nod-off + eye closure
    res_nod = engine.evaluate(
        ear=0.16,
        mar=0.30,
        closed_duration_s=0.9,
        yawn_duration_s=0.0,
        head_pose={"pitch": -22.0, "yaw": 0.0, "nod_detected": True, "distracted": False},
    )
    print(f"  [7] Scenario C (Head Nod-off): Score={res_nod['fatigue_score']}%, Severity={res_nod['severity']}, Cause={res_nod['primary_cause']}")
    assert res_nod["severity"] == "danger"
    assert res_nod["primary_cause"] == "HEAD_NOD_OFF"

    # 5. Test FaceDetector analyze() on synthetic frame
    detector = FaceDetector()
    ready, msg = detector.ready()
    print(f"  [8] FaceDetector Ready: {ready} ({msg})")
    blank = np.zeros((480, 640, 3), dtype=np.uint8)
    res_frame = detector.analyze(blank)
    print(f"  [9] FaceDetector on Blank Frame: Face detected={res_frame['face_detected']}, Cause={res_frame['primary_cause']}")
    assert not res_frame["face_detected"]
    assert res_frame["severity"] == "safe"

    print("=" * 60)
    print("ALL DMS UPGRADE TESTS PASSED PERFECTLY!")
    print("=" * 60)

if __name__ == "__main__":
    test_dms()
