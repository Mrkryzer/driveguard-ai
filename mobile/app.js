/**
 * DRIVEGUARD AI — Mobile-First Progressive Web Application
 * Adaptive Vehicle Safety Intelligence & Live Computer Vision Viewfinder
 */

// --- 1. State Management ---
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
  modules: [],
  events: [],
  captureWidth: 640,
  captureHeight: 480,
};

// Offscreen canvas for fast frame serialization
const captureCanvas = document.createElement("canvas");
const captureCtx = captureCanvas.getContext("2d", { willReadFrequently: true });

// --- 2. DOM Elements ---
const dom = {
  tabs: document.querySelectorAll(".nav-tab"),
  views: document.querySelectorAll(".app-view"),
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

// --- 5. WebSocket Real-Time Inference Bridge ---
function initWebSocket() {
  const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
  const wsUrl = `${protocol}//${window.location.host}/ws/stream`;

  dom.wsText.innerText = "Connecting...";
  dom.wsDot.className = "status-dot offline";

  state.ws = new WebSocket(wsUrl);
  state.ws.binaryType = "blob";

  state.ws.onopen = () => {
    dom.wsText.innerText = "Live AI Link";
    dom.wsDot.className = "status-dot";
    // Sync active monitoring role with backend
    state.ws.send(JSON.stringify({ type: "set_role", role: state.currentRole }));
  };

  state.ws.onclose = () => {
    dom.wsText.innerText = "Offline";
    dom.wsDot.className = "status-dot offline";
    // Automatic retry in 3 seconds
    setTimeout(initWebSocket, 3000);
  };

  state.ws.onerror = () => {
    dom.wsText.innerText = "Connection Error";
    dom.wsDot.className = "status-dot offline";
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
}

function switchMonitoringMode(role) {
  state.currentRole = role;

  if (role === "cabin") {
    state.facingMode = "user"; // Cabin driver monitoring uses front selfie camera
    if (dom.btnModeCabin) dom.btnModeCabin.classList.add("active", "cabin");
    if (dom.btnModeRoad) dom.btnModeRoad.classList.remove("active");
    if (dom.hudModePill) dom.hudModePill.innerText = "CABIN DMS";
    if (dom.cabinPcContainer) dom.cabinPcContainer.style.display = "block";
    if (dom.roadTelemetryCard) dom.roadTelemetryCard.style.display = "none";
    if (dom.btnLoopDemo) dom.btnLoopDemo.innerText = "🎬 Run Demo Video Loop (Cabin Driver)";
  } else {
    state.currentRole = "forward";
    state.facingMode = "environment"; // Road obstacle monitoring uses rear camera
    if (dom.btnModeRoad) dom.btnModeRoad.classList.add("active");
    if (dom.btnModeCabin) dom.btnModeCabin.classList.remove("active", "cabin");
    if (dom.hudModePill) dom.hudModePill.innerText = "ROAD CAM";
    if (dom.cabinPcContainer) dom.cabinPcContainer.style.display = "none";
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

// --- 7. Frame Transmission Loop ---
function startFrameTransmission() {
  if (state.frameIntervalId) clearInterval(state.frameIntervalId);

  captureCanvas.width = state.captureWidth;
  captureCanvas.height = state.captureHeight;

  // Stream at 12 FPS (approx every 83 ms) for optimal mobile bandwidth & CPU usage
  state.frameIntervalId = setInterval(() => {
    if (!state.isMonitoring || !state.ws || state.ws.readyState !== WebSocket.OPEN) {
      return;
    }

    const sourceEl = state.loopDemoActive ? state.demoVideoElement : dom.video;
    if (!sourceEl || sourceEl.readyState < 2) return;

    captureCtx.drawImage(sourceEl, 0, 0, state.captureWidth, state.captureHeight);

    captureCanvas.toBlob(
      (blob) => {
        if (blob && state.ws && state.ws.readyState === WebSocket.OPEN) {
          state.ws.send(blob);
        }
      },
      "image/jpeg",
      0.65
    );
  }, 85);
}

// --- Audio Chime Synthesizer (Web Audio API) ---
let audioCtx = null;
let lastChimeTime = 0;

function playAudioChime(level) {
  const now = Date.now();
  if (now - lastChimeTime < 2500) return;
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

// --- 8. Detection Overlay Rendering ---
function handleDetections(data) {
  state.fps = data.fps || 0;
  state.latencyMs = data.latency_ms || 0;
  state.lastDetections = data.hazards || [];

  dom.hudFpsPill.innerText = `${state.fps.toFixed(1)} FPS`;
  dom.hudLatency.innerText = `${state.latencyMs.toFixed(1)} ms`;
  dom.hudDetCount.innerText = data.total_count || 0;

  if (data.hazard_level === "danger" || data.hazard_level === "caution") {
    playAudioChime(data.hazard_level);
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
    const windowHazards = (data.hazards || []).filter((h) => String(h.hazard_type).includes("window"));
    if (dom.pcWindowBox && dom.pcWindowState) {
      if (windowHazards.length > 0) {
        dom.pcWindowBox.className = "pc-status-box danger";
        dom.pcWindowState.innerText = `HAZARD: ${windowHazards.length} Intrusion(s)`;
      } else {
        dom.pcWindowBox.className = "pc-status-box success";
        dom.pcWindowState.innerText = "Windows Secure";
      }
    }
  }

  updateAlertBadge(data.hazard_level, data.danger_count, data.caution_count);
  renderCanvasOverlays(data.hazards || [], dom.canvas.width, dom.canvas.height, data.annotated_b64);
}

function updateAlertBadge(level, dangerCount = 0, cautionCount = 0) {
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

  if (!hazards || hazards.length === 0) return;

  const scaleX = canvasW / state.captureWidth;
  const scaleY = canvasH / state.captureHeight;

  hazards.forEach((h) => {
    if (h.box) {
      // Object or Pothole bounding box
      const [x1, y1, x2, y2] = h.box;
      const bx = x1 * scaleX;
      const by = y1 * scaleY;
      const bw = (x2 - x1) * scaleX;
      const bh = (y2 - y1) * scaleY;

      let strokeColor = "#00E676";
      if (h.severity === "danger") strokeColor = "#FF334B";
      else if (h.severity === "caution") strokeColor = "#FF9800";

      // Draw box
      ctx.lineWidth = 2.5;
      ctx.strokeStyle = strokeColor;
      ctx.strokeRect(bx, by, bw, bh);

      // Label badge
      const name = h.class_name ? h.class_name.toUpperCase() : (h.hazard_type || "OBJECT").toUpperCase();
      const dist = h.distance_m != null ? ` · ${h.distance_m}m` : "";
      const labelText = `${name}${dist}`;

      ctx.font = "bold 11px -apple-system, sans-serif";
      const textW = ctx.measureText(labelText).width;

      ctx.fillStyle = strokeColor;
      ctx.fillRect(bx, Math.max(0, by - 18), textW + 10, 18);

      ctx.fillStyle = "#0B0E14";
      ctx.fillText(labelText, bx + 5, Math.max(12, by - 5));
    } else if (h.hazard_type === "drowsiness" || h.hazard_type === "yawning" || h.hazard_type === "distraction") {
      // Driver fatigue banner overlay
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

// --- 9. Demo Video Loop Fallback ---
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
    v.src = "/mobile/sample_road.mp4"; // Served if present
    v.loop = true;
    v.muted = true;
    v.playsInline = true;
    v.crossOrigin = "anonymous";
    state.demoVideoElement = v;
  }

  // If local sample video not present, fallback to simulated canvas loop
  state.demoVideoElement.play().then(() => {
    dom.video.srcObject = state.demoVideoElement.captureStream ? state.demoVideoElement.captureStream() : null;
  }).catch(() => {
    // Generate synthetic road frame animation
    animateSyntheticRoad();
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
  dom.btnLoopDemo.innerText = "🎬 Run Demo Video Loop (Road Obstacles)";
  stopCamera();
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
    const res = await fetch("/api/status");
    const data = await res.json();
    if (data.status === "online") {
      state.vehicle = data.vehicle;
      dom.homeVehicleTitle.innerText = `${getVehicleIcon(data.vehicle.id)} ${data.vehicle.label}`;
      dom.hudActiveProfile.innerText = data.vehicle.label;
      dom.metricHazards.innerText = data.counts.hazards || 0;
      dom.metricCritical.innerText = data.counts.critical || 0;
      dom.metricSpeed.innerText = data.gps.speed_kmh || 40;

      renderHomeModulesList(data.modules || []);
      loadEvents();
    }
  } catch (e) {
    console.warn("API status fetch error:", e);
  }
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
          <div class="module-title">${m.name.replace(/_/g, " ").toUpperCase()}</div>
          <div class="module-desc">${m.reason}</div>
        </div>
        <span class="profile-badge" style="color: ${m.ready ? "var(--accent-green)" : "var(--text-muted)"}">
          ${m.ready ? "ACTIVE" : "STANDBY"}
        </span>
      </div>
    `
    )
    .join("");
}

async function loadVehicles() {
  try {
    const res = await fetch("/api/vehicles");
    const data = await res.json();
    const activeId = data.active.id;

    dom.vehicleProfilesList.innerHTML = data.profiles
      .map(
        (p) => `
      <div class="profile-card ${p.id === activeId ? "selected" : ""}" onclick="selectVehicle('${p.id}')">
        <div class="profile-info">
          <div class="profile-icon">${getVehicleIcon(p.id)}</div>
          <div>
            <div class="profile-title">${p.label}</div>
            <div class="profile-sub">${Object.keys(p.modules).filter(k => p.modules[k]).length} Safety Modules Active</div>
          </div>
        </div>
        <div class="profile-badge">${p.id === activeId ? "CURRENT" : "SELECT"}</div>
      </div>
    `
      )
      .join("");
  } catch (e) {
    dom.vehicleProfilesList.innerHTML = `<div class="empty-state">Unable to load vehicle profiles.</div>`;
  }
}

window.selectVehicle = async function (vehicleId) {
  try {
    const res = await fetch("/api/vehicles/select", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ vehicle_type: vehicleId }),
    });
    const result = await res.json();
    if (result.success) {
      state.vehicle = result.active;
      dom.homeVehicleTitle.innerText = `${getVehicleIcon(result.active.id)} ${result.active.label}`;
      dom.hudActiveProfile.innerText = result.active.label;
      loadVehicles();
    }
  } catch (e) {
    alert("Failed to switch vehicle profile: " + e.message);
  }
};

async function loadModules() {
  try {
    const res = await fetch("/api/modules");
    const data = await res.json();
    dom.modulesSettingsList.innerHTML = data.modules
      .map(
        (m) => `
      <div class="module-item" style="padding: 14px 0;">
        <div style="flex: 1; padding-right: 12px;">
          <div class="module-title">${m.name.replace(/_/g, " ").toUpperCase()}</div>
          <div class="module-desc">${m.reason}</div>
        </div>
        <button class="btn-secondary" onclick="toggleModule('${m.name}', ${!m.enabled})" style="padding: 6px 12px;">
          ${m.enabled ? "Enabled" : "Disabled"}
        </button>
      </div>
    `
      )
      .join("");
  } catch (e) {
    dom.modulesSettingsList.innerHTML = `<div class="empty-state">Unable to load module states.</div>`;
  }
}

window.toggleModule = async function (modName, newState) {
  try {
    await fetch("/api/modules/toggle", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ module: modName, enabled: newState }),
    });
    loadModules();
  } catch (e) {
    alert("Module toggle error: " + e.message);
  }
};

async function loadEvents() {
  try {
    const res = await fetch("/api/events?limit=15");
    const data = await res.json();
    const items = data.events || [];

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
  } catch (e) {
    if (dom.eventsFeedList) dom.eventsFeedList.innerHTML = `<div class="empty-state">Unable to load event feed.</div>`;
  }
}

async function clearIncidentHistory() {
  if (!confirm("Are you sure you want to permanently clear the safety incident history?")) return;
  try {
    const res = await fetch("/api/events/clear", { method: "POST" });
    const data = await res.json();
    if (data.success) {
      alert(`Cleared ${data.deleted_count} incident records.`);
      loadEvents();
      fetchInitialData();
    }
  } catch (e) {
    alert("Failed to clear incident history: " + e.message);
  }
}
