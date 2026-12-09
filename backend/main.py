"""DriveGuard AI — Production FastAPI Backend Application.

Integrates existing MediaPipe FaceLandmarker + EAR/MAR/HeadPose DMS logic and
YOLOv8n phone/object detection over REST + WebSockets, plus serves the built
React PWA frontend when present.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.api.routes import analytics, models, sessions
from backend.api.websocket import router as ws_router
from backend.core_container import get_container
from backend.schemas.api_schemas import SettingsUpdateRequest

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("driveguard.fastapi")


def create_app() -> FastAPI:
    app = FastAPI(
        title="DriveGuard AI — Driver Monitoring Platform API",
        version="2.0.0",
        description="Real-time AI Driver Monitoring System powered by existing MediaPipe & YOLOv8 models.",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(sessions.router)
    app.include_router(analytics.router)
    app.include_router(models.router)
    app.include_router(ws_router)

    @app.get("/api/health")
    def health_check():
        c = get_container()
        inventory = c.inference.model_inventory()
        loaded_count = sum(1 for m in inventory if m["loaded"])
        return {
            "status": "ok",
            "service": "DriveGuard AI FastAPI Backend",
            "version": "2.0.0",
            "models_loaded": loaded_count,
            "models_total": len(inventory),
            "active_dms_models": [m["id"] for m in inventory if m["active_in_dms"] and m["loaded"]],
            "database_path": str(c.db.db_path),
        }

    @app.get("/api/settings")
    def get_settings():
        c = get_container()
        return {
            "settings": c.settings,
            "privacy": {
                "continuous_video_recording": False,
                "storage_policy": "Metadata, metrics, and alert timestamps only in local SQLite.",
            },
        }

    @app.put("/api/settings")
    def update_settings(payload: SettingsUpdateRequest):
        c = get_container()
        updated = c.update_settings(payload.model_dump(exclude_none=True))
        return {"success": True, "settings": updated}

    # Serve built React + Vite PWA if present in frontend/dist
    root_dir = Path(__file__).resolve().parents[1]
    dist_dir = root_dir / "frontend" / "dist"
    if dist_dir.exists() and (dist_dir / "index.html").exists():
        assets_dir = dist_dir / "assets"
        if assets_dir.exists():
            app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="pwa_assets")

        @app.get("/{full_path:path}")
        def serve_spa(full_path: str):
            # Do not shadow API or WebSocket paths
            if full_path.startswith("api/") or full_path.startswith("ws/"):
                raise HTTPException(status_code=404, detail="Not found")
            no_cache_headers = {
                "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
                "Pragma": "no-cache",
            }
            candidate = dist_dir / full_path
            if full_path and candidate.exists() and candidate.is_file():
                if full_path in ("sw.js", "registerSW.js", "manifest.webmanifest", "index.html"):
                    return FileResponse(str(candidate), headers=no_cache_headers)
                return FileResponse(str(candidate))
            return FileResponse(str(dist_dir / "index.html"), headers=no_cache_headers)

    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn

    port = int(os.environ.get("DRIVEGUARD_PORT", "8000"))
    uvicorn.run("backend.main:app", host="0.0.0.0", port=port, log_level="info")
