"""Shared dashboard chrome."""

from __future__ import annotations

import streamlit as st

MODULE_LABELS = {
    "object_detection": "Object detection",
    "pothole_detection": "Pothole detection",
    "window_monitoring": "Window monitoring",
    "drowsiness_detection": "Drowsiness detection",
}


def inject() -> None:
    st.markdown(
        """
        <style>
        .stApp { background: #0B1220; color: #E6EDF7; }
        section[data-testid="stSidebar"] {
            background: #0E1728;
            border-right: 1px solid #1E2A40;
        }
        .dg-kicker {
            color: #8EA0BD;
            letter-spacing: 0.14em;
            font-size: 0.72rem;
            text-transform: uppercase;
            margin-bottom: 0.15rem;
        }
        .dg-title {
            font-size: 1.7rem;
            font-weight: 600;
            letter-spacing: -0.03em;
            margin: 0;
        }
        .dg-sub { color: #8EA0BD; margin-top: 0.2rem; }
        div[data-testid="stMetric"] {
            background: #121C2F;
            border: 1px solid #243049;
            border-radius: 12px;
            padding: 0.7rem 0.9rem;
        }
        .dg-note {
            background: #121C2F;
            border: 1px solid #243049;
            border-radius: 12px;
            padding: 0.85rem 1rem;
            color: #C5D2E6;
            margin-bottom: 0.8rem;
        }
        .dg-note strong { color: #E6EDF7; }
        .dg-off { color: #F0C36A; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def header(title: str, subtitle: str) -> None:
    st.markdown(f"<div class='dg-kicker'>DriveGuard AI</div>", unsafe_allow_html=True)
    st.markdown(f"<div class='dg-title'>{title}</div>", unsafe_allow_html=True)
    st.markdown(f"<p class='dg-sub'>{subtitle}</p>", unsafe_allow_html=True)


def note(text: str) -> None:
    st.markdown(f"<div class='dg-note'>{text}</div>", unsafe_allow_html=True)
