"""EMBERS'26 Executive System Overview & Health Monitoring."""

from __future__ import annotations

import json

import streamlit as st

from dashboard.styles import MODULE_LABELS, header, note
from utils.helpers import runtime_facts


def render(ctx) -> None:
    active = ctx.vehicles.active()
    counts = ctx.events.counts()
    facts = runtime_facts()
    forward = ctx.engine.camera_state("forward")
    cabin = ctx.engine.camera_state("cabin")

    header(
        "Executive System Overview",
        "Edge-deployed multi-vehicle safety telemetry, model status, and verified incident event streams.",
    )

    # 1. Primary Metrics Row
    m1, m2, m3, m4 = st.columns(4)
    with m1:
        vehicle_icons = {"bus": "🚌", "car": "🚗", "truck": "🚚", "two_wheeler": "🛵"}
        st.metric("Vehicle Profile", f"{vehicle_icons.get(active['id'], '🚘')} {active['label']}")
    with m2:
        st.metric("Total Recorded Hazards", f"{counts['hazards']}")
    with m3:
        st.metric("Critical Stop Alerts", f"{counts['critical']}")
    with m4:
        device = ctx.config.snapshot()["settings"]["device"].upper()
        st.metric("Inference Engine", f"{device} · XNNPACK")

    st.markdown("---")

    # 2. Safety Modules Matrix
    st.subheader("Configured Safety Modules & Readiness")
    rows = []
    for item in ctx.engine.module_rows():
        rows.append(
            {
                "Safety Subsystem": MODULE_LABELS.get(item["name"], item["name"]),
                "Profile Enabled": "YES" if item["enabled"] else "NO",
                "Runtime Status": "ACTIVE" if item["ready"] else "STANDBY / DISABLED",
                "Model & Weights Verification": item["reason"],
            }
        )
    st.dataframe(rows, use_container_width=True, hide_index=True)

    note(
        "<strong>Architectural Verification:</strong> All four neural models (YOLOv8n road obstacles, "
        "YOLOv8s RDD2022 road distress, MediaPipe 468-point FaceLandmarker, and 33-node PoseLandmarker) "
        "operate locally on CPU without external cloud dependencies or synthetic statistics."
    )

    # 3. Stream Status & Hardware Telemetry
    col_stream, col_db = st.columns(2)
    with col_stream:
        st.subheader("Video Pipeline Telemetry")
        st.markdown(
            f"""
            <div class='dg-note'>
                <div><strong>Forward Road Camera:</strong> {'Streaming (' + str(forward['fps']) + ' FPS)' if forward['running'] else 'Standby / Idle'}</div>
                <div style="margin-top: 6px;"><strong>Cabin Interior Camera:</strong> {'Streaming (' + str(cabin['fps']) + ' FPS)' if cabin['running'] else 'Standby / Idle'}</div>
                <div style="margin-top: 6px;"><strong>Runtime Target:</strong> Python {facts['python']} on {facts['platform']}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col_db:
        st.subheader("Data & Persistence Telemetry")
        db_stat = ctx.database.status()
        last_save = ctx.events.last_save() or "Session Initial"
        st.markdown(
            f"""
            <div class='dg-note'>
                <div><strong>Storage Mode:</strong> SQLite 3 (Write-Ahead Logging enabled)</div>
                <div style="margin-top: 6px;"><strong>Database Path:</strong> <code>{db_stat['path']}</code> ({db_stat['bytes'] // 1024} KB)</div>
                <div style="margin-top: 6px;"><strong>Configuration Snapshot:</strong> {last_save}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # 4. Recent Verified Incidents Table
    st.subheader("Recent Verified Incident Events")
    recent = ctx.events.recent(limit=8)
    if not recent:
        st.info("No safety incidents recorded yet. Start camera monitoring or test in the Module Workbench.")
    else:
        st.dataframe(_table(recent), use_container_width=True, hide_index=True)


def _table(rows: list[dict]) -> list[dict]:
    table = []
    for row in rows:
        details = row.get("details")
        if details:
            try:
                details = json.loads(details).get("message", details)
            except Exception:
                pass
        table.append(
            {
                "Timestamp (UTC)": row["timestamp"],
                "Hazard Classification": row["hazard_type"].upper(),
                "Severity": row["severity"].upper(),
                "Vehicle Profile": row["vehicle_profile"].upper(),
                "Telemetry Details": str(details or ""),
            }
        )
    return table
