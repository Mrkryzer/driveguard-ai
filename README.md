# DRIVEGUARD AI — Intelligent Driver Detection System

[![Python 3.11](https://img.shields.io/badge/Python-3.11.9-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI%20%2B%20WebSockets-009688.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/Frontend-React%20%2B%20Vite%20PWA-2878E8.svg)](https://react.dev/)
[![YOLOv8](https://img.shields.io/badge/Ultralytics-YOLOv8-green.svg)](https://github.com/ultralytics/ultralytics)
[![MediaPipe Tasks](https://img.shields.io/badge/MediaPipe-Tasks%20Vision-orange.svg)](https://ai.google.dev/edge/mediapipe/solutions/guide)
[![SQLite WAL](https://img.shields.io/badge/Database-SQLite%20WAL-003B57.svg)](https://www.sqlite.org/)

**Category:** Driver Monitoring System (DMS)  
An AI-powered Driver Monitoring System that uses computer vision to detect driver presence, drowsiness, eye closure, yawning, distraction and other observable driver behaviours, providing real-time safety alerts.

> 📚 **Technical Documentation & Guides:**  
> - **Phase 3 Live Demonstration Guide:** [PHASE3_DEMO_GUIDE.md](file:///c:/Users/abhin/Downloads/miniprjrct/PHASE3_DEMO_GUIDE.md)  
> - **Environment Config Example:** [.env.example](file:///c:/Users/abhin/Downloads/miniprjrct/.env.example)  
> - **Technical Architecture Report:** [TECHNICAL_REPORT.md](file:///c:/Users/abhin/Downloads/miniprjrct/TECHNICAL_REPORT.md)  
> - **Empirical Benchmark Suite:** `python test_benchmark.py`

---

## 📱 Mobile-First PWA + FastAPI Quickstart (Phase 3 Platform)

### 1. Backend Setup (FastAPI + Existing Python AI)
```powershell
# Activate Python 3.11 environment
.venv311\Scripts\Activate.ps1

# Install dependencies (includes FastAPI, Uvicorn, Ultralytics, MediaPipe, OpenCV)
pip install -r requirements.txt

# Run real evaluation metrics on the labelled test frames (stores results in SQLite)
python -m backend.evaluation.evaluate_models
```

### 2. Frontend Setup (React + Vite + Tailwind + PWA)
```powershell
cd frontend
npm install
npm run build
cd ..
```

### 3. Run the Integrated Production Server
```powershell
.venv311\Scripts\python.exe -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```
- **Desktop & Mobile PWA App:** Open `http://localhost:8000`
- **Development Mode (Hot Reload):** Run backend on `:8000` and `npm --prefix frontend run dev` on `:5173`.
- **Note on Mobile Camera Access:** Browser `navigator.mediaDevices.getUserMedia` requires HTTPS (or `localhost`). On Android devices over LAN, serve over HTTPS/tunnel or use the built-in **Demo Video** option in Live Monitoring. AI inference requires an active FastAPI backend connection.

### 4. Automated Test Suites
```powershell
# FastAPI REST, WebSocket, blink vs prolonged closure, yawn, distraction & phone tests
.venv311\Scripts\pytest.exe tests/test_dms_platform.py -v

# Legacy multi-vehicle SafetyEngine integration tests
.venv311\Scripts\python.exe test_integration.py
```

---

## 🌟 Legacy Multi-Vehicle Safety Architecture (Preserved)

- **Single Safety Engine (`core/engine.py`):** Coordinates forward and cabin video streams, steps GPS telemetry, schedules inference across active AI models, and evaluates safety polygons and Time-To-Collision (TTC) thresholds.
- **Configurable Multi-Vehicle Profiles (`core/vehicle_manager.py`):** Tailored safety suites for **Bus**, **Car / Cab**, **Truck**, and **Two-Wheeler / Auto**.
- **Real-Time Visual Alerts & Voice Announcer (`alerts/`):** Offline Windows SAPI5 voice synthesizer with per-hazard cooldown gates preventing alert fatigue.
- **Local Incident Evidence Capture (`snapshots/`):** Automatically saves annotated high-resolution JPEG evidence frames with timestamped hazard markers upon danger triggers.
- **SQLite WAL Event Logging (`database/`):** High-concurrency Write-Ahead Logging schema recording all telemetry, hazard classifications, GPS coordinates, and snapshot file paths.
- **Master Streamlit Command Center (`app.py`):** A modern, dark-themed operations dashboard with dual-camera live stream viewing, interactive Folium route mapping, historical incident filtering, vehicle switcher, and hardware settings.

---

## 🛡️ Modular AI Detectors

```
                       ┌───────────────────────────────┐
                       │     DriveGuard SafetyEngine   │
                       └──────────────┬────────────────┘
                                      │
        ┌─────────────────────────────┴─────────────────────────────┐
        ▼                                                           ▼
┌───────────────────────────────┐                   ┌───────────────────────────────┐
│     Forward Road Pipeline     │                   │     Cabin Safety Pipeline     │
├───────────────────────────────┤                   ├───────────────────────────────┤
│ • YOLOv8n Road Objects        │                   │ • MediaPipe FaceLandmarker    │
│   (Vehicles, Pedestrians)     │                   │   (468-point Mesh, EAR / MAR) │
│ • Geometric Distance (d=W*f/w)│                   │ • MediaPipe PoseLandmarker    │
│ • Polygon Caution/Danger Zones│                   │   (33-point Body / Limb)      │
│ • YOLOv8s Road Distress       │                   │ • Ray-Casting Window Boundary │
│   (Potholes & Cracks)         │                   │   Intrusion Check (Head/Hand) │
│ • Speed-Aware TTC (TTC = d/v) │                   └───────────────────────────────┘
└───────────────────────────────┘
```

### 1. Surrounding Object Detection (`modules/object_detection/`)
- Powered by `models/yolov8n.pt` with COCO class filters (person, bicycle, car, motorcycle, bus, truck, traffic light, stop sign).
- Tracked frame-to-frame using **ByteTrack** (`lapx`).
- Computes approximate physical distance ($d = \frac{W_{\text{known}} \cdot f}{w_{\text{box}}}$) using vehicle physical dimensions.
- Classifies objects into `danger`, `caution`, or `safe` zones based on distance and trapezoidal perspective polygons.

### 2. Pothole & Road Distress Detection (`modules/pothole_detection/`)
- Powered by `models/pothole_yolov8s.pt` (fine-tuned RDD2022 dataset).
- Computes road patch distance and links directly with vehicle GPS speed to calculate dynamic **Time-To-Collision (TTC)**:
  $$\text{TTC} = \frac{d_{\text{pothole}}}{v_{\text{vehicle}}}$$
- Triggers `caution` when $\text{TTC} \le 3.0\,\text{s}$ and `danger` when $\text{TTC} \le 1.5\,\text{s}$.

### 3. Driver Drowsiness & Yawning Detection (`modules/drowsiness_detection/`)
- Powered by Google MediaPipe Tasks Vision (`models/face_landmarker.task`).
- Computes **Eye Aspect Ratio (EAR)** using 6 facial landmarks per eye. Triggers a high-priority fatigue alert if eyes remain closed for $\ge 1.5$ seconds.
- Computes **Mouth Aspect Ratio (MAR)** using 8 lip contour points. Triggers a yawning warning if the mouth opens widely for $\ge 1.0$ second.

### 4. Passenger Window Hazard Monitoring (`modules/window_monitoring/`)
- Powered by Google MediaPipe Tasks Vision (`models/pose_landmarker_lite.task`).
- Tracks head keypoints (0, 2, 5, 7, 8) and wrist/finger keypoints (15, 16, 17, 18, 19, 20).
- Applies ray-casting point-in-polygon tests against customizable window boundary zones to warn when passengers extend hands or heads outside the vehicle.

---

## 🚗 Vehicle Configuration Matrix

| Vehicle Profile | Forward Object Avoidance | Pothole & Road Distress | Driver Drowsiness | Cabin Window Monitoring |
|:---|:---:|:---:|:---:|:---:|
| **Bus** | ✅ Active | ✅ Active | ✅ Active | ✅ Active |
| **Car / Cab** | ✅ Active | ✅ Active | ✅ Active | ✅ Active |
| **Truck** | ✅ Active | ✅ Active | ✅ Active | ❌ Disabled |
| **Two-Wheeler / Auto** | ✅ Active | ✅ Active | ❌ Disabled | ❌ Disabled |

*Vehicle profiles can be switched dynamically with one click from the dashboard UI without restarting the application.*

---

## ⚡ Quickstart & Installation

### Prerequisites
- Windows 10/11 (or Linux/macOS)
- **Python 3.11** (Recommended for seamless MediaPipe Tasks and PyTorch CPU wheel compatibility)
- Intel Core i5 CPU or equivalent

### 1. Clone & Set Up Python 3.11 Virtual Environment
```powershell
# Navigate to the project root
cd C:\Users\abhin\Downloads\miniprjrct

# Create virtual environment with Python 3.11
py -3.11 -m venv .venv311

# Activate the environment
.venv311\Scripts\Activate.ps1
```

### 2. Install Dependencies
```powershell
# Install PyTorch CPU build
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu

# Install remaining dependencies
pip install -r requirements.txt
```

### 3. Verify System Health (Integration Test)
Run the diagnostic test suite to verify all AI models, database connections, and orchestration pipelines:
```powershell
python test_integration.py
```
*Expected output: `ALL 8 SYSTEM INTEGRATION TESTS PASSED PERFECTLY!`*

---

## 🚀 Launching the Dashboard

Launch the DriveGuard AI Master Command Center:
```powershell
streamlit run app.py
```
Open your browser to: **`http://localhost:8501`**

### Dashboard Pages
1. **Executive Overview:** Executive status cards, system health indicators, live module readiness, and real-time alert counters.
2. **Live Dual-Camera Monitor:** Side-by-side Forward Road and Cabin feeds with live bounding boxes, distance tags, EAR/MAR gauges, and quick demo mode toggles.
3. **Module Workbench & Deep-Dive Inspector:** Isolated diagnostic evaluation tool for testing individual models on custom images/webcams with real measured latency, confidence scores, and mathematical explanations.
4. **Interactive Route Map:** Dark-themed Folium map displaying vehicle GPS coordinates, live heading angle, GPS speed, and clickable past incident markers.
5. **Incident Evidence Gallery:** Filterable database of past hazards with severity tags, high-resolution JPEG evidence snapshots, and one-click CSV export.
6. **Vehicle Profile Switcher:** One-click vehicle selector (Bus, Car, Truck, Two-Wheeler) with granular module toggles.
7. **System Settings:** Calibration sliders for warning/critical distances, camera source selectors (Webcam index or Video file replay), and offline voice alert toggles with speaker test.

---

## 📷 Hardware & Camera Sources

DriveGuard AI supports both physical hardware devices and recorded test videos:

- **Forward Road Camera:**
  - Webcam: Select `webcam` in Settings and provide index (e.g., `0`).
  - Video Replay: Select `video` in Settings and specify path (e.g., `data/sample_road.mp4`). Video files loop automatically for continuous demonstration.
- **Cabin Interior Camera:**
  - Webcam: Select `webcam` with device index (e.g., `1`).
  - Set to `off` when operating on single-camera vehicles.
- **GPS Telemetry:**
  - `simulated`: Generates smooth real-time kinematics based on configured speed and heading.
  - `nmea`: Connect any standard USB NMEA GPS dongle via serial COM port (`utils/gps.py`).

---

## 💻 Intel Core i5 Performance Optimizations

1. **Quantized PyTorch CPU Inference:** Uses lightweight YOLOv8n (nano) and YOLOv8s models with batch size 1 and CPU threading optimizations.
2. **MediaPipe Tasks Lite (`.task`):** Employs Google XNNPACK CPU acceleration for sub-millisecond landmark inference.
3. **Frame-Skipping & Decoupled Inference:** Pothole detection runs every $N$-th frame (`process_every_n_frames: 4`) while tracking smooths predictions.
4. **Precompiled ByteTrack (`lapx`):** Native C++ Hungarian algorithm bindings avoid Python GIL bottlenecks.
5. **Non-blocking Speech:** Windows SAPI5 synthesizer operates in an isolated COM-initialized background thread, preventing UI frame stutter.

---

## 📁 Repository Directory Structure

```
miniprjrct/
├── alerts/                     # Voice synthesizer & notification dispatch
│   ├── alert_manager.py        # Priority arbiter & rate limiter
│   ├── notification_manager.py # On-screen notification HUD
│   └── voice_alert.py          # Non-blocking Windows SAPI5 / pyttsx3 speech
├── core/                       # Central orchestration & domain managers
│   ├── config_manager.py       # YAML hot-reloading & configuration loader
│   ├── engine.py               # Central SafetyEngine orchestrating road & cabin pipelines
│   ├── event_manager.py        # Central event bus dispatching to database & alerts
│   └── vehicle_manager.py      # Vehicle profiles (Hatchback, Sedan, SUV, Bus, Truck)
├── dashboard/                  # Streamlit desktop command center
│   ├── live_monitor.py         # Real-time dual camera HUD streaming
│   ├── overview.py             # Telemetry gauges & KPI summary
│   ├── workbench_view.py       # Frame-by-frame forensic incident analysis
│   ├── incidents_view.py       # Incident table with snapshot viewer
│   ├── map_view.py             # GPS incident mapping & road hazard heatmaps
│   ├── vehicle_view.py         # Dynamic vehicle calibration & profiles
│   ├── settings_view.py        # Camera inputs & threshold controls
│   ├── state.py                # Session state lifecycle manager
│   └── styles.py               # Glassmorphic dark UI styling
├── database/                   # SQLite WAL connection & event schema
│   ├── db.py                   # High-concurrency SQLite WAL engine
│   └── models.py               # Incident, telemetry, and system log schemas
├── mobile/                     # Mobile-first Progressive Web App (PWA)
│   ├── index.html              # Responsive cockpit HUD & touch controls
│   ├── app.js                  # WebSocket client, voice synth & offline fallback
│   ├── style.css               # Touch-friendly glassmorphism mobile styling
│   ├── manifest.json           # Web app manifest for iOS/Android home screen
│   ├── service-worker.js       # Offline asset caching & PWA service worker
│   ├── sample_cabin.mp4        # Verified cabin test video with hand/head intrusions
│   └── sample_road.mp4         # Sample road video with vehicles & pedestrians
├── models/                     # Neural weights & task bundles
│   ├── yolov8n.pt              # YOLOv8 Nano forward object detection model
│   ├── pothole_yolov8s.pt      # Fine-tuned road pothole detection model
│   ├── face_landmarker.task    # MediaPipe 478-point facial mesh bundle
│   └── pose_landmarker_lite.task # MediaPipe 33-point skeletal pose bundle
├── modules/                    # Pluggable computer vision subsystems
│   ├── drowsiness_detection/   # Driver Monitoring System (DMS)
│   │   ├── dms_analyzer.py     # Driver fatigue & distraction evaluator
│   │   ├── eye_analyzer.py     # EAR & PERCLOS calculator
│   │   ├── face_detector.py    # MediaPipe FaceLandmarker pipeline
│   │   ├── head_pose.py        # 3D Head orientation (Pitch, Yaw, Roll)
│   │   └── yawning_detector.py # Mouth Aspect Ratio (MAR) yawning tracker
│   ├── object_detection/       # Forward Collision Warning (FCW)
│   │   ├── detector.py         # YOLOv8 object detector
│   │   ├── distance_estimator.py # Pinhole camera distance & TTC calculator
│   │   └── tracker.py          # ByteTrack multi-object association
│   ├── pothole_detection/      # Road Hazard Warning (RHW)
│   │   ├── detector.py         # Road distress classifier
│   │   ├── pothole_logger.py   # Geospatial road hazard logger
│   │   └── speed_analyzer.py   # Vehicle speed & impact risk calculator
│   └── window_monitoring/      # Passenger Window Safety System
│       ├── boundary_analyzer.py# Ray-casting window polygon collision detector
│       └── pose_detector.py    # MediaPipe PoseLandmarker skeleton tracker
├── scripts/                    # Utilities & synthetic data generators
│   └── generate_cabin_demo.py  # Cabin intrusion & micro-sleep generator
├── snapshots/                  # Incident JPEG evidence captures
├── utils/                      # Hardware, math, and video utilities
│   ├── camera.py               # Robust OpenCV video stream capture
│   ├── gps.py                  # NMEA GPS serial reader & kinematic simulator
│   └── helpers.py              # Bounding box geometry & polygon math
├── app.py                      # Main Streamlit desktop application
├── server.py                   # Starlette / Uvicorn ASGI WebSocket & HTTP server
├── config.yaml                 # Master system configuration file
├── netlify.toml                # Netlify deployment configuration for mobile PWA
├── requirements.txt            # Python dependencies
├── run_driveguard.bat          # Desktop Streamlit one-click launcher
├── run_mobile.bat              # Mobile server one-click launcher
└── test_integration.py         # 8-point automated test suite
```

---

## 🔒 Safety & Privacy

- **100% Local & Offline:** All video streams, inference, database records, and voice announcements run entirely on the local device.
- **Zero Cloud Leakage:** No dependencies on Telegram, WhatsApp, email, or third-party cloud messaging APIs.
- **Data Integrity:** Camera captures are stored locally in `snapshots/` only upon verified critical safety events.

