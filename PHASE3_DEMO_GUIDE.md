# DriveGuard AI — Phase 3 Presentation & Live Demonstration Guide

**Tagline:** *Every Journey. Safer.*

---

## 1. Pre-Demo Launch Checklist (Takes ~20 Seconds)

Open a terminal in `c:\Users\abhin\Downloads\miniprjrct` and start the integrated FastAPI + React PWA server:

```powershell
.venv311\Scripts\python.exe -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

- **Desktop / Laptop Browser:** Open `http://localhost:8000`
- **Mobile Phone on Same Wi-Fi:**
  - Open `https://<your-tunnel-or-https-url>` for live front-facing camera permission (required by browser `getUserMedia` security rules).
  - Over plain HTTP on `http://<PC-IP>:8000`, the UI, Analytics, AI Model Centre, Alerts, and **Demo Cabin Feed** mode work immediately without HTTPS.

---

## 2. Live Walkthrough Script (5 Minutes)

### Step 1: Home Dashboard (`/`)
- Point out the automotive dark cockpit (`#07111F`), custom Shield + Eye SVG logo, **AI Engine Online** status (`MediaPipe FaceLandmarker + YOLOv8n`), and live SQLite telemetry summary.
- Click **Start Monitoring**.

### Step 2: Live Driver Monitoring (`/monitor`)
- Allow front-facing camera access (or click **Demo Video** if presenting without a webcam).
- Click **Start Monitoring**.
- Show real-time WebSocket metrics:
  1. **Normal Driving:** Eyes open -> EAR ~`0.28–0.33`, Status = `NORMAL`, live eye/mouth landmarks and 3D head pose vector rendered on the overlay canvas.
  2. **Brief Blink Test:** Blink naturally -> show that the 0.25s temporal grace filter prevents false drowsiness alerts.
  3. **Prolonged Eye Closure:** Close eyes for `~1 second` -> Status transitions to `CRITICAL` (`PROLONGED_EYE_CLOSURE`), red HUD ring appears, and browser Speech Synthesis speaks the warning.
  4. **Yawning Test:** Open mouth wide for `~1 second` -> `MAR` spikes above `0.58`, triggering `WARNING` (`YAWNING`).
  5. **Looking Away / Distraction:** Turn head left/right (`|Yaw| > 24°`) for `~1.5s` -> triggers `DISTRACTION`.
  6. **Phone Usage Test:** Hold a smartphone clearly in front of the cabin camera -> `YOLOv8n` (COCO class 67) draws a red `PHONE` bounding box and raises `CRITICAL` alert.
- Click **Stop** to save the completed session summary to SQLite.

### Step 3: Driver Alerts (`/alerts`)
- Show deduplicated alerts logged in SQLite with timestamp, severity badge (`WARNING` / `CRITICAL`), confidence, recommended action, and click **Acknowledge**.

### Step 4: Analytics (`/analytics`)
- Show real session duration, event counts, **Event Distribution Bar Chart**, **Peak Risk Trend Area Chart**, and **Inspect** on a session report.
- Highlight the explicit prototype disclaimer: the risk score (`0–100`) is a heuristic indicator, not a clinical/medical prediction.

### Step 5: AI Model Centre (`/models`)
- Show loaded existing models (`models/face_landmarker.task`, `yolov8n.pt`, plus legacy `pose_landmarker_lite.task` and `pothole_yolov8s.pt`).
- Show live processed frames, inference latency (`ms`), FPS, and real labelled evaluation metrics (**Accuracy, Precision, Recall, F1-score, Confusion Matrix**) computed directly by `backend/evaluation/evaluate_models.py` (no fabricated numbers).

### Step 6: Mobile PWA Installation & Settings (`/settings`)
- Show camera selector, configurable EAR / closure / yaw / phone thresholds, audio toggle, privacy policy (zero continuous raw video saved), and Android **"Install App / Add to Home Screen"** PWA support.
