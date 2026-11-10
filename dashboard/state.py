"""Process-wide services. Streamlit reruns the script; these objects stay put."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import streamlit as st

from alerts.alert_manager import AlertManager
from alerts.notification_manager import NotificationManager
from alerts.voice_alert import VoiceAlert
from core.config_manager import ConfigManager
from core.engine import SafetyEngine
from core.event_manager import EventManager
from core.vehicle_manager import VehicleManager
from database.db import Database

ROOT = Path(__file__).resolve().parents[1]


@dataclass
class Context:
    root: Path
    config: ConfigManager
    database: Database
    events: EventManager
    vehicles: VehicleManager
    engine: SafetyEngine
    voice: VoiceAlert
    alerts: AlertManager
    notifications: NotificationManager


@st.cache_resource
def get_context() -> Context:
    config = ConfigManager(ROOT / "config.yaml")
    database = Database(ROOT / "data" / "driveguard.db")
    database.initialize()
    events = EventManager(database)
    vehicles = VehicleManager(config)
    events.sync_profiles(vehicles.profiles())
    voice = VoiceAlert()
    alerts = AlertManager(voice, events)
    engine = SafetyEngine(config, alerts=alerts)
    notifications = NotificationManager(events)
    return Context(
        root=ROOT,
        config=config,
        database=database,
        events=events,
        vehicles=vehicles,
        engine=engine,
        voice=voice,
        alerts=alerts,
        notifications=notifications,
    )
