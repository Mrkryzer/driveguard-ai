"""Live vehicle monitoring: Forward road hazards and Cabin driver/passenger safety."""

from __future__ import annotations

import cv2
import streamlit as st

from dashboard.styles import header, note


def render(ctx) -> None:
    header("Live Safety Monitor", "Real-time AI detection feeds for road hazards and cabin monitoring.")

    tabs = st.tabs(["Forward Camera (Road)", "Cabin Camera (Driver & Passengers)"])

    with tabs[0]:
        _render_forward_monitor(ctx)

    with tabs[1]:
        _render_cabin_monitor(ctx)


def _render_forward_monitor(ctx) -> None:
    cfg = ctx.config.snapshot()
    camera = cfg["cameras"]["forward"]
    settings = cfg["settings"]

    col1, col2, col3, col4 = st.columns([1.2, 1, 1.5, 1.5])
    with col1:
        if st.button("Start Forward Camera", type="primary", key="btn_start_fwd"):
            error = ctx.engine.start_camera("forward")
            if error:
                st.error(error)
    with col2:
        if st.button("Stop Camera", key="btn_stop_fwd"):
            ctx.engine.stop_camera("forward")
    with col3:
        if st.button("🎬 Quick Demo (Loop Video)", key="btn_fwd_demo"):
            fresh_cfg = ctx.config.snapshot()
            fresh_cfg["cameras"]["forward"]["mode"] = "video"
            fresh_cfg["cameras"]["forward"]["video_path"] = "data/sample_road.mp4"
            ctx.config.save(fresh_cfg)
            ctx.engine.start_camera("forward")
            st.rerun()
    with col4:
        st.caption(f"Source: **{camera['mode']}** | Target: `{camera.get('video_path') or camera.get('index')}`")

    _preview_forward(ctx)

    st.markdown("---")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.metric("Critical Stop Distance", f"<= {settings['critical_distance_m']} m")
    with c2:
        st.metric("Warning Caution Zone", f"<= {settings['warning_distance_m']} m")
    with c3:
        gps_snap = ctx.engine.gps.snapshot()
        st.metric("Vehicle Speed", f"{gps_snap['speed_kmh']:.1f} km/h")


@st.fragment(run_every=0.25)
def _preview_forward(ctx) -> None:
    state = ctx.engine.camera_state("forward")
    if state["error"]:
        st.error(state["error"])

    annotated = state.get("annotated")
    if annotated is None:
        st.info("Forward camera is idle. Click **Start Forward Camera** or set a valid source in System Settings.")
        return

    st.image(cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB), use_container_width=True)

    hazards = state.get("hazards", [])
    danger_hazards = [h for h in hazards if h.get("severity") == "danger"]
    caution_hazards = [h for h in hazards if h.get("severity") == "caution"]

    c1, c2, c3 = st.columns([1, 1, 1])
    with c1:
        st.write(f"**Capture:** {state['fps']} FPS · {state['frames']} frames")
    with c2:
        if danger_hazards:
            st.error(f"DANGER: {len(danger_hazards)} Critical Hazard(s)")
        elif caution_hazards:
            st.warning(f"CAUTION: {len(caution_hazards)} Road Hazard(s)")
        else:
            st.success("Forward Path Clear")
    with c3:
        active_count = len([h for h in hazards if h.get("severity") in ("danger", "caution")])
        st.write(f"Active Objects: {len(hazards)} | Alerts: {active_count}")


def _render_cabin_monitor(ctx) -> None:
    cfg = ctx.config.snapshot()
    camera = cfg["cameras"]["cabin"]
    drowsy_cfg = cfg["drowsiness_detection"]

    col1, col2, col3, col4 = st.columns([1.2, 1, 1.5, 1.5])
    with col1:
        if st.button("Start Cabin Camera", type="primary", key="btn_start_cabin"):
            error = ctx.engine.start_camera("cabin")
            if error:
                st.error(error)
    with col2:
        if st.button("Stop Camera", key="btn_stop_cabin"):
            ctx.engine.stop_camera("cabin")
    with col3:
        if st.button("📷 Quick Switch: Webcam (idx 0)", key="btn_cabin_cam0"):
            fresh_cfg = ctx.config.snapshot()
            fresh_cfg["cameras"]["cabin"]["mode"] = "webcam"
            fresh_cfg["cameras"]["cabin"]["index"] = 0
            ctx.config.save(fresh_cfg)
            ctx.engine.start_camera("cabin")
            st.rerun()
    with col4:
        st.caption(f"Cabin mode: **{camera['mode']}** (index: {camera['index']})")

    _preview_cabin(ctx)

    st.markdown("---")
    c1, c2 = st.columns(2)
    with c1:
        st.metric("EAR Drowsiness Threshold", f"< {drowsy_cfg['ear_threshold']} (>{drowsy_cfg['ear_close_seconds']}s)")
    with c2:
        st.metric("MAR Yawn Threshold", f"> {drowsy_cfg['mar_threshold']} (>{drowsy_cfg['yawn_seconds']}s)")


@st.fragment(run_every=0.25)
def _preview_cabin(ctx) -> None:
    state = ctx.engine.camera_state("cabin")
    if state["error"]:
        st.error(state["error"])

    annotated = state.get("annotated")
    if annotated is None:
        st.info("Cabin camera is idle. Click **Start Cabin Camera** or configure video source in System Settings.")
        return

    st.image(cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB), use_container_width=True)

    hazards = state.get("hazards", [])
    drowsy_hazards = [h for h in hazards if h.get("hazard_type") in ("drowsiness", "yawning")]
    window_hazards = [h for h in hazards if "window" in str(h.get("hazard_type"))]

    c1, c2, c3 = st.columns([1, 1, 1])
    with c1:
        st.write(f"**Cabin FPS:** {state['fps']} ({state['frames']} frames)")
    with c2:
        if drowsy_hazards:
            top_h = drowsy_hazards[0]
            cause = top_h.get("primary_cause", "Fatigue")
            score = top_h.get("fatigue_score", 0)
            st.error(f"DRIVER ALERT: {cause} (Fatigue: {score}%)")
        else:
            st.success("Driver State: Alert / Attentive")
    with c3:
        if window_hazards:
            st.error(f"WINDOW HAZARD: {len(window_hazards)} Intrusion(s)!")
        else:
            st.success("Windows Secure")

