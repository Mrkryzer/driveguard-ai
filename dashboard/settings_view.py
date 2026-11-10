"""System configuration, camera sources, and hardware diagnostics."""

from __future__ import annotations

import streamlit as st

from dashboard.styles import header, note


def render(ctx) -> None:
    header("System & Hardware Settings", "Configure detection parameters, camera hardware, and audio alerts.")

    cfg = ctx.config.snapshot()
    settings = cfg["settings"]
    cameras = cfg["cameras"]
    alerts = cfg["alerts"]
    gps = cfg["gps"]

    st.subheader("Safety Distance & Detection Thresholds")
    s1, s2 = st.columns(2)
    with s1:
        new_critical = st.slider(
            "Critical Danger Distance (m)",
            min_value=5.0,
            max_value=35.0,
            value=float(settings["critical_distance_m"]),
            step=1.0,
        )
        new_warning = st.slider(
            "Caution Warning Distance (m)",
            min_value=float(new_critical) + 5.0,
            max_value=80.0,
            value=max(float(new_critical) + 5.0, float(settings["warning_distance_m"])),
            step=2.0,
        )
    with s2:
        new_conf = st.slider(
            "Detection Confidence Threshold",
            min_value=0.15,
            max_value=0.85,
            value=float(settings["confidence_threshold"]),
            step=0.05,
        )
        new_focal = st.number_input(
            "Camera Focal Length (px prior)",
            min_value=400,
            max_value=1600,
            value=int(settings["focal_length_px"]),
            step=50,
        )

    st.markdown("---")
    st.subheader("Camera Hardware Configuration")
    c1, c2 = st.columns(2)
    with c1:
        st.write("**Forward Camera**")
        fwd_mode = st.selectbox("Mode", ["webcam", "video", "off"], index=["webcam", "video", "off"].index(cameras["forward"].get("mode", "webcam")), key="fwd_mode")
        fwd_idx = st.number_input("Webcam Index", min_value=0, max_value=5, value=int(cameras["forward"].get("index", 0)), key="fwd_idx")
        fwd_path = st.text_input("Video File Path (if video mode)", value=str(cameras["forward"].get("video_path", "")), key="fwd_path")
    with c2:
        st.write("**Cabin Camera**")
        cabin_mode_str = "off" if cameras["cabin"].get("mode") is False else cameras["cabin"].get("mode", "off")
        cabin_mode = st.selectbox("Mode", ["webcam", "video", "off"], index=["webcam", "video", "off"].index(cabin_mode_str), key="cabin_mode")
        cabin_idx = st.number_input("Webcam Index", min_value=0, max_value=5, value=int(cameras["cabin"].get("index", 1)), key="cabin_idx")
        cabin_path = st.text_input("Video File Path (if video mode)", value=str(cameras["cabin"].get("video_path", "")), key="cabin_path")

    st.markdown("---")
    st.subheader("Voice Alerts & Audio Engine")
    a1, a2 = st.columns([2, 1])
    with a1:
        voice_on = st.checkbox("Enable Local Voice Alerts (pyttsx3)", value=bool(alerts.get("voice_alerts", True)))
        st.caption("Speaks critical vehicle proximity, pothole alerts, driver drowsiness, and passenger window warnings.")
    with a2:
        active_veh = ctx.vehicles.active()["id"]
        if st.button("Test Voice Speaker", key="btn_test_speaker"):
            ok, msg = ctx.alerts.test_voice(enabled=voice_on, vehicle_profile=active_veh)
            if ok:
                st.success(msg)
            else:
                st.error(msg)

    st.markdown("---")
    if st.button("Save All Settings", type="primary", key="btn_save_all_settings"):
        changes = {
            "settings.critical_distance_m": float(new_critical),
            "settings.warning_distance_m": float(new_warning),
            "settings.confidence_threshold": float(new_conf),
            "settings.focal_length_px": int(new_focal),
            "cameras.forward.mode": fwd_mode,
            "cameras.forward.index": int(fwd_idx),
            "cameras.forward.video_path": fwd_path.strip(),
            "cameras.cabin.mode": cabin_mode,
            "cameras.cabin.index": int(cabin_idx),
            "cameras.cabin.video_path": cabin_path.strip(),
            "alerts.voice_alerts": bool(voice_on),
        }
        ctx.config.apply_changes(changes)
        ctx.config.save()
        ctx.events.remember_config("Saved from dashboard settings")
        st.success("Configuration successfully saved to config.yaml and synced!")
        st.rerun()

