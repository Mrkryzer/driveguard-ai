"""Analytics & driver alert history endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from backend.core_container import get_container

router = APIRouter(prefix="/api", tags=["analytics"])


@router.get("/analytics/summary")
def analytics_summary():
    c = get_container()
    return c.db.get_analytics_summary()


@router.get("/alerts")
def list_alerts(limit: int = 50):
    c = get_container()
    alerts = c.db.get_recent_alerts(limit=limit)
    return {"alerts": alerts, "count": len(alerts)}


@router.post("/alerts/{alert_id}/ack")
def acknowledge_alert(alert_id: int):
    c = get_container()
    ok = c.db.acknowledge_alert(alert_id)
    if not ok:
        raise HTTPException(status_code=404, detail=f"Alert {alert_id} not found")
    return {"success": True, "alert_id": alert_id}
