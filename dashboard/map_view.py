"""Interactive vehicle route and incident map using Folium."""

from __future__ import annotations

import folium
import streamlit as st
from streamlit_folium import st_folium

from dashboard.styles import header, note


def render(ctx) -> None:
    header("GPS Route & Hazard Map", "Real-time vehicle position and geographic incident markers.")

    gps = ctx.engine.gps.snapshot()
    lat = gps.get("latitude", 12.9716)
    lon = gps.get("longitude", 77.5946)
    speed = gps.get("speed_kmh", 40.0)
    heading = gps.get("heading_deg", 90.0)
    track = gps.get("track", [])

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("Latitude", f"{lat:.5f}")
    with c2:
        st.metric("Longitude", f"{lon:.5f}")
    with c3:
        st.metric("Speed", f"{speed:.1f} km/h")
    with c4:
        st.metric("Heading", f"{heading:.0f}°")

    # Motion control buttons for simulated GPS
    m1, m2, m3, m4 = st.columns([1, 1, 1, 2])
    with m1:
        if st.button("Accelerate (+10)", key="btn_gps_acc"):
            ctx.engine.gps.set_motion(speed_kmh=speed + 10, heading_deg=heading)
    with m2:
        if st.button("Brake (-10)", key="btn_gps_brk"):
            ctx.engine.gps.set_motion(speed_kmh=max(0.0, speed - 10), heading_deg=heading)
    with m3:
        if st.button("Turn (+15°)", key="btn_gps_turn"):
            ctx.engine.gps.set_motion(speed_kmh=speed, heading_deg=(heading + 15) % 360)
    with m4:
        if gps["running"]:
            if st.button("Pause GPS Track", key="btn_gps_toggle"):
                ctx.engine.gps.stop()
        else:
            if st.button("Resume GPS Track", type="primary", key="btn_gps_toggle"):
                ctx.engine.gps.start()

    # Create Folium Map
    fmap = folium.Map(location=[lat, lon], zoom_start=15, tiles="CartoDB dark_matter")

    # Add breadcrumb trail
    if len(track) > 1:
        folium.PolyLine(track, color="#4C8DFF", weight=4, opacity=0.8, tooltip="Vehicle Track").add_to(fmap)

    # Current vehicle marker
    active_profile = ctx.vehicles.active()
    folium.Marker(
        [lat, lon],
        popup=f"<strong>{active_profile['label']}</strong><br>Speed: {speed:.1f} km/h<br>Heading: {heading:.0f}°",
        tooltip="Vehicle Position",
        icon=folium.Icon(color="blue", icon="car", prefix="fa"),
    ).add_to(fmap)

    # Add past incident markers
    recent_events = ctx.events.recent(limit=30)
    for ev in recent_events:
        e_lat = ev.get("latitude")
        e_lon = ev.get("longitude")
        if e_lat is not None and e_lon is not None and (e_lat, e_lon) != (lat, lon):
            sev = ev.get("severity", "caution")
            color = "red" if sev == "danger" else "orange"
            folium.CircleMarker(
                location=[e_lat, e_lon],
                radius=6,
                color=color,
                fill=True,
                fill_color=color,
                fill_opacity=0.7,
                popup=f"Hazard: {ev.get('hazard_type')}<br>Severity: {sev}<br>Time: {ev.get('timestamp')}",
            ).add_to(fmap)

    st_folium(fmap, width="100%", height=480, returned_objects=[])

