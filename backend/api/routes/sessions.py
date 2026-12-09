"""Session management & report endpoints."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException

from backend.core_container import get_container
from backend.schemas.api_schemas import SessionCreateRequest, SessionStopRequest

router = APIRouter(prefix="/api/sessions", tags=["sessions"])


def _generate_session_id() -> str:
    stamp = datetime.now(timezone.utc).strftime("%H%M%S")
    short = uuid.uuid4().hex[:4].upper()
    return f"DG-{stamp}-{short}"


@router.post("")
def create_session(payload: SessionCreateRequest | None = None):
    c = get_container()
    req = payload or SessionCreateRequest()
    c.db.ensure_driver(req.driver_id, name=req.driver_name, vehicle_label=req.vehicle_type.title())
    session_id = _generate_session_id()
    session = c.db.create_session(
        session_id=session_id,
        driver_id=req.driver_id,
        vehicle_type=req.vehicle_type,
        camera_label=req.camera_label,
    )
    c.risk_engine.reset_session(session_id)
    c.inference.clear_session(session_id)
    return session


@router.get("")
def list_sessions(limit: int = 50):
    c = get_container()
    sessions = c.db.list_sessions(limit=limit)
    return {"sessions": sessions, "count": len(sessions)}


@router.get("/{session_id}")
def get_session(session_id: str):
    c = get_container()
    session = c.db.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session {session_id} not found")
    return session


@router.post("/{session_id}/stop")
def stop_session(session_id: str, payload: SessionStopRequest | None = None):
    c = get_container()
    existing = c.db.get_session(session_id)
    if not existing:
        raise HTTPException(status_code=404, detail=f"Session {session_id} not found")
    dur = payload.duration_seconds if payload else None
    stopped = c.db.stop_session(session_id, duration_seconds=dur)
    c.risk_engine.reset_session(session_id)
    c.inference.clear_session(session_id)
    return stopped


@router.get("/{session_id}/report")
def get_session_report(session_id: str):
    c = get_container()
    session = c.db.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session {session_id} not found")
    events = c.db.get_session_events(session_id, limit=200)
    alerts = c.db.get_session_alerts(session_id, limit=100)

    breakdown: dict[str, int] = {}
    for ev in events:
        etype = ev["event_type"]
        breakdown[etype] = breakdown.get(etype, 0) + 1

    return {
        "session": session,
        "summary": {
            "total_events": len(events),
            "total_alerts": len(alerts),
            "event_breakdown": breakdown,
            "max_risk_score": session.get("max_risk_score", 0.0),
            "final_driver_status": session.get("final_driver_status", "NORMAL"),
            "disclaimer": "Risk score is a prototype heuristic indicator, not a medically validated assessment.",
        },
        "events": events,
        "alerts": alerts,
    }
