"""Vehicle profile management and active safety module configuration."""

from __future__ import annotations

import streamlit as st

from dashboard.styles import MODULE_LABELS, header, note

VEHICLE_ICONS = {
    "bus": "🚌",
    "car": "🚗",
    "truck": "🚚",
    "two_wheeler": "🛵",
}

VEHICLE_DESCRIPTIONS = {
    "bus": "High-occupancy public transit: all road & cabin modules active, large blind zones, passenger window monitoring enabled.",
    "car": "Private vehicle or ride-hailing cab: all 4 modules active, standard stopping distances, driver vigilance monitoring.",
    "truck": "Heavy commercial transport: surrounding object & pothole alerts, driver drowsiness detection, cabin window monitoring disabled.",
    "two_wheeler": "Motorcycle / Auto-rickshaw: agile road obstacle and pothole warnings, cabin modules disabled.",
}


def render(ctx) -> None:
    header("Vehicle Profile Engine", "Configure vehicle-specific safety parameters and operational modules.")

    active = ctx.vehicles.active()
    active_id = active["id"]

    st.subheader("Select Vehicle Type")
    cols = st.columns(4)
    profiles = ctx.vehicles.profiles()

    for i, prof in enumerate(profiles):
        p_id = prof["id"]
        col = cols[i]
        with col:
            icon = VEHICLE_ICONS.get(p_id, "🚘")
            is_active = p_id == active_id
            btn_label = f"{icon} {prof['label']}"
            if is_active:
                st.button(btn_label, type="primary", key=f"prof_{p_id}", disabled=True)
            else:
                if st.button(btn_label, key=f"prof_{p_id}"):
                    ctx.vehicles.select(p_id, use_profile_modules=True)
                    ctx.events.sync_profiles(ctx.vehicles.profiles())
                    st.rerun()

    note(f"Active Vehicle: <strong>{VEHICLE_ICONS.get(active_id, '')} {active['label']}</strong> — {VEHICLE_DESCRIPTIONS.get(active_id, '')}")

    st.subheader(f"Module Toggles for {active['label']}")
    st.write("You can customize individual module switches for this session:")

    current_modules = dict(ctx.config.modules())
    updated_modules = {}

    m_col1, m_col2 = st.columns(2)
    module_names = list(current_modules.keys())

    for idx, name in enumerate(module_names):
        target_col = m_col1 if idx % 2 == 0 else m_col2
        with target_col:
            val = st.checkbox(
                f"{MODULE_LABELS.get(name, name)}",
                value=bool(current_modules[name]),
                key=f"chk_mod_{name}",
            )
            updated_modules[name] = val

    if st.button("Apply & Save Module Switches", type="primary", key="btn_save_mods"):
        ctx.vehicles.set_modules(updated_modules)
        ctx.events.sync_profiles(ctx.vehicles.profiles())
        st.success(f"Safety configuration updated and saved for {active['label']}!")
        st.rerun()

