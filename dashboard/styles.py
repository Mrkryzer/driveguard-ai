"""Professional Dark Graphite & Amber Automotive Styling."""

from __future__ import annotations

import streamlit as st

MODULE_LABELS = {
    "object_detection": "Object detection (YOLOv8)",
    "pothole_detection": "Road distress / Pothole (RDD2022)",
    "window_monitoring": "Window intrusion (PoseLandmarker)",
    "drowsiness_detection": "Driver drowsiness (FaceLandmarker)",
}


def inject() -> None:
    st.markdown(
        """
        <style>
        /* Base Dark Graphite Architecture */
        .stApp {
            background-color: #0B0E14;
            color: #E2E8F0;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
        }

        /* Sidebar Styling */
        section[data-testid="stSidebar"] {
            background-color: #0F131C;
            border-right: 1px solid #1C2331;
        }

        /* Headers and Kickers */
        .dg-kicker {
            color: #FF9800;
            letter-spacing: 0.16em;
            font-size: 0.72rem;
            font-weight: 700;
            text-transform: uppercase;
            margin-bottom: 0.2rem;
        }
        .dg-title {
            font-size: 1.85rem;
            font-weight: 700;
            letter-spacing: -0.03em;
            color: #F8FAFC;
            margin: 0;
            line-height: 1.2;
        }
        .dg-sub {
            color: #94A3B8;
            font-size: 0.92rem;
            margin-top: 0.3rem;
            margin-bottom: 1.2rem;
            line-height: 1.4;
        }

        /* Metrics & Engineering Cards */
        div[data-testid="stMetric"] {
            background: #131824;
            border: 1px solid #1F2839;
            border-left: 3px solid #FF9800;
            border-radius: 8px;
            padding: 0.75rem 1rem;
            box-shadow: 0 2px 6px rgba(0, 0, 0, 0.35);
        }
        div[data-testid="stMetric"] label {
            color: #94A3B8 !important;
            font-size: 0.78rem !important;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            font-weight: 600;
        }
        div[data-testid="stMetric"] div[data-testid="stMetricValue"] {
            color: #F8FAFC !important;
            font-size: 1.45rem !important;
            font-weight: 700 !important;
            font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace !important;
        }

        /* Note Callout Card */
        .dg-note {
            background: #131824;
            border: 1px solid #1F2839;
            border-left: 3px solid #FF9800;
            border-radius: 8px;
            padding: 0.9rem 1.1rem;
            color: #CBD5E1;
            margin-bottom: 1rem;
            font-size: 0.9rem;
            line-height: 1.5;
        }
        .dg-note strong {
            color: #F8FAFC;
        }

        /* Technical Badges */
        .dg-badge {
            display: inline-block;
            padding: 0.25rem 0.6rem;
            border-radius: 4px;
            font-size: 0.75rem;
            font-weight: 600;
            font-family: ui-monospace, SFMono-Regular, monospace;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }
        .dg-badge-active { background: #064E3B; color: #34D399; border: 1px solid #059669; }
        .dg-badge-danger { background: #7F1D1D; color: #FCA5A5; border: 1px solid #DC2626; }
        .dg-badge-caution { background: #78350F; color: #FCD34D; border: 1px solid #D97706; }
        .dg-badge-amber { background: #3B2005; color: #FFB74D; border: 1px solid #FF9800; }
        .dg-badge-neutral { background: #1E293B; color: #94A3B8; border: 1px solid #334155; }

        /* Buttons Styling */
        div.stButton > button {
            border-radius: 6px;
            font-weight: 600;
            letter-spacing: 0.02em;
            transition: all 0.2s ease;
        }
        div.stButton > button[kind="primary"] {
            background: #FF9800 !important;
            color: #0B0E14 !important;
            border: none !important;
            font-weight: 700 !important;
        }
        div.stButton > button[kind="primary"]:hover {
            background: #FFA726 !important;
            box-shadow: 0 0 12px rgba(255, 152, 0, 0.4) !important;
        }
        div.stButton > button[kind="secondary"] {
            background: #171E2D !important;
            color: #E2E8F0 !important;
            border: 1px solid #28354A !important;
        }
        div.stButton > button[kind="secondary"]:hover {
            border-color: #FF9800 !important;
            color: #FF9800 !important;
        }

        /* Tabs Styling */
        button[data-baseweb="tab"] {
            color: #94A3B8 !important;
            font-weight: 600 !important;
        }
        button[data-baseweb="tab"][aria-selected="true"] {
            color: #FF9800 !important;
            border-bottom-color: #FF9800 !important;
        }

        /* Dataframe table styling */
        div[data-testid="stDataFrame"] {
            border: 1px solid #1F2839;
            border-radius: 8px;
            overflow: hidden;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def header(title: str, subtitle: str) -> None:
    st.markdown(f"<div class='dg-kicker'>DriveGuard AI — Active Safety Engine</div>", unsafe_allow_html=True)
    st.markdown(f"<div class='dg-title'>{title}</div>", unsafe_allow_html=True)
    st.markdown(f"<p class='dg-sub'>{subtitle}</p>", unsafe_allow_html=True)


def note(text: str) -> None:
    st.markdown(f"<div class='dg-note'>{text}</div>", unsafe_allow_html=True)
