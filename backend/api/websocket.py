"""Real-time WebSocket endpoint (/ws/monitor/{session_id}) for mobile camera frames."""

from __future__ import annotations

import asyncio
import json
import logging
import time
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from backend.core_container import get_container

logger = logging.getLogger("driveguard.ws")
router = APIRouter()


def _build_detections_list(face_res: dict, phone_detections: list[dict], risk_res: dict, frame_shape: tuple[int, int]) -> list[dict[str, Any]]:
    detections: list[dict[str, Any]] = []
    h, w = frame_shape[:2]

    if face_res.get("face_detected"):
        coords = face_res.get("landmarks") or []
        bbox = None
        if coords:
            xs = [pt[0] for pt in coords]
            ys = [pt[1] for pt in coords]
            bbox = [round(min(xs), 1), round(min(ys), 1), round(max(xs), 1), round(max(ys), 1)]

        closed_dur = float(face_res.get("closed_duration_s") or 0.0)
        eye_state = "CLOSED" if closed_dur > 0.0 else "OPEN"
        detections.append({
            "type": "face_and_eyes",
            "label": f"Face ({face_res.get('primary_cause', 'ATTENTIVE')})",
            "status": eye_state,
            "confidence": 1.0,
            "bbox": bbox,
            "details": {
                "ear": face_res.get("ear"),
                "mar": face_res.get("mar"),
                "closed_duration_s": closed_dur,
                "yawn_duration_s": face_res.get("yawn_duration_s"),
                "perclos_pct": face_res.get("perclos_pct"),
                "head_pose": face_res.get("head_pose"),
            },
        })

    for phone in phone_detections:
        detections.append({
            "type": "phone_usage",
            "label": "Cell Phone",
            "status": "DETECTED",
            "confidence": phone.get("confidence", 0.0),
            "bbox": phone.get("box"),
            "details": {"class_id": phone.get("class_id", 67), "frame_size": [w, h]},
        })

    for ev in risk_res.get("active_events") or []:
        detections.append({
            "type": ev["event_type"].lower(),
            "label": ev["label"],
            "status": ev["severity"],
            "confidence": ev["confidence"],
            "bbox": None,
            "details": {"duration_s": ev.get("duration_s", 0.0), "action": ev.get("action")},
        })

    return detections


@router.websocket("/ws/monitor/{session_id}")
async def monitor_websocket(websocket: WebSocket, session_id: str) -> None:
    c = get_container()
    await websocket.accept()

    # Auto-register session if client connects directly to a session_id
    if c.db.get_session(session_id) is None:
        c.db.create_session(session_id=session_id, driver_id="DRV-001", vehicle_type="car")

    logger.info(f"WebSocket monitor connected: session={session_id}")

    session_start_mono = time.perf_counter()
    fps_window_start = session_start_mono
    fps_window_frames = 0
    current_fps = 0.0
    session_frames = 0
    total_ms = 0.0

    try:
        while True:
            # Wait for next frame payload (bytes or text JSON)
            message = await websocket.receive()
            if message.get("type") == "websocket.disconnect":
                break

            # Drain any stale queued frames so only the newest available frame is processed
            while True:
                try:
                    newer = await asyncio.wait_for(websocket.receive(), timeout=0.001)
                    if newer.get("type") == "websocket.disconnect":
                        message = newer
                        break
                    message = newer
                except asyncio.TimeoutError:
                    break

            if message.get("type") == "websocket.disconnect":
                break

            frame = None
            if message.get("bytes"):
                frame = c.frame_processor.decode_bytes(message["bytes"])
            elif message.get("text"):
                txt = message["text"]
                if txt == "ping":
                    await websocket.send_json({"type": "pong", "session_id": session_id})
                    continue
                try:
                    payload = json.loads(txt)
                    if payload.get("type") == "ping":
                        await websocket.send_json({"type": "pong", "session_id": session_id})
                        continue
                    if payload.get("image"):
                        frame = c.frame_processor.decode_base64(payload["image"])
                except Exception as exc:
                    await websocket.send_json({"error": f"Invalid JSON frame payload: {exc}"})
                    continue

            if frame is None:
                continue

            # Run phone detection every 2nd frame to maintain high FPS while keeping continuous coverage
            run_phone = (session_frames % 2 == 0)

            # Execute actual AI inference off the async event loop
            infer_out = await asyncio.to_thread(
                c.inference.process_driver_frame,
                session_id,
                frame,
                None,
                run_phone,
            )

            face_res = infer_out["face_result"]
            phone_detections = infer_out["phone_detections"]
            inference_ms = infer_out["inference_ms"]

            risk_res = c.risk_engine.evaluate(
                session_id=session_id,
                face_res=face_res,
                phone_detections=phone_detections,
            )

            now_iso = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
            emitted_alert = c.alert_service.process_events(
                session_id=session_id,
                timestamp=now_iso,
                risk_result=risk_res,
                face_res=face_res,
            )

            # Update FPS & session metrics
            session_frames += 1
            fps_window_frames += 1
            total_ms += inference_ms
            now_mono = time.perf_counter()
            if now_mono - fps_window_start >= 1.0:
                current_fps = round(fps_window_frames / (now_mono - fps_window_start), 1)
                fps_window_frames = 0
                fps_window_start = now_mono
            elif current_fps == 0.0 and inference_ms > 0:
                current_fps = round(min(30.0, 1000.0 / max(10.0, inference_ms)), 1)

            avg_ms = round(total_ms / session_frames, 1)
            elapsed_s = round(now_mono - session_start_mono, 1)

            # Persist running session stats periodically (every 10 frames) to limit SQLite writes
            if session_frames == 1 or session_frames % 10 == 0:
                c.db.update_session_metrics(
                    session_id=session_id,
                    frames_processed=session_frames,
                    avg_inference_ms=avg_ms,
                    avg_fps=current_fps,
                    max_risk_score=risk_res["max_risk_score"],
                    driver_status=risk_res["driver_status"],
                    duration_seconds=elapsed_s,
                )

            # Compact face eye/mouth landmarks for lightweight canvas overlay on phone
            eyes = face_res.get("eye_points") or {}
            head_pose = face_res.get("head_pose") or {}
            coords = face_res.get("landmarks") or []
            nose_pt = [round(coords[1][0], 1), round(coords[1][1], 1)] if len(coords) > 1 else None
            face_bbox = None
            if coords:
                xs = [pt[0] for pt in coords]
                ys = [pt[1] for pt in coords]
                face_bbox = [round(min(xs), 1), round(min(ys), 1), round(max(xs), 1), round(max(ys), 1)]

            h, w = frame.shape[:2]
            closed_dur = float(face_res.get("closed_duration_s") or 0.0)
            yawn_dur = float(face_res.get("yawn_duration_s") or 0.0)

            if not face_res.get("face_detected"):
                eye_status = "NO_FACE"
                drowsiness_status = "SEARCHING"
                head_status = "UNKNOWN"
            else:
                eye_status = "CLOSED" if closed_dur >= 0.15 else "OPEN"
                if any(e["event_type"] in ("PROLONGED_EYE_CLOSURE", "HEAD_NOD_OFF") for e in risk_res["active_events"]):
                    drowsiness_status = "CRITICAL_DROWSY"
                elif any(e["event_type"] in ("DROWSINESS", "YAWNING") for e in risk_res["active_events"]):
                    drowsiness_status = "FATIGUE_WARNING"
                else:
                    drowsiness_status = "ALERT"

                if head_pose.get("nod_detected"):
                    head_status = "HEAD_NOD"
                elif abs(float(head_pose.get("yaw") or 0.0)) > float(c.settings.get("yaw_threshold_deg", 24.0)):
                    head_status = "LOOKING_AWAY"
                else:
                    head_status = "FORWARD"

            response_payload = {
                "session_id": session_id,
                "timestamp": now_iso,
                "driver_status": risk_res["driver_status"],
                "detections": _build_detections_list(face_res, phone_detections, risk_res, frame.shape),
                "metrics": {
                    "inference_ms": inference_ms,
                    "fps": current_fps,
                    "frames_processed": session_frames,
                    "duration_seconds": elapsed_s,
                },
                "telemetry": {
                    "frame_width": w,
                    "frame_height": h,
                    "face_detected": bool(face_res.get("face_detected")),
                    "face_bbox": face_bbox,
                    "eye_status": eye_status,
                    "drowsiness_status": drowsiness_status,
                    "head_position": head_status,
                    "phone_detected": len(phone_detections) > 0,
                    "phone_boxes": [p["box"] for p in phone_detections],
                    "phone_confidence": max((p["confidence"] for p in phone_detections), default=0.0),
                    "ear": face_res.get("ear"),
                    "mar": face_res.get("mar"),
                    "closed_duration_s": closed_dur,
                    "yawn_duration_s": yawn_dur,
                    "perclos_pct": face_res.get("perclos_pct", 0.0),
                    "fatigue_score": face_res.get("fatigue_score", 0),
                    "calibration_status": face_res.get("calibration_status", ""),
                    "calibrated_threshold": face_res.get("calibrated_threshold"),
                    "pitch": head_pose.get("pitch", 0.0),
                    "yaw": head_pose.get("yaw", 0.0),
                    "roll": head_pose.get("roll", 0.0),
                    "nose_point": nose_pt,
                    "nose_endpoint": list(head_pose["nose_endpoint"]) if head_pose.get("nose_endpoint") else None,
                    "left_eye_points": [[round(p[0], 1), round(p[1], 1)] for p in (eyes.get("left") or [])],
                    "right_eye_points": [[round(p[0], 1), round(p[1], 1)] for p in (eyes.get("right") or [])],
                    "mouth_points": [[round(p[0], 1), round(p[1], 1)] for p in (face_res.get("mouth_points") or [])],
                },
                "risk": {
                    "score": risk_res["risk_score"],
                    "max_score": risk_res["max_risk_score"],
                    "is_medical_prediction": False,
                    "methodology": risk_res["methodology"],
                    "active_events": risk_res["active_events"],
                },
                "alert": emitted_alert,
            }

            await websocket.send_json(response_payload)

    except WebSocketDisconnect:
        logger.info(f"WebSocket monitor disconnected: session={session_id}")
    except Exception as exc:
        logger.warning(f"WebSocket monitor error (session={session_id}): {exc}")
    finally:
        # Final flush of session telemetry without forcing COMPLETED unless stopped via API
        if session_frames > 0:
            avg_ms = round(total_ms / session_frames, 1)
            elapsed_s = round(time.perf_counter() - session_start_mono, 1)
            state = c.risk_engine._sessions.get(session_id)
            c.db.update_session_metrics(
                session_id=session_id,
                frames_processed=session_frames,
                avg_inference_ms=avg_ms,
                avg_fps=current_fps,
                max_risk_score=state.max_risk_score if state else 0.0,
                driver_status="NORMAL",
                duration_seconds=elapsed_s,
            )
