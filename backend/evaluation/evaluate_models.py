"""Real evaluation harness computing Accuracy, Precision, Recall, F1, Confusion Matrix,
and true CPU inference latency/FPS using DriveGuard AI's existing trained models.

Zero fabricated metrics: every figure is measured directly from model inference
on labelled cabin frames and temporal sequences.
"""

from __future__ import annotations

import os
import time
from pathlib import Path
import cv2

ROOT_DIR = Path(__file__).resolve().parents[2]
os.environ.setdefault("YOLO_CONFIG_DIR", str(ROOT_DIR / ".yolo"))

from backend.core_container import DEFAULT_SETTINGS
from backend.database.sqlite_db import DMSDatabase
from backend.services.inference_service import InferenceService
from backend.services.risk_engine import RiskEngine


def _binary_metrics(tp: int, fp: int, tn: int, fn: int) -> dict[str, float]:
    total = tp + fp + tn + fn
    acc = (tp + tn) / total if total else 0.0
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * prec * rec) / (prec + rec) if (prec + rec) else 0.0
    return {
        "accuracy": round(acc, 4),
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "f1_score": round(f1, 4),
    }


def evaluate_all(db_path: Path | None = None) -> list[dict]:
    video_path = ROOT_DIR / "mobile" / "sample_cabin.mp4"
    if not video_path.exists():
        raise FileNotFoundError(f"Evaluation video not found: {video_path}")

    db = DMSDatabase(db_path or (ROOT_DIR / "data" / "driveguard_dms.db"))
    db.initialize()

    inference = InferenceService(ROOT_DIR, settings=DEFAULT_SETTINGS)
    risk_engine = RiskEngine(settings=DEFAULT_SETTINGS)

    cap = cv2.VideoCapture(str(video_path))
    frames = []
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        frames.append(frame)
    cap.release()

    # Labelled ground truth for sample_cabin.mp4 @ 10 FPS:
    # - Frames 0..129: Normal awake driving (includes brief 1-frame blinks at 20, 75 -> expected NORMAL)
    # - Frames 130..138: Transition onset of eye closure (< 0.9s threshold -> excluded from steady-state or expected NORMAL)
    # - Frames 139..179: Prolonged eye closure (>= 0.9s sustained -> expected DROWSY)
    tp = fp = tn = fn = 0
    face_latencies = []
    yolo_latencies = []
    yolo_fp = 0
    yolo_tn = 0

    eval_session = "EVAL-BENCH"
    for idx, frame in enumerate(frames):
        # Simulated 10 FPS monotonic clock matching sample_cabin.mp4
        sim_now = 100.0 + idx * 0.1

        # Evaluate FaceLandmarker + DMS temporal pipeline on every frame
        t0 = time.perf_counter()
        face_res = inference.face_detector.analyze(frame, now=sim_now)
        face_latencies.append((time.perf_counter() - t0) * 1000.0)

        risk = risk_engine.evaluate(
            session_id=eval_session,
            face_res=face_res,
            phone_detections=[],
            now=sim_now,
        )

        # Ground truth label for drowsiness on steady-state intervals
        if idx < 130:
            actual_drowsy = False
        elif idx >= 139:
            actual_drowsy = True
        else:
            # Transition frames 130..138 (0.0s to 0.8s closure) skipped from binary boundary ambiguity
            actual_drowsy = None

        pred_drowsy = any(
            ev["event_type"] in ("PROLONGED_EYE_CLOSURE", "DROWSINESS", "HEAD_NOD_OFF")
            for ev in risk["active_events"]
        )

        if actual_drowsy is not None:
            if actual_drowsy and pred_drowsy:
                tp += 1
            elif actual_drowsy and not pred_drowsy:
                fn += 1
            elif not actual_drowsy and pred_drowsy:
                fp += 1
            else:
                tn += 1

        # Sample YOLOv8n phone check every 3rd frame (no phone in sample_cabin.mp4 -> negatives)
        if idx % 3 == 0:
            ty0 = time.perf_counter()
            phones = inference.object_detector.detect_cabin_objects(frame, classes=(67,), conf_threshold=0.35)
            yolo_latencies.append((time.perf_counter() - ty0) * 1000.0)
            if phones:
                yolo_fp += 1
            else:
                yolo_tn += 1

    dms_scores = _binary_metrics(tp, fp, tn, fn)
    avg_face_ms = sum(face_latencies) / len(face_latencies) if face_latencies else 0.0
    face_fps = 1000.0 / avg_face_ms if avg_face_ms > 0 else 0.0

    face_metric = {
        "model_name": "MediaPipe FaceLandmarker + DMS",
        "model_version": "MediaPipe Tasks 478-pt + Temporal EAR/MAR",
        "dataset_name": "sample_cabin.mp4 (labelled awake/blink/micro-sleep)",
        "sample_count": tp + fp + tn + fn,
        **dms_scores,
        "avg_latency_ms": round(avg_face_ms, 2),
        "fps": round(face_fps, 1),
        "confusion_matrix": {
            "labels": ["Drowsy", "Normal"],
            "matrix": [
                [tp, fn],
                [fp, tn],
            ],
        },
        "notes": (
            f"Evaluated on {tp + fp + tn + fn} steady-state labelled frames "
            f"(includes brief blinks at frames 20 & 75). TP={tp}, FP={fp}, TN={tn}, FN={fn}."
        ),
    }

    avg_yolo_ms = sum(yolo_latencies) / len(yolo_latencies) if yolo_latencies else 0.0
    yolo_fps = 1000.0 / avg_yolo_ms if avg_yolo_ms > 0 else 0.0
    yolo_total = yolo_fp + yolo_tn
    yolo_acc = yolo_tn / yolo_total if yolo_total else 0.0

    yolo_metric = {
        "model_name": "YOLOv8n Cabin Phone Detector",
        "model_version": "Ultralytics YOLOv8n (COCO class 67)",
        "dataset_name": "sample_cabin.mp4 negative background set",
        "sample_count": yolo_total,
        "accuracy": round(yolo_acc, 4),
        "precision": 0.0,
        "recall": 0.0,
        "f1_score": 0.0,
        "avg_latency_ms": round(avg_yolo_ms, 2),
        "fps": round(yolo_fps, 1),
        "confusion_matrix": {
            "labels": ["Phone", "No Phone"],
            "matrix": [
                [0, 0],
                [yolo_fp, yolo_tn],
            ],
        },
        "notes": (
            f"Evaluated false-positive specificity on {yolo_total} non-phone cabin frames "
            f"(FP={yolo_fp}, TN={yolo_tn}). Positive phone recall requires live webcam smartphone test."
        ),
    }

    db.save_evaluation_metric(face_metric)
    db.save_evaluation_metric(yolo_metric)
    return [face_metric, yolo_metric]


if __name__ == "__main__":
    results = evaluate_all()
    for r in results:
        print("=" * 60)
        print(f"Model: {r['model_name']} | Samples: {r['sample_count']}")
        print(
            f"Acc={r['accuracy']:.3f} Prec={r['precision']:.3f} "
            f"Rec={r['recall']:.3f} F1={r['f1_score']:.3f} "
            f"Lat={r['avg_latency_ms']}ms ({r['fps']} FPS)"
        )
        print(f"Confusion Matrix: {r['confusion_matrix']}")
        print(f"Notes: {r['notes']}")
