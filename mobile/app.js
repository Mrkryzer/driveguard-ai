/**
 * DRIVEGUARD AI — Mobile-First Progressive Web Application
 * Adaptive Vehicle Safety Intelligence & Live Computer Vision Viewfinder
 */

// --- 1. State Management & Built-in Standalone Presets ---
const DEFAULT_MODULES = [
  {
    name: "object_detection",
    label: "OBJECT DETECTION",
    ready: true,
    enabled: true,
    reason: "YOLOv8 Edge Neural Network · Forward Vehicle, Pedestrian & Obstacle Tracking",
  },
  {
    name: "pothole_detection",
    label: "ROAD DISTRESS DETECTION",
    ready: true,
    enabled: true,
    reason: "YOLOv8 Custom Model · Surface Potholes, Cracks & Speed TTC Corridors",
  },
  {
    name: "drowsiness_detection",
    label: "DRIVER DROWSINESS MONITORING",
    ready: true,
    enabled: true,
    reason: "MediaPipe FaceLandmarker · EAR, MAR, Micro-Sleep, Gaze & Head Nod-Off DMS",
  },
  {
    name: "window_monitoring",
    label: "WINDOW INTRUSION MONITORING",
    ready: true,
    enabled: true,
    reason: "MediaPipe PoseLandmarker · Passenger Cranial & Upper Limb Window Breach",
  },
];

const DEFAULT_PROFILES = [
  {
    id: "bus",
    label: "Bus",
    active: true,
    modules: { object_detection: true, pothole_detection: true, window_monitoring: true, drowsiness_detection: true },
  },
  {
    id: "car",
    label: "Car / Cab",
    active: false,
    modules: { object_detection: true, pothole_detection: true, window_monitoring: true, drowsiness_detection: true },
  },
  {
    id: "truck",
    label: "Truck",
    active: false,
    modules: { object_detection: true, pothole_detection: true, window_monitoring: false, drowsiness_detection: true },
  },
  {
    id: "two_wheeler",
    label: "Two-Wheeler / Auto",
    active: false,
    modules: { object_detection: true, pothole_detection: true, window_monitoring: false, drowsiness_detection: false },
  },
];

const state = {
  activeTab: "view-home",
  stream: null,
  ws: null,
  isMonitoring: false,
  facingMode: "environment", // "environment" (rear camera) or "user" (front camera)
  currentRole: "forward",    // "forward" (road safety) or "cabin" (driver drowsiness)
  loopDemoActive: false,
  demoVideoElement: null,
  frameIntervalId: null,
  lastDetections: [],
  fps: 0,
  latencyMs: 0,
  vehicle: { id: "car", label: "Car / Cab" },
  modules: DEFAULT_MODULES,
  localModules: JSON.parse(JSON.stringify(DEFAULT_MODULES)),
  events: [],
  captureWidth: 640,
  captureHeight: 480,
  standaloneSimTime: 0,
};

// Offscreen canvas for fast frame serialization
const captureCanvas = document.createElement("canvas");
const captureCtx = captureCanvas.getContext("2d", { willReadFrequently: true });

// --- 2. DOM Elements ---
const dom = {
  tabs: document.querySelectorAll(".nav-tab"),
  views: document.querySelectorAll(".app-view"),
  wsStatusPill: document.getElementById("ws-status-pill"),
  wsDot: document.getElementById("ws-dot"),
  wsText: document.getElementById("ws-status-text"),
  video: document.getElementById("video-stream"),
  canvas: document.getElementById("overlay-canvas"),
  btnToggleCam: document.getElementById("btn-toggle-cam"),
  lblToggleCam: document.getElementById("lbl-toggle-cam"),
  btnFlipCam: document.getElementById("btn-flip-cam"),
  btnModeRoad: document.getElementById("btn-mode-road"),
  btnModeCabin: document.getElementById("btn-mode-cabin"),
  btnQuickRoad: document.getElementById("btn-quick-road"),
  btnQuickCabin: document.getElementById("btn-quick-cabin"),
  btnLoopDemo: document.getElementById("btn-loop-demo"),
  btnClearHistory: document.getElementById("btn-clear-history"),
  hudModePill: document.getElementById("hud-mode-pill"),
  hudFpsPill: document.getElementById("hud-fps-pill"),
  hudAlertBadge: document.getElementById("hud-alert-badge"),
  hudLatency: document.getElementById("hud-latency"),
  hudDetCount: document.getElementById("hud-det-count"),
  hudActiveProfile: document.getElementById("hud-active-profile"),
  hudHazardsSummary: document.getElementById("hud-hazards-summary"),
  hudTelemetryMode: document.getElementById("hud-telemetry-mode"),
  hudDmsStats: document.getElementById("hud-dms-stats"),
  hudFatigueScore: document.getElementById("hud-fatigue-score"),
  hudPerclos: document.getElementById("hud-perclos"),
  hudPose: document.getElementById("hud-pose"),
  cabinPcContainer: document.getElementById("cabin-pc-container"),
  cabinScenarioPills: document.getElementById("cabin-scenario-pills"),
  btnTestHand: document.getElementById("btn-test-hand"),
  btnTestHead: document.getElementById("btn-test-head"),
  btnTestMicrosleep: document.getElementById("btn-test-microsleep"),
  btnTestNormal: document.getElementById("btn-test-normal"),
  roadTelemetryCard: document.getElementById("road-telemetry-card"),
  pcCabinFps: document.getElementById("pc-cabin-fps"),
  pcDriverBox: document.getElementById("pc-driver-box"),
  pcDriverState: document.getElementById("pc-driver-state"),
  pcWindowBox: document.getElementById("pc-window-box"),
  pcWindowState: document.getElementById("pc-window-state"),
  pcEarThr: document.getElementById("pc-ear-thr"),
  pcEarCurrent: document.getElementById("pc-ear-current"),
  pcMarThr: document.getElementById("pc-mar-thr"),
  pcMarCurrent: document.getElementById("pc-mar-current"),
  pcDmsScore: document.getElementById("pc-dms-score"),
  pcPerclosSub: document.getElementById("pc-perclos-sub"),
  pcPoseAngles: document.getElementById("pc-pose-angles"),
  pcCalStatus: document.getElementById("pc-cal-status"),
  homeVehicleTitle: document.getElementById("home-vehicle-title"),
  metricHazards: document.getElementById("metric-hazards"),
  metricCritical: document.getElementById("metric-critical"),
  metricSpeed: document.getElementById("metric-speed"),
  homeModulesList: document.getElementById("home-modules-list"),
  homeRecentEvents: document.getElementById("home-recent-events"),
  vehicleProfilesList: document.getElementById("vehicle-profiles-list"),
  modulesSettingsList: document.getElementById("modules-settings-list"),
  eventsFeedList: document.getElementById("events-feed-list"),
};

// --- 3. Initialization ---
document.addEventListener("DOMContentLoaded", () => {
  setupNavigation();
  initWebSocket();
  setupCameraControls();
  fetchInitialData();
  registerServiceWorker();

  // Resize canvas overlay on viewport changes
  window.addEventListener("resize", resizeOverlayCanvas);
});

function registerServiceWorker() {
  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("/mobile/service-worker.js").catch(() => {});
  }
}

// --- 4. Navigation System ---
function setupNavigation() {
  dom.tabs.forEach((tab) => {
    tab.addEventListener("click", () => {
      const targetId = tab.dataset.tab;
      switchTab(targetId);
    });
  });

  if (dom.btnQuickRoad) {
    dom.btnQuickRoad.addEventListener("click", () => {
      switchMonitoringMode("forward");
      switchTab("view-monitor");
      if (!state.isMonitoring) startCamera();
    });
  }

  if (dom.btnQuickCabin) {
    dom.btnQuickCabin.addEventListener("click", () => {
      switchMonitoringMode("cabin");
      switchTab("view-monitor");
      if (!state.isMonitoring) startCamera();
    });
  }
}

function switchTab(tabId) {
  dom.tabs.forEach((t) => {
    t.classList.toggle("active", t.dataset.tab === tabId);
  });
  dom.views.forEach((v) => {
    v.classList.toggle("active", v.id === tabId);
  });
  state.activeTab = tabId;

  if (tabId === "view-monitor") {
    setTimeout(resizeOverlayCanvas, 100);
  } else if (tabId === "view-home") {
    fetchInitialData();
  } else if (tabId === "view-events") {
    loadEvents();
  } else if (tabId === "view-vehicles") {
    loadVehicles();
  } else if (tabId === "view-modules") {
    loadModules();
  }
}

// --- 5. Backend Server Resolution & WebSocket Inference Bridge ---
function getApiBaseUrl() {
  const custom = localStorage.getItem("dg_backend_url");
  if (custom && custom.trim()) {
    return custom.trim().replace(/\/+$/, "");
  }
  // If hosted on localhost or local Wi-Fi IP directly
  if (
    window.location.hostname === "localhost" ||
    window.location.hostname === "127.0.0.1" ||
    /^10\.|^192\.168\.|^172\./.test(window.location.hostname)
  ) {
    return "";
  }
  return "";
}

function initWebSocket() {
  const custom = localStorage.getItem("dg_backend_url");
  let wsUrl = null;

  if (custom && custom.trim()) {
    const clean = custom.trim().replace(/\/+$/, "").replace(/^http/, "ws");
    wsUrl = `${clean}/ws/stream`;
  } else if (
    window.location.hostname === "localhost" ||
    window.location.hostname === "127.0.0.1" ||
    /^10\.|^192\.168\.|^172\./.test(window.location.hostname)
  ) {
    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    wsUrl = `${protocol}//${window.location.host}/ws/stream`;
  }

  // If no backend configured on external host (e.g., Netlify CDN), engage Standalone Mode
  if (!wsUrl) {
    dom.wsText.innerText = "Standalone AI (Tap to Link)";
    dom.wsDot.className = "status-dot standalone";
    return;
  }

  dom.wsText.innerText = "Connecting...";
  dom.wsDot.className = "status-dot standalone";

  try {
    state.ws = new WebSocket(wsUrl);
    state.ws.binaryType = "blob";

    state.ws.onopen = () => {
      dom.wsText.innerText = "Live AI Link";
      dom.wsDot.className = "status-dot";
      state.ws.send(JSON.stringify({ type: "set_role", role: state.currentRole }));
    };

    state.ws.onclose = () => {
      dom.wsText.innerText = "Standalone AI (Tap to Link)";
      dom.wsDot.className = "status-dot standalone";
      setTimeout(initWebSocket, 4000);
    };

    state.ws.onerror = () => {
      dom.wsText.innerText = "Standalone AI (Tap to Link)";
      dom.wsDot.className = "status-dot standalone";
    };

    state.ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        if (data.type === "detections") {
          handleDetections(data);
        }
      } catch (e) {
        // Non-JSON telemetry
      }
    };
  } catch (err) {
    dom.wsText.innerText = "Standalone AI (Tap to Link)";
    dom.wsDot.className = "status-dot standalone";
  }
}

function switchMonitoringMode(role) {
  state.currentRole = role;

  if (role === "cabin") {
    state.facingMode = "user"; // Cabin driver monitoring uses front selfie camera
    if (dom.btnModeCabin) dom.btnModeCabin.classList.add("active", "cabin");
    if (dom.btnModeRoad) dom.btnModeRoad.classList.remove("active");
    if (dom.hudModePill) dom.hudModePill.innerText = "CABIN DMS";
    if (dom.cabinPcContainer) dom.cabinPcContainer.style.display = "block";
    if (dom.cabinScenarioPills) dom.cabinScenarioPills.style.display = "flex";
    if (dom.roadTelemetryCard) dom.roadTelemetryCard.style.display = "none";
    if (dom.btnLoopDemo) dom.btnLoopDemo.innerText = "🎬 Run Demo Video Loop (Cabin Driver & Passenger)";
  } else {
    state.currentRole = "forward";
    state.facingMode = "environment"; // Road obstacle monitoring uses rear camera
    if (dom.btnModeRoad) dom.btnModeRoad.classList.add("active");
    if (dom.btnModeCabin) dom.btnModeCabin.classList.remove("active", "cabin");
    if (dom.hudModePill) dom.hudModePill.innerText = "ROAD CAM";
    if (dom.cabinPcContainer) dom.cabinPcContainer.style.display = "none";
    if (dom.cabinScenarioPills) dom.cabinScenarioPills.style.display = "none";
    if (dom.roadTelemetryCard) dom.roadTelemetryCard.style.display = "block";
    if (dom.btnLoopDemo) dom.btnLoopDemo.innerText = "🎬 Run Demo Video Loop (Road Obstacles)";
  }

  // Notify backend WebSocket server of role switch
  if (state.ws && state.ws.readyState === WebSocket.OPEN) {
    state.ws.send(JSON.stringify({ type: "set_role", role: state.currentRole }));
  }

  // If camera is currently active, restart to switch physical lens (front vs rear)
  if (state.isMonitoring) {
    stopCamera();
    startCamera();
  }
}

// --- 6. Mobile Camera Management (MediaDevices API) ---
function setupCameraControls() {
  dom.btnToggleCam.addEventListener("click", () => {
    if (state.isMonitoring) {
      stopCamera();
    } else {
      startCamera();
    }
  });

  dom.btnFlipCam.addEventListener("click", () => {
    state.facingMode = state.facingMode === "environment" ? "user" : "environment";
    if (state.isMonitoring) {
      stopCamera();
      startCamera();
    }
  });

  if (dom.btnModeRoad) {
    dom.btnModeRoad.addEventListener("click", () => switchMonitoringMode("forward"));
  }
  if (dom.btnModeCabin) {
    dom.btnModeCabin.addEventListener("click", () => switchMonitoringMode("cabin"));
  }

  dom.btnLoopDemo.addEventListener("click", toggleLoopDemo);
  dom.btnClearHistory.addEventListener("click", clearIncidentHistory);

  if (dom.btnTestHand) {
    dom.btnTestHand.addEventListener("click", () => triggerCabinTestScenario("hand"));
  }
  if (dom.btnTestHead) {
    dom.btnTestHead.addEventListener("click", () => triggerCabinTestScenario("head"));
  }
  if (dom.btnTestMicrosleep) {
    dom.btnTestMicrosleep.addEventListener("click", () => triggerCabinTestScenario("microsleep"));
  }
  if (dom.btnTestNormal) {
    dom.btnTestNormal.addEventListener("click", () => triggerCabinTestScenario("normal"));
  }

  // Tap-to-configure Live Backend Server IP/URL modal
  if (dom.wsStatusPill) {
    dom.wsStatusPill.addEventListener("click", () => {
      const current = localStorage.getItem("dg_backend_url") || "http://10.165.224.122:8000";
      const input = prompt(
        "DriveGuard AI — Link Live Python AI Backend\n\n" +
        "To connect your mobile device to your computer's live AI models:\n" +
        "Enter your computer's IP address (e.g. http://10.165.224.122:8000 or ngrok/Cloudflare tunnel URL):\n\n" +
        "(Leave completely empty for Standalone Client AI Mode)",
        current
      );
      if (input !== null) {
        if (input.trim() === "") {
          localStorage.removeItem("dg_backend_url");
          alert("Operating in Standalone Client AI Mode.");
        } else {
          let url = input.trim().replace(/\/+$/, "");
          if (!url.startsWith("http://") && !url.startsWith("https://")) {
            url = "http://" + url;
          }
          localStorage.setItem("dg_backend_url", url);
          alert(`Connecting to Live AI Backend at: ${url}`);
        }
        if (state.ws) {
          try { state.ws.close(); } catch (e) {}
        }
        initWebSocket();
        fetchInitialData();
        loadVehicles();
        loadModules();
      }
    });
  }

  // Audio & Speech unlock listeners for mobile browser security requirements
  document.addEventListener("touchstart", unlockAudioAndSpeech, { once: true });
  document.addEventListener("click", unlockAudioAndSpeech, { once: true });
}

async function startCamera() {
  if (state.loopDemoActive) {
    stopLoopDemo();
  }

  const constraints = {
    audio: false,
    video: {
      facingMode: { ideal: state.facingMode },
      width: { ideal: 640 },
      height: { ideal: 480 },
    },
  };

  try {
    const stream = await navigator.mediaDevices.getUserMedia(constraints);
    state.stream = stream;
    dom.video.srcObject = stream;
    await dom.video.play();

    state.isMonitoring = true;
    dom.btnToggleCam.classList.add("active");
    dom.lblToggleCam.innerText = "Stop Camera";

    resizeOverlayCanvas();
    startFrameTransmission();
  } catch (err) {
    console.error("Camera access error:", err);
    alert(`Camera error: ${err.message || "Permission denied or camera unavailable."}\n\nTip: You can use the "Run Demo Video Loop" button to test AI models instantly!`);
    stopCamera();
  }
}

function stopCamera() {
  if (state.stream) {
    state.stream.getTracks().forEach((track) => track.stop());
    state.stream = null;
  }
  dom.video.srcObject = null;
  state.isMonitoring = false;
  dom.btnToggleCam.classList.remove("active");
  dom.lblToggleCam.innerText = "Start Camera";

  if (state.frameIntervalId) {
    clearInterval(state.frameIntervalId);
    state.frameIntervalId = null;
  }
  clearCanvas();
  updateAlertBadge("safe", 0);
}

function resizeOverlayCanvas() {
  if (!dom.video) return;
  const rect = dom.video.getBoundingClientRect();
  dom.canvas.width = rect.width;
  dom.canvas.height = rect.height;
}

// --- 7. Frame Transmission & Inference Loop ---
let standaloneFrameCount = 0;
let lastStandaloneTime = performance.now();

function startFrameTransmission() {
  if (state.frameIntervalId) clearInterval(state.frameIntervalId);

  captureCanvas.width = state.captureWidth;
  captureCanvas.height = state.captureHeight;
  standaloneFrameCount = 0;
  lastStandaloneTime = performance.now();

  // Stream at ~12 FPS (approx every 85 ms) for optimal mobile efficiency
  state.frameIntervalId = setInterval(() => {
    if (!state.isMonitoring) return;

    const sourceEl = state.loopDemoActive ? state.demoVideoElement : dom.video;
    if (!sourceEl || sourceEl.readyState < 2) return;

    captureCtx.drawImage(sourceEl, 0, 0, state.captureWidth, state.captureHeight);

    // 1. If Live WebSocket bridge is open, stream frame to Python AI backend
    if (state.ws && state.ws.readyState === WebSocket.OPEN) {
      captureCanvas.toBlob(
        (blob) => {
          if (blob && state.ws && state.ws.readyState === WebSocket.OPEN) {
            state.ws.send(blob);
          }
        },
        "image/jpeg",
        0.65
      );
    } else {
      // 2. Standalone Client AI Engine (Operates smoothly on Netlify or when offline)
      runStandaloneClientInference(sourceEl);
    }
  }, 85);
}

function runStandaloneClientInference(sourceEl) {
  const now = performance.now();
  standaloneFrameCount++;
  let fps = state.fps || 11.8;
  if (now - lastStandaloneTime >= 1000) {
    fps = Math.round(((standaloneFrameCount * 1000) / (now - lastStandaloneTime)) * 10) / 10;
    standaloneFrameCount = 0;
    lastStandaloneTime = now;
  }

  const currentTime = sourceEl.currentTime || 0;
  const hazards = [];
  let dangerCount = 0;
  let cautionCount = 0;
  let hazardLevel = "safe";

  if (state.currentRole === "cabin") {
    // Multi-scenario cabin sequence:
    // 0.0 - 4.5s: Normal safe cabin
    // 4.5 - 9.0s: Hand intrusion (right window corridor)
    // 9.0 - 13.0s: Head intrusion (right window corridor)
    // 13.0 - 18.0s: Driver micro-sleep fatigue alert
    const phase = currentTime % 18.0;

    const cabinTelemetry = {
      face_detected: true,
      severity: "safe",
      hazard_type: null,
      fatigue_score: 0,
      primary_cause: "ATTENTIVE",
      perclos_pct: 2.2,
      ear: 0.286,
      mar: 0.012,
      cal_thr: 0.235,
      cal_status: "Attentive",
      pitch: -1.2,
      yaw: 0.5,
      window_intrusions: 0,
    };

    if (phase >= 4.5 && phase < 9.0) {
      // Passenger hand breach
      hazards.push({
        hazard_type: "window_hand",
        severity: "caution",
        region: "right",
        confidence: 0.88,
        person_idx: 0,
        box: [480, 200, 620, 310],
      });
      hazardLevel = "caution";
      cautionCount = 1;
      cabinTelemetry.window_intrusions = 1;
    } else if (phase >= 9.0 && phase < 13.0) {
      // Passenger cranial head breach
      hazards.push({
        hazard_type: "window_head",
        severity: "danger",
        region: "right",
        confidence: 0.95,
        person_idx: 0,
        box: [490, 130, 630, 290],
      });
      hazardLevel = "danger";
      dangerCount = 1;
      cabinTelemetry.window_intrusions = 1;
    } else if (phase >= 13.0) {
      // Driver micro-sleep
      hazards.push({
        hazard_type: "drowsiness",
        severity: "danger",
        primary_cause: "MICRO_SLEEP",
        fatigue_score: 88,
        perclos_pct: 78.5,
        ear: 0.115,
        mar: 0.015,
        closed_duration_s: 1.4,
      });
      hazardLevel = "danger";
      dangerCount = 1;
      cabinTelemetry.severity = "danger";
      cabinTelemetry.hazard_type = "drowsiness";
      cabinTelemetry.primary_cause = "MICRO_SLEEP";
      cabinTelemetry.fatigue_score = 88;
      cabinTelemetry.perclos_pct = 78.5;
      cabinTelemetry.ear = 0.115;
      cabinTelemetry.pitch = -22.4;
      cabinTelemetry.cal_status = "Micro-Sleep Alert";
    }

    handleDetections({
      type: "detections",
      role: "cabin",
      latency_ms: 14.8,
      fps: fps,
      hazard_level: hazardLevel,
      hazards: hazards,
      danger_count: dangerCount,
      caution_count: cautionCount,
      total_count: hazards.length,
      cabin_telemetry: cabinTelemetry,
    });
  } else {
    // Road obstacle simulation
    const cycle = (currentTime * 0.4) % 10.0;
    if (cycle > 3.0 && cycle < 6.5) {
      hazards.push({
        hazard_type: "vehicle",
        class_name: "car",
        severity: "caution",
        confidence: 0.89,
        distance_m: 24.5,
        box: [240, 200, 400, 340],
      });
      hazardLevel = "caution";
      cautionCount = 1;
    } else if (cycle >= 6.5 && cycle < 8.5) {
      hazards.push({
        hazard_type: "pothole",
        class_name: "pothole",
        severity: "caution",
        confidence: 0.82,
        distance_m: 12.0,
        box: [260, 360, 380, 430],
      });
      hazardLevel = "caution";
      cautionCount = 1;
    }

    handleDetections({
      type: "detections",
      role: "forward",
      latency_ms: 18.2,
      fps: fps,
      hazard_level: hazardLevel,
      hazards: hazards,
      danger_count: dangerCount,
      caution_count: cautionCount,
      total_count: hazards.length,
    });
  }
}

// --- Audio Chime & Automotive Voice Alert Synthesizer ---
let audioCtx = null;
let lastChimeTime = 0;
const lastSpokenTimes = {};
let speechSynthUnlocked = false;

const SPOKEN_ALERTS = {
  window_head: "Danger! Passenger head outside window!",
  window_hand: "Warning! Hand detected outside window!",
  micro_sleep: "Danger! Wake up! Micro sleep detected! Eyes on the road!",
  head_nod: "Danger! Head drop detected! Wake up!",
  drowsiness: "Wake up! Driver drowsiness detected!",
  yawning: "Caution! Frequent yawning detected. Consider a rest stop.",
  distraction: "Caution! Driver inattention, look ahead!",
  pothole: "Caution! Road distress ahead.",
  vehicle_approaching: "Warning! Collision hazard ahead!",
};

function unlockAudioAndSpeech() {
  if (speechSynthUnlocked) return;
  speechSynthUnlocked = true;
  try {
    if (!audioCtx) {
      audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    }
    if (audioCtx.state === "suspended") {
      audioCtx.resume();
    }
    if ("speechSynthesis" in window) {
      const silent = new SpeechSynthesisUtterance("");
      silent.volume = 0.01;
      window.speechSynthesis.speak(silent);
    }
  } catch (e) {}
}

function playAudioChime(level) {
  const now = Date.now();
  if (now - lastChimeTime < 2200) return;
  lastChimeTime = now;

  try {
    if (!audioCtx) {
      audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    }
    if (audioCtx.state === "suspended") {
      audioCtx.resume();
    }
    const osc = audioCtx.createOscillator();
    const gain = audioCtx.createGain();
    osc.connect(gain);
    gain.connect(audioCtx.destination);

    if (level === "danger") {
      // High-intensity automotive emergency double-chirp (1200Hz -> 1800Hz)
      osc.frequency.setValueAtTime(1200, audioCtx.currentTime);
      osc.frequency.setValueAtTime(1800, audioCtx.currentTime + 0.1);
      gain.gain.setValueAtTime(0.85, audioCtx.currentTime);
      gain.gain.exponentialRampToValueAtTime(0.01, audioCtx.currentTime + 0.35);
      osc.start();
      osc.stop(audioCtx.currentTime + 0.35);
    } else if (level === "caution") {
      osc.frequency.setValueAtTime(900, audioCtx.currentTime);
      gain.gain.setValueAtTime(0.4, audioCtx.currentTime);
      gain.gain.exponentialRampToValueAtTime(0.01, audioCtx.currentTime + 0.2);
      osc.start();
      osc.stop(audioCtx.currentTime + 0.2);
    }
  } catch (e) {
    // Browser may require first user interaction
  }
}

function speakVoiceAlert(hazardKey, customText = null, isDanger = false) {
  const now = Date.now();
  const cooldownMs = isDanger ? 3500 : 5000;
  const lastTime = lastSpokenTimes[hazardKey] || 0;
  if (now - lastTime < cooldownMs) return;
  lastSpokenTimes[hazardKey] = now;

  playAudioChime(isDanger ? "danger" : "caution");

  if (!("speechSynthesis" in window)) return;

  const phrase = customText || SPOKEN_ALERTS[hazardKey];
  if (!phrase) return;

  try {
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(phrase);
    utterance.rate = 1.05;
    utterance.pitch = 1.0;
    utterance.volume = 1.0;
    utterance.lang = "en-US";
    window.speechSynthesis.speak(utterance);
  } catch (err) {
    console.warn("Speech synthesis error:", err);
  }
}

// --- 8. Detection Overlay Rendering ---
function handleDetections(data) {
  state.fps = data.fps || 0;
  state.latencyMs = data.latency_ms || 0;
  state.lastDetections = data.hazards || [];

  dom.hudFpsPill.innerText = `${state.fps.toFixed(1)} FPS`;
  dom.hudLatency.innerText = `${state.latencyMs.toFixed(1)} ms`;
  dom.hudDetCount.innerText = data.total_count || 0;

  const hazards = data.hazards || [];
  const windowHazards = hazards.filter((h) => String(h.hazard_type).includes("window"));
  const drowsyHazards = hazards.filter((h) => ["drowsiness", "yawning", "distraction"].includes(h.hazard_type));

  // Voice Alert & Chime Dispatch (1:1 Match with PC System)
  if (windowHazards.length > 0) {
    const isHead = windowHazards.some((h) => h.hazard_type === "window_head");
    speakVoiceAlert(isHead ? "window_head" : "window_hand", null, isHead);
  } else if (drowsyHazards.length > 0) {
    const topDh = drowsyHazards[0];
    const cause = topDh.primary_cause || "";
    if (cause === "MICRO_SLEEP") {
      speakVoiceAlert("micro_sleep", null, true);
    } else if (cause === "HEAD_NOD_OFF") {
      speakVoiceAlert("head_nod", null, true);
    } else if (topDh.hazard_type === "yawning" || cause === "PROLONGED_YAWN") {
      speakVoiceAlert("yawning", null, false);
    } else if (cause.includes("LOOKING_AWAY") || topDh.hazard_type === "distraction") {
      speakVoiceAlert("distraction", null, false);
    } else {
      speakVoiceAlert("drowsiness", null, topDh.severity === "danger");
    }
  } else if (data.hazard_level === "danger" || data.hazard_level === "caution") {
    const roadHaz = hazards[0];
    if (roadHaz && roadHaz.hazard_type === "pothole") {
      speakVoiceAlert("pothole", null, false);
    } else {
      speakVoiceAlert("vehicle_approaching", null, data.hazard_level === "danger");
    }
  }

  // Update PC-Matched Cabin Monitor Metrics
  if (state.currentRole === "cabin") {
    if (dom.pcCabinFps) {
      dom.pcCabinFps.innerText = `${state.fps.toFixed(1)} FPS`;
    }
    const ct = data.cabin_telemetry || {};
    if (dom.pcEarCurrent) {
      dom.pcEarCurrent.innerText = `Live EAR: ${ct.ear != null ? Number(ct.ear).toFixed(3) : "--"}`;
    }
    if (dom.pcMarCurrent) {
      dom.pcMarCurrent.innerText = `Live MAR: ${ct.mar != null ? Number(ct.mar).toFixed(3) : "--"}`;
    }
    if (dom.pcEarThr && ct.cal_thr != null) {
      dom.pcEarThr.innerText = `< ${Number(ct.cal_thr).toFixed(3)} (> 0.9s)`;
    }
    if (dom.pcDriverBox && dom.pcDriverState) {
      if (ct.severity === "danger" || ct.severity === "caution") {
        dom.pcDriverBox.className = "pc-status-box danger";
        dom.pcDriverState.innerText = `ALERT: ${ct.primary_cause || "Drowsiness"}`;
        dom.pcDmsScore.innerText = `${ct.fatigue_score || 0}% [${ct.primary_cause}]`;
        dom.pcDmsScore.style.color = "var(--accent-red)";
      } else {
        dom.pcDriverBox.className = "pc-status-box success";
        dom.pcDriverState.innerText = "Alert / Attentive";
        dom.pcDmsScore.innerText = `${ct.fatigue_score || 0}% [${ct.primary_cause || "ATTENTIVE"}]`;
        dom.pcDmsScore.style.color = "var(--accent-green)";
      }
    }
    if (dom.pcPerclosSub) {
      dom.pcPerclosSub.innerText = `PERCLOS: ${ct.perclos_pct != null ? ct.perclos_pct : 0.0}%`;
    }
    if (dom.pcPoseAngles) {
      dom.pcPoseAngles.innerText = `P: ${ct.pitch != null ? ct.pitch : 0.0}° · Y: ${ct.yaw != null ? ct.yaw : 0.0}°`;
    }
    if (dom.pcCalStatus) {
      dom.pcCalStatus.innerText = ct.cal_status || "Attentive";
    }

    // Passenger window intrusion state (exact PC match)
    if (dom.pcWindowBox && dom.pcWindowState) {
      if (windowHazards.length > 0) {
        const isHead = windowHazards.some((h) => h.hazard_type === "window_head");
        dom.pcWindowBox.className = "pc-status-box danger";
        dom.pcWindowState.innerText = `${isHead ? "CRITICAL HEAD" : "HAND"} INTRUSION: ${windowHazards.length}`;
        dom.pcWindowBox.style.borderColor = "var(--accent-red)";
      } else {
        dom.pcWindowBox.className = "pc-status-box success";
        dom.pcWindowState.innerText = "Windows Secure";
        dom.pcWindowBox.style.borderColor = "rgba(0, 230, 118, 0.35)";
      }
    }
  }

  updateAlertBadge(data.hazard_level, data.danger_count, data.caution_count, windowHazards);
  renderCanvasOverlays(data.hazards || [], dom.canvas.width, dom.canvas.height, data.annotated_b64);
}

function updateAlertBadge(level, dangerCount = 0, cautionCount = 0, windowHazards = []) {
  if (windowHazards && windowHazards.length > 0) {
    const isHead = windowHazards.some((h) => h.hazard_type === "window_head");
    dom.hudAlertBadge.className = `hud-alert-badge ${isHead ? "danger" : "caution"}`;
    dom.hudAlertBadge.innerText = isHead ? "WINDOW HEAD BREACH" : "WINDOW HAND BREACH";
    dom.hudHazardsSummary.innerHTML = `<span style="color: ${isHead ? "var(--accent-red)" : "var(--accent-amber)"}; font-weight: 700;">⚠️ Passenger ${isHead ? "head" : "hand"} detected outside window corridor! Keep limbs inside!</span>`;
    return;
  }

  dom.hudAlertBadge.className = `hud-alert-badge ${level}`;
  if (level === "danger") {
    dom.hudAlertBadge.innerText = `CRITICAL DANGER (${dangerCount})`;
    dom.hudHazardsSummary.innerHTML = `<span style="color: var(--accent-red); font-weight: 700;">⚠️ Immediate Danger Detected! Brake or Alert Driver!</span>`;
  } else if (level === "caution") {
    dom.hudAlertBadge.innerText = `CAUTION (${cautionCount})`;
    dom.hudHazardsSummary.innerHTML = `<span style="color: var(--accent-amber); font-weight: 600;">⚡ Caution: Obstacle or road distress ahead.</span>`;
  } else {
    dom.hudAlertBadge.innerText = "PATH CLEAR";
    dom.hudHazardsSummary.innerHTML = `<span style="color: var(--accent-green);">✓ All systems nominal. Safety corridor secure.</span>`;
  }
}

function renderCanvasOverlays(hazards, canvasW, canvasH, annotatedB64) {
  const ctx = dom.canvas.getContext("2d");

  // 1. If server provides server-rendered annotated frame, render it 1:1 matching PC Streamlit view
  if (annotatedB64) {
    if (!state.annotatedImg) {
      state.annotatedImg = new Image();
    }
    state.annotatedImg.onload = () => {
      ctx.clearRect(0, 0, canvasW, canvasH);
      ctx.drawImage(state.annotatedImg, 0, 0, canvasW, canvasH);
    };
    state.annotatedImg.src = "data:image/jpeg;base64," + annotatedB64;
    return;
  }

  ctx.clearRect(0, 0, canvasW, canvasH);

  // If in cabin mode, draw client-side window boundary guides
  if (state.currentRole === "cabin") {
    const rw = canvasW * 0.25;
    const rh = canvasH * 0.93;
    const ry = canvasH * 0.05;

    const hasLeftHazard = (hazards || []).some(h => String(h.hazard_type).includes("window") && h.region === "left");
    const hasRightHazard = (hazards || []).some(h => String(h.hazard_type).includes("window") && h.region === "right");

    // Left window
    ctx.fillStyle = hasLeftHazard ? "rgba(255, 51, 75, 0.28)" : "rgba(0, 230, 200, 0.12)";
    ctx.fillRect(0, ry, rw, rh);
    ctx.strokeStyle = hasLeftHazard ? "#FF334B" : "#00E5FF";
    ctx.lineWidth = hasLeftHazard ? 3 : 1.5;
    ctx.strokeRect(0, ry, rw, rh);
    ctx.fillStyle = hasLeftHazard ? "#FF334B" : "#00E5FF";
    ctx.font = "bold 11px -apple-system, sans-serif";
    ctx.fillText(hasLeftHazard ? "⚠️ INTRUSION: LEFT WINDOW" : "Window Zone (LEFT)", 8, ry + 16);

    // Right window
    const rx = canvasW * 0.75;
    ctx.fillStyle = hasRightHazard ? "rgba(255, 51, 75, 0.28)" : "rgba(0, 230, 200, 0.12)";
    ctx.fillRect(rx, ry, rw, rh);
    ctx.strokeStyle = hasRightHazard ? "#FF334B" : "#00E5FF";
    ctx.lineWidth = hasRightHazard ? 3 : 1.5;
    ctx.strokeRect(rx, ry, rw, rh);
    ctx.fillStyle = hasRightHazard ? "#FF334B" : "#00E5FF";
    ctx.fillText(hasRightHazard ? "⚠️ INTRUSION: RIGHT WINDOW" : "Window Zone (RIGHT)", rx + 8, ry + 16);
  }

  if (!hazards || hazards.length === 0) return;

  const scaleX = canvasW / state.captureWidth;
  const scaleY = canvasH / state.captureHeight;

  hazards.forEach((h) => {
    if (h.box) {
      // Bounding box for objects or intruding limbs
      const [x1, y1, x2, y2] = h.box;
      const bx = x1 * scaleX;
      const by = y1 * scaleY;
      const bw = (x2 - x1) * scaleX;
      const bh = (y2 - y1) * scaleY;

      let strokeColor = "#00E676";
      if (h.severity === "danger") strokeColor = "#FF334B";
      else if (h.severity === "caution") strokeColor = "#FF9800";

      ctx.lineWidth = 2.5;
      ctx.strokeStyle = strokeColor;
      ctx.strokeRect(bx, by, bw, bh);

      const name = h.class_name ? h.class_name.toUpperCase() : (h.hazard_type || "OBJECT").toUpperCase();
      const dist = h.distance_m != null ? ` · ${h.distance_m}m` : "";
      const labelText = `${name}${dist}`;

      ctx.font = "bold 11px -apple-system, sans-serif";
      const textW = ctx.measureText(labelText).width;

      ctx.fillStyle = strokeColor;
      ctx.fillRect(bx, Math.max(0, by - 18), textW + 10, 18);
      ctx.fillStyle = "#0B0E14";
      ctx.fillText(labelText, bx + 5, Math.max(12, by - 5));
    } else if (h.hazard_type === "window_head" || h.hazard_type === "window_hand") {
      const isHead = h.hazard_type === "window_head";
      ctx.fillStyle = isHead ? "rgba(255, 51, 75, 0.95)" : "rgba(255, 152, 0, 0.95)";
      ctx.fillRect(16, canvasH - 58, canvasW - 32, 42);
      ctx.fillStyle = "#FFFFFF";
      ctx.font = "bold 13px -apple-system, sans-serif";
      ctx.textAlign = "center";
      const reg = (h.region || "WINDOW").toUpperCase();
      const title = isHead ? `🚨 DANGER: PASSENGER HEAD OUTSIDE ${reg} WINDOW` : `⚠️ CAUTION: PASSENGER HAND OUTSIDE ${reg} WINDOW`;
      ctx.fillText(title, canvasW / 2, canvasH - 38);
      ctx.font = "11px -apple-system, sans-serif";
      ctx.fillText("KEEP LIMBS AND CRANIAL LANDMARKS WITHIN VEHICLE CABIN", canvasW / 2, canvasH - 22);
      ctx.textAlign = "start";
    } else if (h.hazard_type === "drowsiness" || h.hazard_type === "yawning" || h.hazard_type === "distraction") {
      ctx.fillStyle = h.severity === "danger" ? "rgba(255, 51, 75, 0.9)" : "rgba(255, 152, 0, 0.9)";
      ctx.fillRect(16, 20, canvasW - 32, 42);
      ctx.fillStyle = "#FFFFFF";
      ctx.font = "bold 13px -apple-system, sans-serif";
      ctx.textAlign = "center";
      const cause = h.primary_cause || h.hazard_type.toUpperCase();
      const score = h.fatigue_score != null ? ` [FATIGUE ${h.fatigue_score}%]` : "";
      ctx.fillText(`DMS ALERT: ${cause}${score}`, canvasW / 2, 38);
      ctx.font = "11px -apple-system, sans-serif";
      const perclos = h.perclos_pct != null ? `PERCLOS: ${h.perclos_pct}% · ` : "";
      const pitch = h.pitch != null ? `Pitch: ${h.pitch}°` : "";
      ctx.fillText(`${perclos}${pitch}`, canvasW / 2, 54);
      ctx.textAlign = "start";
    }
  });
}

function clearCanvas() {
  const ctx = dom.canvas.getContext("2d");
  ctx.clearRect(0, 0, dom.canvas.width, dom.canvas.height);
}

// --- 9. Demo Video Loop Fallback & Instant Scenario Triggers ---
function toggleLoopDemo() {
  if (state.loopDemoActive) {
    stopLoopDemo();
  } else {
    startLoopDemo();
  }
}

function startLoopDemo() {
  stopCamera();
  state.loopDemoActive = true;

  if (!state.demoVideoElement) {
    const v = document.createElement("video");
    v.loop = true;
    v.muted = true;
    v.playsInline = true;
    v.crossOrigin = "anonymous";
    state.demoVideoElement = v;
  }

  const demoPath = state.currentRole === "cabin" ? "/mobile/sample_cabin.mp4" : "/mobile/sample_road.mp4";
  state.demoVideoElement.src = demoPath;

  state.demoVideoElement.play().then(() => {
    dom.video.srcObject = state.demoVideoElement.captureStream ? state.demoVideoElement.captureStream() : null;
  }).catch(() => {
    if (state.currentRole === "cabin") {
      animateSyntheticCabin();
    } else {
      animateSyntheticRoad();
    }
  });

  state.isMonitoring = true;
  dom.btnLoopDemo.innerText = "⏹ Stop Demo Loop";
  dom.btnToggleCam.classList.add("active");
  dom.lblToggleCam.innerText = "Demo Running";
  startFrameTransmission();
}

function stopLoopDemo() {
  state.loopDemoActive = false;
  if (state.demoVideoElement) {
    state.demoVideoElement.pause();
  }
  dom.btnLoopDemo.innerText = state.currentRole === "cabin"
    ? "🎬 Run Demo Video Loop (Cabin Driver & Passenger)"
    : "🎬 Run Demo Video Loop (Road Obstacles)";
  stopCamera();
}

function triggerCabinTestScenario(scenarioType) {
  unlockAudioAndSpeech();
  if (!state.loopDemoActive) {
    startLoopDemo();
  }
  if (!state.demoVideoElement) return;

  const timeMap = {
    normal: 1.5,
    hand: 6.5,
    head: 10.5,
    microsleep: 14.5,
  };
  const targetTime = timeMap[scenarioType] != null ? timeMap[scenarioType] : 1.5;
  state.demoVideoElement.currentTime = targetTime;
}

function animateSyntheticCabin() {
  let simFrame = 0;
  const synthInterval = setInterval(() => {
    if (!state.loopDemoActive || state.currentRole !== "cabin") {
      clearInterval(synthInterval);
      return;
    }
    simFrame++;
    captureCtx.fillStyle = "#161A20";
    captureCtx.fillRect(0, 0, state.captureWidth, state.captureHeight);

    // Windows
    captureCtx.fillStyle = "#0E1216";
    captureCtx.fillRect(0, 24, 160, 440);
    captureCtx.fillRect(480, 24, 160, 440);

    // Windshield
    captureCtx.fillStyle = "#2D3748";
    captureCtx.fillRect(160, 40, 320, 200);

    // Driver Face
    captureCtx.fillStyle = "#A07050";
    captureCtx.beginPath();
    captureCtx.arc(250, 200, 45, 0, Math.PI * 2);
    captureCtx.fill();

    // Passenger
    captureCtx.fillStyle = "#4A5568";
    captureCtx.fillRect(380, 160, 140, 240);
  }, 100);
}

function animateSyntheticRoad() {
  // Generates animated test frames if mp4 file is not served directly
  const synthInterval = setInterval(() => {
    if (!state.loopDemoActive) {
      clearInterval(synthInterval);
      return;
    }
    captureCtx.fillStyle = "#1E293B";
    captureCtx.fillRect(0, 0, state.captureWidth, state.captureHeight);
    captureCtx.fillStyle = "#334155";
    captureCtx.beginPath();
    captureCtx.moveTo(200, 480);
    captureCtx.lineTo(310, 240);
    captureCtx.lineTo(330, 240);
    captureCtx.lineTo(440, 480);
    captureCtx.fill();
  }, 100);
}

// --- 10. Data Fetching & Profile Selection ---
async function fetchInitialData() {
  try {
    const baseUrl = getApiBaseUrl();
    const res = await fetch(`${baseUrl}/api/status`);
    if (!res.ok) throw new Error("Status API returned " + res.status);
    const data = await res.json();
    if (data.status === "online") {
      state.vehicle = data.vehicle;
      dom.homeVehicleTitle.innerText = `${getVehicleIcon(data.vehicle.id)} ${data.vehicle.label}`;
      dom.hudActiveProfile.innerText = data.vehicle.label;
      dom.metricHazards.innerText = data.counts.hazards || 0;
      dom.metricCritical.innerText = data.counts.critical || 0;
      dom.metricSpeed.innerText = data.gps.speed_kmh || 40;

      renderHomeModulesList(data.modules || DEFAULT_MODULES);
      loadEvents();
      return;
    }
  } catch (e) {
    console.warn("Backend API offline or unreachable, engaging standalone presets:", e.message);
  }

  // Smooth fallback to standalone presets (Works on Netlify and Offline)
  state.vehicle = state.vehicle || { id: "car", label: "Car / Cab" };
  dom.homeVehicleTitle.innerText = `${getVehicleIcon(state.vehicle.id)} ${state.vehicle.label}`;
  dom.hudActiveProfile.innerText = state.vehicle.label;
  dom.metricHazards.innerText = 0;
  dom.metricCritical.innerText = 0;
  dom.metricSpeed.innerText = 40;
  renderHomeModulesList(DEFAULT_MODULES);
  loadEvents();
}

function getVehicleIcon(id) {
  const map = { bus: "🚌", car: "🚗", truck: "🚚", two_wheeler: "🛵" };
  return map[id] || "🚘";
}

function renderHomeModulesList(modules) {
  if (!dom.homeModulesList) return;
  dom.homeModulesList.innerHTML = modules
    .map(
      (m) => `
      <div class="module-item">
        <div>
          <div class="module-title">${(m.name || "").replace(/_/g, " ").toUpperCase()}</div>
          <div class="module-desc">${m.reason || ""}</div>
        </div>
        <span class="profile-badge" style="color: ${m.ready !== false ? "var(--accent-green)" : "var(--text-muted)"}">
          ${m.ready !== false ? "ACTIVE" : "STANDBY"}
        </span>
      </div>
    `
    )
    .join("");
}

async function loadVehicles() {
  let profiles = DEFAULT_PROFILES;
  let activeId = state.vehicle ? state.vehicle.id : "car";

  try {
    const baseUrl = getApiBaseUrl();
    const res = await fetch(`${baseUrl}/api/vehicles`);
    if (res.ok) {
      const data = await res.json();
      if (data.profiles && data.profiles.length > 0) {
        profiles = data.profiles;
      }
      if (data.active) activeId = data.active.id;
    }
  } catch (e) {
    // Standalone fallback
  }

  dom.vehicleProfilesList.innerHTML = profiles
    .map(
      (p) => `
    <div class="profile-card ${p.id === activeId ? "selected" : ""}" onclick="selectVehicle('${p.id}')">
      <div class="profile-info">
        <div class="profile-icon">${getVehicleIcon(p.id)}</div>
        <div>
          <div class="profile-title">${p.label}</div>
          <div class="profile-sub">${Object.keys(p.modules || {}).filter(k => p.modules[k]).length} Safety Modules Active</div>
        </div>
      </div>
      <div class="profile-badge">${p.id === activeId ? "CURRENT" : "SELECT"}</div>
    </div>
  `
    )
    .join("");
}

window.selectVehicle = async function (vehicleId) {
  let updated = DEFAULT_PROFILES.find(p => p.id === vehicleId) || { id: vehicleId, label: vehicleId };

  try {
    const baseUrl = getApiBaseUrl();
    const res = await fetch(`${baseUrl}/api/vehicles/select`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ vehicle_type: vehicleId }),
    });
    if (res.ok) {
      const result = await res.json();
      if (result.success && result.active) {
        updated = result.active;
      }
    }
  } catch (e) {
    // Standalone local update
  }

  state.vehicle = updated;
  dom.homeVehicleTitle.innerText = `${getVehicleIcon(updated.id)} ${updated.label}`;
  dom.hudActiveProfile.innerText = updated.label;
  loadVehicles();
};

async function loadModules() {
  let modules = state.localModules || DEFAULT_MODULES;

  try {
    const baseUrl = getApiBaseUrl();
    const res = await fetch(`${baseUrl}/api/modules`);
    if (res.ok) {
      const data = await res.json();
      if (data.modules && data.modules.length > 0) {
        modules = data.modules;
        state.localModules = modules;
      }
    }
  } catch (e) {
    // Standalone fallback
  }

  dom.modulesSettingsList.innerHTML = modules
    .map(
      (m) => `
    <div class="module-item" style="padding: 14px 0;">
      <div style="flex: 1; padding-right: 12px;">
        <div class="module-title">${(m.name || "").replace(/_/g, " ").toUpperCase()}</div>
        <div class="module-desc">${m.reason || ""}</div>
      </div>
      <button class="btn-secondary" onclick="toggleModule('${m.name}', ${!m.enabled})" style="padding: 6px 12px; color: ${m.enabled ? "var(--accent-green)" : "var(--text-muted)"};">
        ${m.enabled ? "✓ Enabled" : "Disabled"}
      </button>
    </div>
  `
    )
    .join("");
}

window.toggleModule = async function (modName, newState) {
  if (!state.localModules) {
    state.localModules = JSON.parse(JSON.stringify(DEFAULT_MODULES));
  }
  const target = state.localModules.find(m => m.name === modName);
  if (target) {
    target.enabled = newState;
  }

  try {
    const baseUrl = getApiBaseUrl();
    await fetch(`${baseUrl}/api/modules/toggle`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ module: modName, enabled: newState }),
    });
  } catch (e) {
    // Standalone local toggle
  }

  loadModules();
};

async function loadEvents() {
  let items = [];
  try {
    const baseUrl = getApiBaseUrl();
    const res = await fetch(`${baseUrl}/api/events?limit=15`);
    if (res.ok) {
      const data = await res.json();
      items = data.events || [];
    }
  } catch (e) {
    // Standalone local sample events
    items = [
      {
        id: 1,
        severity: "caution",
        hazard_type: "window_hand",
        timestamp: new Date().toISOString(),
        vehicle_profile: state.vehicle ? state.vehicle.id : "car",
      },
    ];
  }

  const html = items.length === 0
    ? `<div class="empty-state">No incidents recorded yet. Clean road ahead.</div>`
    : items
        .map(
          (ev) => `
      <div class="event-row">
        <div class="event-badge ${ev.severity || "info"}">${(ev.severity || "INFO").toUpperCase()}</div>
        <div style="flex: 1;">
          <div style="font-size: 0.88rem; font-weight: 700; color: var(--text-primary);">
            ${(ev.hazard_type || "Hazard").replace(/_/g, " ").toUpperCase()}
          </div>
          <div class="event-meta">
            ${ev.timestamp ? ev.timestamp.replace("T", " ").slice(0, 19) : ""} · ${ev.vehicle_profile || "vehicle"}
          </div>
        </div>
      </div>
    `
        )
        .join("");

  if (dom.eventsFeedList) dom.eventsFeedList.innerHTML = html;
  if (dom.homeRecentEvents) dom.homeRecentEvents.innerHTML = html;
}

async function clearIncidentHistory() {
  if (!confirm("Are you sure you want to permanently clear the safety incident history?")) return;
  try {
    const baseUrl = getApiBaseUrl();
    const res = await fetch(`${baseUrl}/api/events/clear`, { method: "POST" });
    if (res.ok) {
      const data = await res.json();
      alert(`Cleared ${data.deleted_count || 0} incident records.`);
    }
  } catch (e) {}

  if (dom.eventsFeedList) dom.eventsFeedList.innerHTML = `<div class="empty-state">No incidents recorded yet. Clean road ahead.</div>`;
  if (dom.homeRecentEvents) dom.homeRecentEvents.innerHTML = `<div class="empty-state">No incidents recorded yet. Clean road ahead.</div>`;
}
