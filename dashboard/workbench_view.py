"""EMBERS'26 AI Module Diagnostic Workbench & Deep-Dive Inspector.

Provides isolated single-module testing, real measured inference latency,
confidence scores, bounding box geometries, and architectural verification.
"""

from __future__ import annotations

import os
from pathlib import Path
import time

import cv2
import numpy as np
import pandas as pd
import streamlit as st

# Ensure Ultralytics isolates its runtime settings in workspace to avoid Windows sandbox EPERM
os.environ.setdefault("YOLO_CONFIG_DIR", str(Path(__file__).resolve().parents[1] / ".yolo"))

from dashboard.styles import header, note
from modules.drowsiness_detection.face_detector import FaceDetector
from modules.object_detection.detector import ObjectDetector
from modules.pothole_detection.detector import PotholeDetector
from modules.window_monitoring.pose_detector import PoseDetector
from utils.helpers import draw_polygon


def render(ctx) -> None:
    header(
        "Module Diagnostic Workbench",
        "Perform isolated model evaluations, verify inference latency, test custom media, and review mathematical formulations.",
    )

    module_tabs = st.tabs([
        "🚗 Object Detection & Tracking",
        "🕳️ Road Distress & Pothole (TTC)",
        "😴 Driver Drowsiness (EAR/MAR)",
        "🪟 Passenger Window Intrusion",
    ])

    with module_tabs[0]:
        _render_object_workbench(ctx)

    with module_tabs[1]:
        _render_pothole_workbench(ctx)

    with module_tabs[2]:
        _render_drowsiness_workbench(ctx)

    with module_tabs[3]:
        _render_window_workbench(ctx)


# -----------------------------------------------------------------------------
# 1. Object Detection Workbench
# -----------------------------------------------------------------------------
def _render_object_workbench(ctx) -> None:
    st.subheader("Surrounding Obstacle Detection & Optical Distance Estimation")

    col_cfg, col_math = st.columns([1, 1])
    with col_cfg:
        st.markdown(
            """
            <div class='dg-note'>
                <strong>Model Architecture:</strong> YOLOv8n (nano, 3.2M params)<br>
                <strong>Tracking Backend:</strong> ByteTrack (Hungarian association + Kalman filter)<br>
                <strong>Distance Model:</strong> Monocular pin-hole focal length geometry
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col_math:
        st.markdown(
            """
            <div class='dg-note'>
                <strong>Pinhole Distance Estimation:</strong><br>
                <code>d = (W_known × f) / w_box</code><br>
                Where <code>W_known</code> is the physical object width prior (e.g. Car=1.8m, Bus=2.5m, Person=0.5m),
                <code>f</code> is camera focal length (px), and <code>w_box</code> is bounding box pixel width.
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Input Selection
    input_source = st.radio(
        "Select Input Source",
        ["Verified Competition Demo Asset", "Upload Custom Image", "Webcam Snapshot"],
        key="od_src_radio",
        horizontal=True,
    )

    image_bgr = None
    if input_source == "Verified Competition Demo Asset":
        sample_path = Path("demo_assets/sample_road_objects.jpg")
        if sample_path.exists():
            image_bgr = cv2.imread(str(sample_path))
        else:
            st.error(f"Sample asset not found at {sample_path}.")
    elif input_source == "Upload Custom Image":
        uploaded = st.file_uploader("Upload road image (.jpg, .png)", type=["jpg", "jpeg", "png"], key="od_file")
        if uploaded is not None:
            file_bytes = np.asarray(bytearray(uploaded.read()), dtype=np.uint8)
            image_bgr = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)
    else:
        cam_shot = st.camera_input("Take a snapshot with webcam", key="od_cam")
        if cam_shot is not None:
            file_bytes = np.asarray(bytearray(cam_shot.read()), dtype=np.uint8)
            image_bgr = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)

    if image_bgr is None:
        note("Select or provide an input frame above to benchmark the YOLOv8 object detector.")
        return

    # Diagnostic controls
    c1, c2, c3 = st.columns(3)
    with c1:
        conf_thresh = st.slider("Confidence Threshold", 0.15, 0.90, 0.40, 0.05, key="od_conf")
    with c2:
        focal_px = st.slider("Focal Length Calibration (px)", 400.0, 1600.0, 800.0, 50.0, key="od_focal")
    with c3:
        crit_dist = st.slider("Critical Collision Distance (m)", 5.0, 40.0, 20.0, 1.0, key="od_crit")

    if st.button("⚡ Run Object Detector Inference", type="primary", key="od_run_btn"):
        detector = ctx.engine.object_detector
        detector.conf_threshold = conf_thresh
        detector.focal_length_px = focal_px
        detector.critical_distance_m = crit_dist

        t_start = time.perf_counter()
        detections = detector.detect(image_bgr)
        elapsed_ms = round((time.perf_counter() - t_start) * 1000.0, 1)

        # Annotated image
        vis = image_bgr.copy()
        for det in detections:
            x1, y1, x2, y2 = [int(v) for v in det["box"]]
            sev = det["severity"]
            color = (0, 0, 255) if sev == "danger" else ((0, 215, 255) if sev == "caution" else (0, 255, 0))
            cv2.rectangle(vis, (x1, y1), (x2, y2), color, 2)
            dist_str = f"{det['distance_m']}m" if det["distance_m"] else "~"
            label = f"{det['class_name']} ({det['confidence']}) · {dist_str}"
            cv2.putText(vis, label, (x1, max(20, y1 - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2, cv2.LINE_AA)

        # Display Metrics
        m1, m2, m3, m4 = st.columns(4)
        with m1:
            st.metric("Inference Latency", f"{elapsed_ms} ms")
        with m2:
            fps = round(1000.0 / elapsed_ms, 1) if elapsed_ms > 0 else 0
            st.metric("Equivalent Throughput", f"{fps} FPS")
        with m3:
            st.metric("Objects Tracked", len(detections))
        with m4:
            danger_cnt = sum(1 for d in detections if d["severity"] == "danger")
            st.metric("Critical Obstacles", danger_cnt)

        # Side-by-side Image Display
        col_in, col_out = st.columns(2)
        with col_in:
            st.caption("Raw Input Image")
            st.image(cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB), use_container_width=True)
        with col_out:
            st.caption("Annotated Bounding Boxes & Distance Estimates")
            st.image(cv2.cvtColor(vis, cv2.COLOR_BGR2RGB), use_container_width=True)

        # Results Table
        if detections:
            st.markdown("#### Structured Detection Telemetry")
            table_rows = []
            for d in detections:
                table_rows.append({
                    "Class": d["class_name"].upper(),
                    "Confidence": f"{d['confidence'] * 100:.1f}%",
                    "Track ID": d.get("track_id") or "N/A",
                    "Box [x1, y1, x2, y2]": str(d["box"]),
                    "Estimated Distance": f"{d['distance_m']} m" if d["distance_m"] else "N/A",
                    "Spatial Severity": d["severity"].upper(),
                    "In Forward Path": "Yes" if d.get("in_warning_zone") or d.get("in_critical_zone") else "No",
                })
            st.dataframe(pd.DataFrame(table_rows), use_container_width=True, hide_index=True)


# -----------------------------------------------------------------------------
# 2. Pothole & Road Distress Workbench
# -----------------------------------------------------------------------------
def _render_pothole_workbench(ctx) -> None:
    st.subheader("Road Distress & Pothole Detection with Dynamic TTC")

    col_cfg, col_math = st.columns([1, 1])
    with col_cfg:
        st.markdown(
            """
            <div class='dg-note'>
                <strong>Model Architecture:</strong> YOLOv8s fine-tuned on RDD2022 (Road Damage Dataset)<br>
                <strong>Taxonomy:</strong> Pothole, Longitudinal Crack, Transverse Crack, Alligator Crack<br>
                <strong>Evaluation Metric:</strong> Speed-Aware Time-To-Collision (TTC)
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col_math:
        st.markdown(
            """
            <div class='dg-note'>
                <strong>Time-To-Collision (TTC) Equation:</strong><br>
                <code>TTC (s) = d_pothole (m) / v_vehicle (m/s)</code><br>
                Where <code>v_vehicle = speed_kmh / 3.6</code>.<br>
                Alert Policy: <code>TTC ≤ 1.5s</code> triggers <strong>Critical Stop Warning</strong>;
                <code>TTC ≤ 3.0s</code> triggers <strong>Road Caution</strong>.
            </div>
            """,
            unsafe_allow_html=True,
        )

    input_source = st.radio(
        "Select Road Input Source",
        ["Video File Frame (data/sample_road.mp4)", "Upload Road Image", "Live Webcam"],
        key="pd_src_radio",
        horizontal=True,
    )

    image_bgr = None
    if input_source == "Video File Frame (data/sample_road.mp4)":
        cap = cv2.VideoCapture("data/sample_road.mp4")
        if cap.isOpened():
            frame_num = st.slider("Select Video Frame Number", 0, int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 100), 50, key="pd_fnum")
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_num)
            ok, frame = cap.read()
            if ok:
                image_bgr = frame
            cap.release()
    elif input_source == "Upload Road Image":
        uploaded = st.file_uploader("Upload road photo (.jpg, .png)", type=["jpg", "jpeg", "png"], key="pd_file")
        if uploaded is not None:
            file_bytes = np.asarray(bytearray(uploaded.read()), dtype=np.uint8)
            image_bgr = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)
    else:
        cam_shot = st.camera_input("Snapshot from camera", key="pd_cam")
        if cam_shot is not None:
            file_bytes = np.asarray(bytearray(cam_shot.read()), dtype=np.uint8)
            image_bgr = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)

    if image_bgr is None:
        note("Provide or capture a road frame to evaluate road distress.")
        return

    c1, c2, c3 = st.columns(3)
    with c1:
        speed_kmh = st.slider("Simulated Vehicle Speed (km/h)", 10.0, 120.0, 50.0, 5.0, key="pd_speed")
    with c2:
        conf_thresh = st.slider("Pothole Confidence Threshold", 0.15, 0.90, 0.35, 0.05, key="pd_conf")
    with c3:
        danger_ttc = st.slider("Danger TTC Threshold (s)", 0.5, 3.0, 1.5, 0.1, key="pd_dttc")

    if st.button("⚡ Run Road Distress Inference", type="primary", key="pd_run_btn"):
        detector = ctx.engine.pothole_detector
        detector.conf_threshold = conf_thresh
        detector.danger_ttc_s = danger_ttc

        t_start = time.perf_counter()
        distress_results = detector.detect(image_bgr, speed_kmh=speed_kmh)
        elapsed_ms = round((time.perf_counter() - t_start) * 1000.0, 1)

        vis = image_bgr.copy()
        for item in distress_results:
            x1, y1, x2, y2 = [int(v) for v in item["box"]]
            sev = item["severity"]
            color = (0, 0, 255) if sev == "danger" else (0, 165, 255)
            cv2.rectangle(vis, (x1, y1), (x2, y2), color, 2)
            ttc_str = f"{item['ttc_s']}s" if item["ttc_s"] is not None else "~"
            label = f"{item.get('class_name', 'POTHOLE').upper()} · {item['distance_m']}m (TTC {ttc_str})"
            cv2.putText(vis, label, (x1, max(20, y1 - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2, cv2.LINE_AA)

        m1, m2, m3, m4 = st.columns(4)
        with m1:
            st.metric("Inference Latency", f"{elapsed_ms} ms")
        with m2:
            st.metric("Distress Patches", len(distress_results))
        with m3:
            min_ttc = min([d["ttc_s"] for d in distress_results if d["ttc_s"] is not None], default=None)
            st.metric("Minimum TTC", f"{min_ttc} s" if min_ttc is not None else "Safe")
        with m4:
            st.metric("Evaluated Speed", f"{speed_kmh:.0f} km/h")

        col_in, col_out = st.columns(2)
        with col_in:
            st.caption("Input Road View")
            st.image(cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB), use_container_width=True)
        with col_out:
            st.caption("Detected Potholes / Cracks & Dynamic TTC Tags")
            st.image(cv2.cvtColor(vis, cv2.COLOR_BGR2RGB), use_container_width=True)

        if distress_results:
            st.markdown("#### Road Distress Telemetry Breakdown")
            table_rows = []
            for d in distress_results:
                table_rows.append({
                    "Category": d.get("class_name", d.get("label", "Pothole")),
                    "Confidence": f"{d['confidence'] * 100:.1f}%",
                    "Estimated Distance": f"{d['distance_m']} m",
                    "Vehicle Speed": f"{d['speed_kmh']} km/h",
                    "Time-To-Collision (TTC)": f"{d['ttc_s']} s" if d["ttc_s"] is not None else "N/A",
                    "Hazard Severity": d["severity"].upper(),
                })
            st.dataframe(pd.DataFrame(table_rows), use_container_width=True, hide_index=True)
        else:
            st.info("No road distress exceeded the selected confidence threshold in this frame.")


# -----------------------------------------------------------------------------
# 3. Drowsiness & Yawn Analysis Workbench
# -----------------------------------------------------------------------------
def _render_drowsiness_workbench(ctx) -> None:
    st.subheader("Driver Facial Mesh & Visual Fatigue Indicators")

    col_cfg, col_math = st.columns([1, 1])
    with col_cfg:
        st.markdown(
            """
            <div class='dg-note'>
                <strong>Model Architecture:</strong> MediaPipe Tasks FaceLandmarker (Google Research)<br>
                <strong>Landmark Resolution:</strong> 468 Dense 3D Facial Surface Coordinates<br>
                <strong>Inference Hardware:</strong> TensorFlow Lite with XNNPACK CPU acceleration
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col_math:
        st.markdown(
            """
            <div class='dg-note'>
                <strong>Eye Aspect Ratio (EAR) Formulation:</strong><br>
                <code>EAR = (||p2-p6|| + ||p3-p5||) / (2 × ||p1-p4||)</code><br>
                (Soukupová & Čech, 2016). Normal open eye: ~0.28-0.35. Closed eye: < 0.21.<br>
                <em>Note: Visual indicators serve as fatigue proxies and not formal medical diagnoses.</em>
            </div>
            """,
            unsafe_allow_html=True,
        )

    input_source = st.radio(
        "Select Cabin Face Source",
        ["Live Webcam Snapshot", "Upload Driver Photo"],
        key="dd_src_radio",
        horizontal=True,
    )

    image_bgr = None
    if input_source == "Live Webcam Snapshot":
        cam_shot = st.camera_input("Capture face snapshot for analysis", key="dd_cam")
        if cam_shot is not None:
            file_bytes = np.asarray(bytearray(cam_shot.read()), dtype=np.uint8)
            image_bgr = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)
    else:
        uploaded = st.file_uploader("Upload driver portrait (.jpg, .png)", type=["jpg", "jpeg", "png"], key="dd_file")
        if uploaded is not None:
            file_bytes = np.asarray(bytearray(uploaded.read()), dtype=np.uint8)
            image_bgr = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)

    if image_bgr is None:
        note("Take a webcam snapshot or upload a portrait to inspect facial landmarks and calculate EAR/MAR.")
        return

    c1, c2, c3 = st.columns(3)
    with c1:
        ear_thresh = st.slider("EAR Closure Threshold", 0.15, 0.30, 0.21, 0.01, key="dd_ear_t")
    with c2:
        mar_thresh = st.slider("MAR Yawn Threshold", 0.40, 0.85, 0.60, 0.05, key="dd_mar_t")
    with c3:
        ear_close_time = st.slider("Sustained Closure Time for Danger (s)", 0.5, 3.0, 1.5, 0.2, key="dd_ctime")

    if st.button("⚡ Run Facial Mesh & Fatigue Analysis", type="primary", key="dd_run_btn"):
        detector = ctx.engine.face_detector
        detector.ear_threshold = ear_thresh
        detector.mar_threshold = mar_thresh
        detector.ear_close_seconds = ear_close_time

        t_start = time.perf_counter()
        result = detector.analyze(image_bgr)
        elapsed_ms = round((time.perf_counter() - t_start) * 1000.0, 1)

        vis = image_bgr.copy()
        if result["face_detected"]:
            # Draw eye contour points
            eyes = result.get("eye_points") or {}
            for pt in (eyes.get("left") or []) + (eyes.get("right") or []):
                cv2.circle(vis, (int(pt[0]), int(pt[1])), 3, (0, 255, 255), -1)

            # Draw mouth contour points
            for pt in result.get("mouth_points") or []:
                cv2.circle(vis, (int(pt[0]), int(pt[1])), 3, (255, 120, 0), -1)

            # Overlay telemetry banner
            ear_v = result.get("ear")
            mar_v = result.get("mar")
            banner = f"EAR: {ear_v} (thresh {ear_thresh}) | MAR: {mar_v} (thresh {mar_thresh})"
            cv2.putText(vis, banner, (15, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

        m1, m2, m3, m4 = st.columns(4)
        with m1:
            st.metric("Mesh Inference Latency", f"{elapsed_ms} ms")
        with m2:
            st.metric("Face Detected", "Yes" if result["face_detected"] else "No")
        with m3:
            st.metric("Mean Eye Aspect Ratio (EAR)", f"{result['ear']}" if result['ear'] else "N/A")
        with m4:
            st.metric("Mouth Aspect Ratio (MAR)", f"{result['mar']}" if result['mar'] else "N/A")

        col_in, col_out = st.columns(2)
        with col_in:
            st.caption("Input Face Image")
            st.image(cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB), use_container_width=True)
        with col_out:
            st.caption("468-Point MediaPipe Dense Facial Mesh Overlay")
            st.image(cv2.cvtColor(vis, cv2.COLOR_BGR2RGB), use_container_width=True)

        st.markdown("#### Fatigue Indicator Assessment")
        st.info(f"**Diagnostic Status:** {result['indicator_label']}")


# -----------------------------------------------------------------------------
# 4. Passenger Window Intrusion Workbench
# -----------------------------------------------------------------------------
def _render_window_workbench(ctx) -> None:
    st.subheader("Passenger Posture & Window Boundary Intrusion Monitoring")

    col_cfg, col_math = st.columns([1, 1])
    with col_cfg:
        st.markdown(
            """
            <div class='dg-note'>
                <strong>Model Architecture:</strong> MediaPipe Tasks PoseLandmarker Lite (33 skeletal nodes)<br>
                <strong>Tracked Groups:</strong> Cranial Nodes (0, 2, 5, 7, 8) & Extremities/Wrists (15-20)<br>
                <strong>Evaluation Technique:</strong> Ray-casting Point-in-Polygon (Jordan curve theorem)
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col_math:
        st.markdown(
            """
            <div class='dg-note'>
                <strong>Boundary Ray-Casting Intrusion:</strong><br>
                A ray cast from test landmark <code>(x, y)</code> intersects polygon edges.<br>
                Odd intersections = inside restricted window zone.<br>
                <strong>Safety Policy:</strong> Head protrusion = <code>DANGER</code>;
                Arm/Hand protrusion = <code>CAUTION</code>.
            </div>
            """,
            unsafe_allow_html=True,
        )

    input_source = st.radio(
        "Select Cabin Pose Source",
        ["Live Webcam Snapshot", "Upload Passenger Photo"],
        key="wm_src_radio",
        horizontal=True,
    )

    image_bgr = None
    if input_source == "Live Webcam Snapshot":
        cam_shot = st.camera_input("Capture pose snapshot", key="wm_cam")
        if cam_shot is not None:
            file_bytes = np.asarray(bytearray(cam_shot.read()), dtype=np.uint8)
            image_bgr = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)
    else:
        uploaded = st.file_uploader("Upload passenger photo (.jpg, .png)", type=["jpg", "jpeg", "png"], key="wm_file")
        if uploaded is not None:
            file_bytes = np.asarray(bytearray(uploaded.read()), dtype=np.uint8)
            image_bgr = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)

    if image_bgr is None:
        note("Take a webcam snapshot or upload a photo to test skeletal pose tracking against window boundaries.")
        return

    if st.button("⚡ Run Pose Intrusion Analysis", type="primary", key="wm_run_btn"):
        detector = ctx.engine.pose_detector

        t_start = time.perf_counter()
        hazards = detector.analyze(image_bgr)
        elapsed_ms = round((time.perf_counter() - t_start) * 1000.0, 1)

        vis = image_bgr.copy()
        # Draw window polygons
        cfg = ctx.config.snapshot()
        regions = cfg.get("window_monitoring", {}).get("regions", {})
        for r_name, poly in regions.items():
            draw_polygon(vis, poly, (255, 120, 120), f"Window ({r_name})")

        for h in hazards:
            sev = h["severity"]
            reg = h.get("region", "window")
            txt = f"HAZARD: {h['hazard_type'].upper()} ({reg.upper()})"
            cv2.putText(vis, txt, (20, vis.shape[0] - 25), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)

        m1, m2, m3 = st.columns(3)
        with m1:
            st.metric("Pose Inference Latency", f"{elapsed_ms} ms")
        with m2:
            st.metric("Detected Intrusions", len(hazards))
        with m3:
            critical_cnt = sum(1 for h in hazards if h["severity"] == "danger")
            st.metric("Critical Head Protrusions", critical_cnt)

        col_in, col_out = st.columns(2)
        with col_in:
            st.caption("Input Cabin View")
            st.image(cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB), use_container_width=True)
        with col_out:
            st.caption("Window Boundary Overlays & Hazard Intrusions")
            st.image(cv2.cvtColor(vis, cv2.COLOR_BGR2RGB), use_container_width=True)

        if hazards:
            st.markdown("#### Window Intrusion Incident Telemetry")
            table_rows = []
            for h in hazards:
                table_rows.append({
                    "Hazard Type": h["hazard_type"].upper(),
                    "Person Index": h.get("person_idx", 0),
                    "Restricted Region": h.get("region", "window").upper(),
                    "Severity Level": h["severity"].upper(),
                    "Detection Confidence": f"{h.get('confidence', 0.8) * 100:.1f}%",
                })
            st.dataframe(pd.DataFrame(table_rows), use_container_width=True, hide_index=True)
        else:
            st.success("All passenger limbs and cranial landmarks remain securely within the vehicle cabin.")
