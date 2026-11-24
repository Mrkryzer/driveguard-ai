"""EMBERS'26 Comprehensive Performance Benchmark & Unit Test Suite.

Measures actual CPU inference latencies, throughput FPS, and validates
critical mathematical routines (Pinhole distance, TTC, EAR, MAR, Ray-casting).
"""

from __future__ import annotations

import os
from pathlib import Path
import time

import cv2
import numpy as np

# Ensure Ultralytics isolates its runtime settings in workspace to avoid Windows sandbox EPERM
os.environ.setdefault("YOLO_CONFIG_DIR", str(Path(__file__).resolve().parent / ".yolo"))

from core.config_manager import ConfigManager
from modules.drowsiness_detection.eye_analyzer import eye_aspect_ratio, mean_ear
from modules.drowsiness_detection.face_detector import FaceDetector
from modules.drowsiness_detection.yawning_detector import mouth_aspect_ratio
from modules.object_detection.detector import ObjectDetector
from modules.object_detection.distance_estimator import approximate_distance_m, zone_for_distance
from modules.pothole_detection.detector import PotholeDetector
from modules.pothole_detection.speed_analyzer import severity_for_ttc, time_to_reach_s
from modules.window_monitoring.boundary_analyzer import crossed_regions, point_in_polygon
from modules.window_monitoring.pose_detector import PoseDetector


def test_mathematical_algorithms() -> dict:
    print("\n--- 1. Testing Mathematical Formulations ---")
    results = {}

    # 1. Pinhole Distance Estimation
    # Known car width 1.8m, focal length 800px, box width 180px -> distance = 8.0m
    dist = approximate_distance_m(box_width_px=180.0, known_width_m=1.8, focal_length_px=800.0)
    assert dist is not None and abs(dist - 8.0) < 0.01, f"Expected 8.0m, got {dist}"
    print(f"  [PASS] Pinhole Distance: 180px car @ 800px focal = {dist:.2f} m")
    results["pinhole_distance"] = "PASS"

    # 2. Time-To-Collision (TTC)
    # Distance = 20m, Speed = 72 km/h (20 m/s) -> TTC = 1.0s -> DANGER
    ttc = time_to_reach_s(distance_m=20.0, speed_kmh=72.0)
    assert ttc is not None and abs(ttc - 1.0) < 0.01, f"Expected 1.0s, got {ttc}"
    sev = severity_for_ttc(ttc, caution_s=3.0, danger_s=1.5)
    assert sev == "danger", f"Expected danger, got {sev}"
    print(f"  [PASS] Speed-Aware TTC: 20m @ 72km/h = {ttc:.2f}s (Severity: {sev.upper()})")
    results["ttc_calculation"] = "PASS"

    # 3. Eye Aspect Ratio (EAR)
    # Synthetic open eye coordinates: width = 20, height = 7 -> EAR ≈ 0.35
    open_eye = [(10, 20), (15, 17), (25, 17), (30, 20), (25, 24), (15, 24)]
    ear_open = eye_aspect_ratio(open_eye)
    # Synthetic closed eye coordinates: width = 20, height = 2 -> EAR ≈ 0.10
    closed_eye = [(10, 20), (15, 19), (25, 19), (30, 20), (25, 21), (15, 21)]
    ear_closed = eye_aspect_ratio(closed_eye)
    assert ear_open is not None and ear_closed is not None and ear_closed < ear_open
    print(f"  [PASS] Eye Aspect Ratio: Open={ear_open:.3f}, Closed={ear_closed:.3f}")
    results["ear_formulation"] = "PASS"

    # 4. Mouth Aspect Ratio (MAR)
    # Synthetic yawning mouth: width = 30, height = 24 -> MAR = 0.80
    mar_yawn = mouth_aspect_ratio((10, 20), (40, 20), (25, 8), (25, 32))
    assert mar_yawn is not None and mar_yawn >= 0.60
    print(f"  [PASS] Mouth Aspect Ratio: Yawn MAR={mar_yawn:.3f} (Threshold >= 0.60)")
    results["mar_formulation"] = "PASS"

    # 5. Ray-Casting Point-in-Polygon (Jordan curve)
    test_poly = [[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]]
    assert point_in_polygon(0.5, 0.5, test_poly) is True
    assert point_in_polygon(1.5, 0.5, test_poly) is False
    print(f"  [PASS] Ray-Casting Polygon Intrusion: inside=True, outside=False verified")
    results["raycasting_polygon"] = "PASS"

    return results


def benchmark_inference_models(num_warmup: int = 2, num_runs: int = 5) -> dict:
    print("\n--- 2. Benchmarking Neural Model CPU Latency & Throughput ---")
    cfg = ConfigManager(Path("config.yaml")).snapshot()
    benchmarks = {}

    test_frame = np.zeros((480, 640, 3), dtype=np.uint8)

    # 1. Object Detector (YOLOv8n)
    od = ObjectDetector(cfg)
    for _ in range(num_warmup):
        od.detect(test_frame)
    times_od = []
    for _ in range(num_runs):
        t0 = time.perf_counter()
        od.detect(test_frame)
        times_od.append((time.perf_counter() - t0) * 1000.0)
    avg_od = sum(times_od) / len(times_od)
    fps_od = 1000.0 / avg_od if avg_od > 0 else 0
    print(f"  [BENCHMARK] YOLOv8n Obstacle Detection: {avg_od:.1f} ms/frame ({fps_od:.1f} FPS)")
    benchmarks["yolov8n_object"] = {"latency_ms": round(avg_od, 1), "fps": round(fps_od, 1)}

    # 2. Pothole Detector (YOLOv8s RDD2022)
    pd = PotholeDetector(cfg)
    for _ in range(num_warmup):
        pd.detect(test_frame)
    times_pd = []
    for _ in range(num_runs):
        t0 = time.perf_counter()
        pd.detect(test_frame)
        times_pd.append((time.perf_counter() - t0) * 1000.0)
    avg_pd = sum(times_pd) / len(times_pd)
    fps_pd = 1000.0 / avg_pd if avg_pd > 0 else 0
    print(f"  [BENCHMARK] YOLOv8s Road Distress / Pothole: {avg_pd:.1f} ms/frame ({fps_pd:.1f} FPS)")
    benchmarks["yolov8s_pothole"] = {"latency_ms": round(avg_pd, 1), "fps": round(fps_pd, 1)}

    # 3. Face Landmarker (MediaPipe Tasks)
    fd = FaceDetector(cfg)
    for _ in range(num_warmup):
        fd.analyze(test_frame)
    times_fd = []
    for _ in range(num_runs):
        t0 = time.perf_counter()
        fd.analyze(test_frame)
        times_fd.append((time.perf_counter() - t0) * 1000.0)
    avg_fd = sum(times_fd) / len(times_fd)
    fps_fd = 1000.0 / avg_fd if avg_fd > 0 else 0
    print(f"  [BENCHMARK] MediaPipe FaceLandmarker (468 points): {avg_fd:.1f} ms/frame ({fps_fd:.1f} FPS)")
    benchmarks["mediapipe_face"] = {"latency_ms": round(avg_fd, 1), "fps": round(fps_fd, 1)}

    # 4. Pose Landmarker (MediaPipe Tasks)
    pod = PoseDetector(cfg)
    for _ in range(num_warmup):
        pod.analyze(test_frame)
    times_pod = []
    for _ in range(num_runs):
        t0 = time.perf_counter()
        pod.analyze(test_frame)
        times_pod.append((time.perf_counter() - t0) * 1000.0)
    avg_pod = sum(times_pod) / len(times_pod)
    fps_pod = 1000.0 / avg_pod if avg_pod > 0 else 0
    print(f"  [BENCHMARK] MediaPipe PoseLandmarker (33 joints): {avg_pod:.1f} ms/frame ({fps_pod:.1f} FPS)")
    benchmarks["mediapipe_pose"] = {"latency_ms": round(avg_pod, 1), "fps": round(fps_pod, 1)}

    return benchmarks


def main():
    print("=" * 65)
    print("EMBERS'26 DRIVEGUARD AI — TECHNICAL BENCHMARK & TEST SUITE")
    print("=" * 65)

    math_results = test_mathematical_algorithms()
    benchmarks = benchmark_inference_models()

    print("\n" + "=" * 65)
    print("BENCHMARK SUMMARY REPORT FOR JURY EVALUATION:")
    print("=" * 65)
    all_math_pass = all(v == "PASS" for v in math_results.values())
    print(f"  Mathematical Principles Verification: {'ALL PASSED' if all_math_pass else 'FAILED'}")
    print(f"  YOLOv8n Obstacle Detection Latency   : {benchmarks['yolov8n_object']['latency_ms']} ms ({benchmarks['yolov8n_object']['fps']} FPS)")
    print(f"  YOLOv8s Pothole Distress Latency     : {benchmarks['yolov8s_pothole']['latency_ms']} ms ({benchmarks['yolov8s_pothole']['fps']} FPS)")
    print(f"  MediaPipe 468-pt Face Mesh Latency   : {benchmarks['mediapipe_face']['latency_ms']} ms ({benchmarks['mediapipe_face']['fps']} FPS)")
    print(f"  MediaPipe 33-joint Pose Mesh Latency : {benchmarks['mediapipe_pose']['latency_ms']} ms ({benchmarks['mediapipe_pose']['fps']} FPS)")
    print("=" * 65)
    print("ALL TESTS AND BENCHMARKS EXECUTED SUCCESSFULLY!")
    print("=" * 65)


if __name__ == "__main__":
    main()
