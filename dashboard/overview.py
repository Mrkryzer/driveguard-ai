"""Overview of real system state."""

from __future__ import annotations

import json

import streamlit as st

from dashboard.styles import MODULE_LABELS, header, note
from utils.helpers import runtime_facts


def render(ctx) -> None:
    active = ctx.vehicles.active()
    counts = ctx.events.counts()
    facts = runtime_facts()
    header("Overview", "Local safety monitor. Counts come from the database, not from a sample feed.")

    left, right = st.columns([1.3, 1])
    with left:
        st.metric("Vehicle", active["label"])
        st.metric("Stored hazards", counts["hazards"])
    with right:
        st.metric("Critical alerts", counts["critical"])
        device = ctx.config.snapshot()["settings"]["device"]
        cuda = "available" if facts["cuda"] else "not available"
        st.metric("Compute", f"{device} · CUDA {cuda}")

    st.subheader("Active modules")
    rows = []
    for item in ctx.engine.module_rows():
        rows.append(
            {
                "Module": MODULE_LABELS.get(item["name"], item["name"]),
                "Enabled": "Yes" if item["enabled"] else "No",
                "Inference": "Not running",
                "Detail": item["reason"],
            }
        )
    st.dataframe(rows, use_container_width=True, hide_index=True)

    note(
        "Inference modules are switched by the vehicle profile, and they are not "
        "executing detections in this foundation build. A zero hazard count means "
        "nothing has been stored. It is not a claim that the road is clear."
    )

    st.subheader("Recent records")
    recent = ctx.events.recent(limit=8)
    if not recent:
        st.write("No events stored yet.")
    else:
        st.dataframe(_table(recent), use_container_width=True, hide_index=True)

    st.subheader("Runtime")
    forward = ctx.engine.camera_state("forward")
    cabin = ctx.engine.camera_state("cabin")
    last_save = ctx.events.last_save() or "Not saved from the dashboard yet"
    st.write(
        f"Python {facts['python']} on {facts['platform']}."
    )
    if facts["cuda"]:
        st.write(f"GPU reported by PyTorch: {facts['cuda_name']}.")
    else:
        st.write("PyTorch does not see a CUDA device. CPU is the inference target.")
    st.write(
        f"Forward camera {'running' if forward['running'] else 'idle'}"
        f" at {forward['fps']} FPS."
        f" Cabin camera {'running' if cabin['running'] else 'idle'}"
        f" at {cabin['fps']} FPS."
    )
    st.write(f"Last configuration save: {last_save}.")
    database = ctx.database.status()
    st.write(f"Database {database['path']} · {database['bytes']} bytes.")


def _table(rows: list[dict]) -> list[dict]:
    table = []
    for row in rows:
        details = row.get("details")
        if details:
            try:
                details = json.loads(details).get("message", details)
            except json.JSONDecodeError:
                pass
        table.append(
            {
                "Time (UTC)": row["timestamp"],
                "Type": row["hazard_type"],
                "Severity": row["severity"],
                "Vehicle": row["vehicle_profile"],
                "Detail": details or "",
            }
        )
    return table
