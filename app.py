"""DRIVEGUARD AI — Master Application Entry Point.

Configurable AI Vehicle Safety Platform.
"""

from __future__ import annotations

import os
from pathlib import Path
import streamlit as st

# Ensure Ultralytics isolates its runtime settings in workspace to avoid Windows sandbox EPERM
os.environ.setdefault("YOLO_CONFIG_DIR", str(Path(__file__).resolve().parent / ".yolo"))

st.set_page_config(
    page_title="DriveGuard AI — Vehicle Safety Platform",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

from dashboard import (
    incidents_view,
    live_monitor,
    map_view,
    overview,
    settings_view,
    vehicle_view,
    workbench_view,
)
from dashboard.state import get_context
from dashboard.styles import inject


def main() -> None:
    # 1. Inject automotive command-center styling
    inject()

    # 2. Retrieve singleton service context
    ctx = get_context()

    # 3. Sidebar Navigation & Global Controls
    with st.sidebar:
        st.markdown(
            """
            <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 15px;">
                <span style="font-size: 2rem;">🛡️</span>
                <div>
                    <h2 style="margin: 0; padding: 0; font-size: 1.35rem; color: #F8FAFC; font-weight: 700;">DriveGuard AI</h2>
                    <p style="margin: 0; color: #FF9800; font-size: 0.72rem; letter-spacing: 0.12em; text-transform: uppercase; font-weight: 600;">One Safety Engine</p>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Quick Vehicle Badge & Selector
        active_veh = ctx.vehicles.active()
        vehicle_icons = {"bus": "🚌", "car": "🚗", "truck": "🚚", "two_wheeler": "🛵"}
        st.markdown(
            f"""
            <div style="background: #131824; border: 1px solid #1F2839; border-left: 3px solid #FF9800; border-radius: 8px; padding: 10px 14px; margin-bottom: 18px;">
                <div style="font-size: 0.72rem; color: #94A3B8; text-transform: uppercase; letter-spacing: 0.1em; font-weight: 600;">Active Vehicle Profile</div>
                <div style="font-size: 1.05rem; font-weight: 700; color: #F8FAFC; margin-top: 2px;">
                    {vehicle_icons.get(active_veh['id'], '🚘')} {active_veh['label']}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.subheader("Navigation")
        pages = [
            "📊 System Overview",
            "🎥 Live Safety Monitor",
            "🎯 Module Workbench & Inspector",
            "🗺️ Route & Hazard Map",
            "📑 Incident Log & Evidence",
            "🚗 Vehicle Profiles",
            "⚙️ System Settings",
        ]

        selection = st.radio("Go to", pages, label_visibility="collapsed")

        st.markdown("---")
        # Global Quick Status
        counts = ctx.events.counts()
        st.markdown(
            f"""
            <div style="font-size: 0.78rem; color: #94A3B8; font-family: ui-monospace, SFMono-Regular, monospace;">
                <div>⚡ <strong style="color: #F8FAFC;">Incidents:</strong> {counts['hazards']} total ({counts['critical']} critical)</div>
                <div style="margin-top: 4px;">🎯 <strong style="color: #F8FAFC;">Inference:</strong> Intel CPU Engine Active</div>
                <div style="margin-top: 4px;">📡 <strong style="color: #F8FAFC;">Database:</strong> SQLite WAL Mode</div>
            </div>
            <div style="background: rgba(0, 229, 255, 0.08); border: 1px solid rgba(0, 229, 255, 0.3); border-radius: 8px; padding: 10px 12px; margin-top: 14px;">
                <div style="font-size: 0.72rem; color: #00E5FF; font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em;">📱 Mobile PWA Ready</div>
                <div style="font-size: 0.82rem; color: #F8FAFC; margin-top: 3px;">
                    <a href="http://localhost:8000/mobile/" target="_blank" style="color: #00E5FF; text-decoration: none; font-weight: 700;">Open Mobile App ↗</a>
                </div>
                <div style="font-size: 0.68rem; color: #94A3B8; margin-top: 3px;">Wi-Fi: <code>http://10.165.224.122:8000/mobile/</code></div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # 4. Route to selected view
    if selection == "📊 System Overview":
        overview.render(ctx)
    elif selection == "🎥 Live Safety Monitor":
        live_monitor.render(ctx)
    elif selection == "🎯 Module Workbench & Inspector":
        workbench_view.render(ctx)
    elif selection == "🗺️ Route & Hazard Map":
        map_view.render(ctx)
    elif selection == "📑 Incident Log & Evidence":
        incidents_view.render(ctx)
    elif selection == "🚗 Vehicle Profiles":
        vehicle_view.render(ctx)
    elif selection == "⚙️ System Settings":
        settings_view.render(ctx)


if __name__ == "__main__":
    main()

