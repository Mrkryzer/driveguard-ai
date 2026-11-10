"""Forward camera preview and configured warning zones."""

from __future__ import annotations

import cv2
import streamlit as st

from dashboard.styles import header, note
from utils.helpers import draw_polygon


def render(ctx) -> None:
    header("Live monitoring", "Forward camera preview. Zones are the saved configuration, not detections.")
    camera = ctx.config.snapshot()["cameras"]["forward"]
    note(
        f"Source mode is <strong>{camera['mode']}</strong>. "
        "Bounding boxes, labels, and distances appear only after the object detector is running. "
        "This page does not invent them."
    )
    start, stop, _space = st.columns([1, 1, 2])
    with start:
        if st.button("Start forward camera", type="primary"):
            error = ctx.engine.start_camera("forward")
            if error:
                st.error(error)
    with stop:
        if st.button("Stop forward camera"):
            ctx.engine.stop_camera("forward")
    _preview(ctx)
    settings = ctx.config.snapshot()["settings"]
    st.write(
        f"Configured approximate thresholds: caution beyond {settings['critical_distance_m']} m "
        f"and within {settings['warning_distance_m']} m. "
        f"Focal length prior {settings['focal_length_px']} px. "
        "Those metres are a pinhole estimate and are not being computed on this preview."
    )


@st.fragment(run_every=0.25)
def _preview(ctx) -> None:
    state = ctx.engine.camera_state("forward")
    if state["error"]:
        st.error(state["error"])
    frame = state["frame"]
    if frame is None:
        st.write("Camera is idle. Start it, or set a video path under System settings.")
        return
    image = frame.copy()
    zones = ctx.config.snapshot()["object_detection"]
    draw_polygon(image, zones["warning_zone"], (80, 190, 255), "caution zone")
    draw_polygon(image, zones["critical_zone"], (70, 70, 240), "critical zone")
    st.image(cv2.cvtColor(image, cv2.COLOR_BGR2RGB), use_container_width=True)
    st.write(f"Measured preview {state['fps']} FPS · {state['frames']} frames from this open.")
    st.write("Alert status: monitoring off. The detector is not classifying this frame.")
