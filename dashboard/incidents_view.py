"""Incident history and local snapshot gallery."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st

from dashboard.styles import header, note


def render(ctx) -> None:
    header("Incident History & Snapshots", "Audited road and cabin safety events recorded to SQLite.")

    counts = ctx.events.counts()
    c1, c2, c3 = st.columns(3)
    with c1:
        st.metric("Total Stored Incidents", counts["hazards"])
    with c2:
        st.metric("Critical Danger Alerts", counts["critical"])
    with c3:
        caution_count = max(0, counts["hazards"] - counts["critical"])
        st.metric("Caution Warnings", caution_count)

    # Incident Log Management
    if counts["hazards"] > 0:
        with st.expander("⚙️ Log Maintenance & Clean-Up", expanded=False):
            st.warning("Permanently erase all detection events, distress alerts, and incident snapshot images.")
            confirm = st.checkbox("Confirm permanent deletion of incident history", key="chk_clear_incidents")
            if st.button("🗑️ Erase All Incident History", disabled=not confirm, type="primary"):
                deleted_cnt = ctx.events.clear_history()
                st.success(f"Successfully erased {deleted_cnt} event records and associated snapshot files.")
                st.rerun()

    # Filters
    st.subheader("Filter Incidents")
    f1, f2, f3 = st.columns(3)
    with f1:
        severity_filter = st.selectbox("Severity", ["all", "danger", "caution", "info"], index=0)
    with f2:
        hazard_filter = st.selectbox(
            "Hazard Type",
            ["all", "vehicle_approaching", "pothole", "drowsiness", "yawning", "window_head", "window_hand", "system"],
            index=0,
        )
    with f3:
        limit = st.slider("Record Limit", min_value=10, max_value=100, value=25, step=5)

    records = ctx.events.recent(limit=limit, severity=severity_filter, hazard_type=hazard_filter)

    if not records:
        note("No incidents match the selected filter criteria.")
        return

    # Data Table View
    table_data = []
    for r in records:
        dt = r.get("details")
        if dt:
            try:
                dt_obj = json.loads(dt)
                dt = dt_obj.get("message", dt)
            except Exception:
                pass

        table_data.append({
            "ID": r["id"],
            "Timestamp (UTC)": r["timestamp"],
            "Source": r.get("source", ""),
            "Hazard": r["hazard_type"],
            "Severity": r["severity"].upper(),
            "Vehicle": r["vehicle_profile"],
            "GPS": f"{r.get('latitude', 0):.4f}, {r.get('longitude', 0):.4f}" if r.get("latitude") else "N/A",
            "Has Snapshot": "Yes" if r.get("snapshot_path") and Path(r["snapshot_path"]).exists() else "No",
            "Details": str(dt or ""),
        })

    df = pd.DataFrame(table_data)
    st.dataframe(df, use_container_width=True, hide_index=True)

    csv_data = df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Export Incidents to CSV",
        data=csv_data,
        file_name="driveguard_incident_report.csv",
        mime="text/csv",
    )

    # Snapshot Gallery View
    snapshot_records = [r for r in records if r.get("snapshot_path") and Path(r["snapshot_path"]).exists()]
    if snapshot_records:
        st.subheader("Incident Snapshot Evidence Gallery")
        cols = st.columns(min(3, len(snapshot_records)))
        for i, rec in enumerate(snapshot_records):
            col = cols[i % len(cols)]
            with col:
                img_path = Path(rec["snapshot_path"])
                st.image(str(img_path), caption=f"Event #{rec['id']} - {rec['hazard_type']} ({rec['severity']})", use_container_width=True)
                st.caption(f"Time: {rec['timestamp']} | Vehicle: {rec['vehicle_profile']}")

