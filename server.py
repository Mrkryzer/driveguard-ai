"""DRIVEGUARD AI — Mobile-First ASGI Server & Real-Time WebSocket Inference Bridge.

Serves the mobile-responsive PWA frontend and handles live camera stream
inference via WebSockets, linking mobile client frames directly to the
central SafetyEngine and AI subsystems.
"""

from __future__ import annotations

import base64
import json
import logging
import os
from pathlib import Path
import time
from typing import Any

# Ensure Ultralytics isolates runtime settings in workspace
os.environ.setdefault("YOLO_CONFIG_DIR", str(Path(__file__).resolve().parent / ".yolo"))

import cv2
import numpy as np
from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
from starlette.responses import JSONResponse, RedirectResponse
from starlette.routing import Mount, Route, WebSocketRoute
from starlette.staticfiles import StaticFiles
from starlette.websockets import WebSocket, WebSocketDisconnect

from alerts.alert_manager import AlertManager
from alerts.voice_alert import VoiceAlert
from core.config_manager import ConfigManager
from core.engine import SafetyEngine
from core.event_manager import EventManager
from core.vehicle_manager import VehicleManager
from database.db import Database

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("driveguard.server")

# 1. Initialize Singletons
ROOT = Path(__file__).resolve().parent
cfg_mgr = ConfigManager(ROOT / "config.yaml")
db = Database(ROOT / "data" / "driveguard.db")
db.initialize()
events = EventManager(db)
voice = VoiceAlert()
alerts = AlertManager(voice, events)
engine = SafetyEngine(cfg_mgr, alerts=alerts)
vehicles = VehicleManager(cfg_mgr)

# Ensure mobile static directory exists
MOBILE_DIR = ROOT / "mobile"
MOBILE_DIR.mkdir(exist_ok=True)


# 2. REST API Handlers
async def api_status(request) -> JSONResponse:
    """Return overall operational status, active profile, modules, and GPS telemetry."""
    active_profile = vehicles.active()
    module_rows = engine.module_rows()
    counts = events.counts()
    gps_snap = engine.gps.snapshot()
    return JSONResponse({
        "status": "online",
        "system": "DriveGuard AI",
        "vehicle": active_profile,
        "modules": module_rows,
        "counts": counts,
        "gps": {
            "speed_kmh": round(gps_snap.get("speed_kmh", 40.0), 1),
            "heading_deg": round(gps_snap.get("heading_deg", 90.0), 0),
            "latitude": round(gps_snap.get("latitude", 12.9716), 5),
            "longitude": round(gps_snap.get("longitude", 77.5946), 5),
            "running": gps_snap.get("running", True),
        },
    })


async def api_vehicles(request) -> JSONResponse:
    """Return all configured vehicle profiles."""
    return JSONResponse({
        "profiles": vehicles.profiles(),
        "active": vehicles.active(),
    })


async def api_select_vehicle(request) -> JSONResponse:
    """Select active vehicle profile."""
    try:
        body = await request.json()
        veh_id = body.get("vehicle_type")
        if not veh_id:
            return JSONResponse({"error": "Missing vehicle_type"}, status_code=400)
        updated = vehicles.select(veh_id)
        return JSONResponse({"success": True, "active": updated})
    except Exception as exc:
        return JSONResponse({"error": str(exc)}, status_code=500)


async def api_modules(request) -> JSONResponse:
    """Return detailed module readiness and enabled states."""
    return JSONResponse({"modules": engine.module_rows()})


async def api_toggle_module(request) -> JSONResponse:
    """Enable or disable a specific safety module."""
    try:
        body = await request.json()
        mod_name = body.get("module")
        enabled = body.get("enabled")
        if mod_name is None or enabled is None:
            return JSONResponse({"error": "Missing module or enabled parameter"}, status_code=400)
        current = cfg_mgr.modules()
        current[mod_name] = bool(enabled)
        cfg_mgr.update_modules(current)
        cfg_mgr.save()
        return JSONResponse({"success": True, "modules": engine.module_rows()})
    except Exception as exc:
        return JSONResponse({"error": str(exc)}, status_code=500)


async def api_events(request) -> JSONResponse:
    """Return recent recorded safety incidents from SQLite."""
    limit = int(request.query_params.get("limit", 25))
    severity = request.query_params.get("severity")
    hazard_type = request.query_params.get("hazard_type")
    recent_items = events.recent(limit=limit, severity=severity, hazard_type=hazard_type)
    return JSONResponse({
        "counts": events.counts(),
        "events": recent_items,
    })


async def api_clear_events(request) -> JSONResponse:
    """Erase incident history and disk snapshots."""
    try:
        deleted = events.clear_history(delete_snapshots=True)
        return JSONResponse({"success": True, "deleted_count": deleted})
    except Exception as exc:
        return JSONResponse({"error": str(exc)}, status_code=500)


async def redirect_root(request) -> RedirectResponse:
    """Redirect root access to the mobile interface."""
    return RedirectResponse(url="/mobile/")


# 3. Live WebSocket Camera Inference Bridge
async def websocket_stream(websocket: WebSocket) -> None:
    """High-performance WebSocket endpoint streaming mobile camera frames to SafetyEngine."""
    await websocket.accept()
    active_role = websocket.query_params.get("role", "forward")
    logger.info(f"Mobile camera client connected via WebSocket (initial role: {active_role}).")

    last_time = time.perf_counter()
    frame_count = 0
    fps = 0.0

    try:
        while True:
            # Client can send text (control msg or JSON with base64 image) or raw binary JPEG
            message = await websocket.receive()
            t_start = time.perf_counter()

            role = active_role
            return_annotated = False
            img_bgr = None

            if "bytes" in message and message["bytes"]:
                # Binary JPEG payload directly from phone
                nparr = np.frombuffer(message["bytes"], np.uint8)
                img_bgr = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

            elif "text" in message and message["text"]:
                try:
                    payload = json.loads(message["text"])
                    if payload.get("type") == "set_role":
                        active_role = payload.get("role", "forward")
                        logger.info(f"WebSocket client role switched to: {active_role}")
                        await websocket.send_json({"type": "role_changed", "role": active_role})
                        continue

                    role = payload.get("role", active_role)
                    return_annotated = bool(payload.get("return_annotated", False))
                    data_uri = payload.get("image", "")

                    if data_uri:
                        if "," in data_uri:
                            data_uri = data_uri.split(",", 1)[1]
                        raw_bytes = base64.b64decode(data_uri)
                        nparr = np.frombuffer(raw_bytes, np.uint8)
                        img_bgr = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                except Exception as parse_err:
                    await websocket.send_json({"error": f"Invalid payload: {parse_err}"})
                    continue

            if img_bgr is None:
                continue

            # Process frame through central SafetyEngine
            try:
                if role == "cabin":
                    annotated, hazards = engine._process_cabin(img_bgr)
                else:
                    annotated, hazards = engine._process_forward(img_bgr)
            except Exception as proc_err:
                logger.error(f"Inference error on WebSocket frame: {proc_err}")
                annotated = img_bgr
                hazards = []

            # Calculate FPS and latency
            t_end = time.perf_counter()
            latency_ms = round((t_end - t_start) * 1000.0, 1)
            frame_count += 1
            if t_end - last_time >= 1.0:
                fps = round(frame_count / (t_end - last_time), 1)
                frame_count = 0
                last_time = t_end

            # Formulate structured detections payload
            danger_hazards = [h for h in hazards if h.get("severity") == "danger"]
            caution_hazards = [h for h in hazards if h.get("severity") == "caution"]

            if danger_hazards:
                hazard_level = "danger"
            elif caution_hazards:
                hazard_level = "caution"
            else:
                hazard_level = "safe"

            response_data = {
                "type": "detections",
                "role": role,
                "latency_ms": latency_ms,
                "fps": fps,
                "hazard_level": hazard_level,
                "hazards": hazards,
                "danger_count": len(danger_hazards),
                "caution_count": len(caution_hazards),
                "total_count": len(hazards),
            }

            # Always attach compressed annotated JPEG frame so mobile displays exact PC visual feedback
            if annotated is not None:
                _, enc_buf = cv2.imencode(".jpg", annotated, [cv2.IMWRITE_JPEG_QUALITY, 68])
                response_data["annotated_b64"] = base64.b64encode(enc_buf).decode("ascii")

            if role == "cabin":
                response_data["cabin_telemetry"] = getattr(engine, "last_cabin_telemetry", {})

            await websocket.send_json(response_data)

    except WebSocketDisconnect:
        logger.info("Mobile camera client disconnected.")
    except Exception as exc:
        logger.warning(f"WebSocket session error: {exc}")


# 4. Routing Table
routes = [
    Route("/", endpoint=redirect_root),
    Route("/api/status", endpoint=api_status, methods=["GET"]),
    Route("/api/vehicles", endpoint=api_vehicles, methods=["GET"]),
    Route("/api/vehicles/select", endpoint=api_select_vehicle, methods=["POST"]),
    Route("/api/modules", endpoint=api_modules, methods=["GET"]),
    Route("/api/modules/toggle", endpoint=api_toggle_module, methods=["POST"]),
    Route("/api/events", endpoint=api_events, methods=["GET"]),
    Route("/api/events/clear", endpoint=api_clear_events, methods=["POST"]),
    WebSocketRoute("/ws/stream", endpoint=websocket_stream),
    Mount("/mobile", app=StaticFiles(directory=str(MOBILE_DIR), html=True), name="mobile"),
]

middleware = [
    Middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )
]

app = Starlette(debug=False, routes=routes, middleware=middleware)

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    print("=" * 65)
    print("DRIVEGUARD AI — MOBILE-FIRST ENGINE SERVER")
    print(f"  Mobile App PWA:   http://localhost:{port}/mobile/")
    print(f"  REST API:         http://localhost:{port}/api/status")
    print(f"  WebSocket Stream: ws://localhost:{port}/ws/stream")
    print("=" * 65)
    uvicorn.run(app, host="0.0.0.0", port=port, log_level="info")
