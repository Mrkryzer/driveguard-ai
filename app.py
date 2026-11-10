"""DRIVEGUARD AI — Master Application Entry Point.

Configurable AI Vehicle Safety Platform.
"""

from __future__ import annotations

import streamlit as st

st.set_page_config(
    page_title="DriveGuard AI — Vehicle Safety Platform",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

from dashboard import incidents_view, live_monitor, map_view, overview, settings_view, vehicle_view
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
                    <h2 style="margin: 0; padding: 0; font-size: 1.35rem; color: #E6EDF7; font-weight: 700;">DriveGuard AI</h2>
                    <p style="margin: 0; color: #8EA0BD; font-size: 0.72rem; letter-spacing: 0.12em; text-transform: uppercase;">One Safety Engine</p>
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
            <div style="background: #121C2F; border: 1px solid #243049; border-radius: 8px; padding: 10px 14px; margin-bottom: 18px;">
                <div style="font-size: 0.72rem; color: #8EA0BD; text-transform: uppercase; letter-spacing: 0.1em;">Active Profile</div>
                <div style="font-size: 1.1rem; font-weight: 600; color: #4C8DFF; margin-top: 2px;">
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
            <div style="font-size: 0.78rem; color: #8EA0BD;">
                <div>⚡ <strong>Alerts:</strong> {counts['hazards']} total ({counts['critical']} critical)</div>
                <div style="margin-top: 4px;">🎯 <strong>Engine:</strong> CPU Inference Active</div>
                <div style="margin-top: 4px;">📡 <strong>Storage:</strong> SQLite WAL Mode</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # 4. Route to selected view
    if selection == "📊 System Overview":
        overview.render(ctx)
    elif selection == "🎥 Live Safety Monitor":
        live_monitor.render(ctx)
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

