import React, { useCallback, useEffect, useRef, useState } from "react";
import {
  Camera,
  Play,
  Square,
  Pause,
  RotateCcw,
  Eye,
  Compass,
  Smartphone,
  Activity,
  Volume2,
  VolumeX,
  AlertTriangle,
  Wifi,
  WifiOff,
  Video,
} from "lucide-react";
import { api, buildWsUrl } from "../services/api";
import { triggerAlertAudio, unlockBrowserAudio } from "../services/speech";

const STATUS_THEMES = {
  NORMAL: {
    badge: "bg-emerald-500/15 text-emerald-400 border-emerald-500/35",
    ring: "border-emerald-500/30",
    label: "NORMAL",
  },
  WARNING: {
    badge: "bg-amber-500/15 text-amber-400 border-amber-500/40",
    ring: "border-amber-500/45",
    label: "WARNING",
  },
  CRITICAL: {
    badge: "bg-red-500/20 text-red-400 border-red-500/50",
    ring: "border-red-500/60",
    label: "CRITICAL",
  },
};

export function LiveMonitor() {
  const videoRef = useRef(null);
  const overlayRef = useRef(null);
  const captureCanvasRef = useRef(null);
  const wsRef = useRef(null);
  const streamRef = useRef(null);
  const loopTimerRef = useRef(null);
  const inFlightRef = useRef(false);
  const lastAckAtRef = useRef(0);
  const pausedRef = useRef(false);
  const audioEnabledRef = useRef(true);
  const sessionStartRef = useRef(0);

  const [monitoring, setMonitoring] = useState(false);
  const [paused, setPaused] = useState(false);
  const [cameraReady, setCameraReady] = useState(false);
  const [cameraError, setCameraError] = useState("");
  const [wsConnected, setWsConnected] = useState(false);
  const [sessionId, setSessionId] = useState(null);
  const [audioEnabled, setAudioEnabled] = useState(() => {
    try {
      return localStorage.getItem("driveguard_audio") !== "false";
    } catch {
      return true;
    }
  });

  const [result, setResult] = useState(null);
  const [recentAlerts, setRecentAlerts] = useState([]);
  const [demoMode, setDemoMode] = useState(false);

  useEffect(() => {
    pausedRef.current = paused;
  }, [paused]);

  useEffect(() => {
    audioEnabledRef.current = audioEnabled;
  }, [audioEnabled]);

  const stopCameraTracks = useCallback(() => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
    setCameraReady(false);
  }, []);

  const startFrontCamera = useCallback(async () => {
    setCameraError("");
    setDemoMode(false);
    stopCameraTracks();

    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      setCameraError(
        "Camera access requires HTTPS or localhost. On Android over LAN, serve over HTTPS or use the Presentation Demo Feed."
      );
      return false;
    }

    try {
      const preferredId = localStorage.getItem("driveguard_camera_id");
      const constraints = {
        video: preferredId
          ? { deviceId: { exact: preferredId }, width: { ideal: 640 }, height: { ideal: 480 } }
          : { facingMode: "user", width: { ideal: 640 }, height: { ideal: 480 } },
        audio: false,
      };
      const stream = await navigator.mediaDevices.getUserMedia(constraints);
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.src = "";
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
      }
      setCameraReady(true);
      return true;
    } catch (err) {
      setCameraError(`Unable to access front camera: ${err.message || err.name}`);
      return false;
    }
  }, [stopCameraTracks]);

  const startDemoVideo = useCallback(async () => {
    setCameraError("");
    stopCameraTracks();
    setDemoMode(true);
    if (videoRef.current) {
      videoRef.current.srcObject = null;
      videoRef.current.src = "/sample_cabin.mp4";
      try {
        await videoRef.current.play();
        setCameraReady(true);
      } catch (err) {
        setCameraError(`Unable to play demo video: ${err.message}`);
      }
    }
  }, [stopCameraTracks]);

  const drawOverlay = useCallback((payload) => {
    const canvas = overlayRef.current;
    const video = videoRef.current;
    if (!canvas || !video) return;

    const dispW = video.clientWidth || 640;
    const dispH = video.clientHeight || 480;
    if (canvas.width !== dispW || canvas.height !== dispH) {
      canvas.width = dispW;
      canvas.height = dispH;
    }

    const ctx = canvas.getContext("2d");
    ctx.clearRect(0, 0, dispW, dispH);

    const tel = payload?.telemetry;
    if (!tel || !tel.frame_width || !tel.frame_height) return;

    const sx = dispW / tel.frame_width;
    const sy = dispH / tel.frame_height;

    const status = payload.driver_status || "NORMAL";
    const strokeMain =
      status === "CRITICAL" ? "#EF4444" : status === "WARNING" ? "#F59E0B" : "#56C8FF";

    // Draw Face Bounding Box
    if (tel.face_detected && tel.face_bbox) {
      const [x1, y1, x2, y2] = tel.face_bbox;
      const rx = x1 * sx;
      const ry = y1 * sy;
      const rw = (x2 - x1) * sx;
      const rh = (y2 - y1) * sy;

      ctx.strokeStyle = strokeMain;
      ctx.lineWidth = 2;
      ctx.strokeRect(rx, ry, rw, rh);

      ctx.fillStyle = "rgba(7, 17, 31, 0.78)";
      ctx.fillRect(rx, Math.max(0, ry - 22), 145, 20);
      ctx.fillStyle = strokeMain;
      ctx.font = "600 11px Inter, sans-serif";
      ctx.fillText(
        `EAR ${tel.ear ?? "—"} • ${tel.eye_status}`,
        rx + 6,
        Math.max(13, ry - 8)
      );
    }

    // Draw Eye Landmarks
    const eyeColor = tel.eye_status === "CLOSED" ? "#EF4444" : "#22C55E";
    ctx.fillStyle = eyeColor;
    [...(tel.left_eye_points || []), ...(tel.right_eye_points || [])].forEach(([px, py]) => {
      ctx.beginPath();
      ctx.arc(px * sx, py * sy, 2.2, 0, Math.PI * 2);
      ctx.fill();
    });

    // Draw Mouth Landmarks
    ctx.fillStyle = "#56C8FF";
    (tel.mouth_points || []).forEach(([px, py]) => {
      ctx.beginPath();
      ctx.arc(px * sx, py * sy, 2.2, 0, Math.PI * 2);
      ctx.fill();
    });

    // Draw 3D Head Pose Vector
    if (tel.nose_point && tel.nose_endpoint) {
      ctx.strokeStyle = tel.head_position === "FORWARD" ? "#56C8FF" : "#F59E0B";
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(tel.nose_point[0] * sx, tel.nose_point[1] * sy);
      ctx.lineTo(tel.nose_endpoint[0] * sx, tel.nose_endpoint[1] * sy);
      ctx.stroke();
    }

    // Draw Phone Detection Bounding Box
    (tel.phone_boxes || []).forEach(([x1, y1, x2, y2]) => {
      const rx = x1 * sx;
      const ry = y1 * sy;
      ctx.strokeStyle = "#EF4444";
      ctx.lineWidth = 2.5;
      ctx.strokeRect(rx, ry, (x2 - x1) * sx, (y2 - y1) * sy);
      ctx.fillStyle = "#EF4444";
      ctx.fillRect(rx, Math.max(0, ry - 20), 120, 20);
      ctx.fillStyle = "#FFFFFF";
      ctx.font = "700 11px Inter, sans-serif";
      ctx.fillText(
        `PHONE ${(tel.phone_confidence * 100).toFixed(0)}%`,
        rx + 5,
        Math.max(14, ry - 6)
      );
    });
  }, []);

  const stopMonitoring = useCallback(async () => {
    if (loopTimerRef.current) {
      clearInterval(loopTimerRef.current);
      loopTimerRef.current = null;
    }
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
    inFlightRef.current = false;
    setWsConnected(false);
    setMonitoring(false);
    setPaused(false);

    if (sessionId) {
      const dur = sessionStartRef.current
        ? (Date.now() - sessionStartRef.current) / 1000
        : undefined;
      try {
        await api.stopSession(sessionId, dur);
      } catch {
        // ignore network error on stop
      }
    }
  }, [sessionId]);

  const startMonitoring = async () => {
    unlockBrowserAudio();

    if (!cameraReady && !demoMode) {
      const ok = await startFrontCamera();
      if (!ok) return;
    }

    let createdId = `DG-LIVE-${Date.now().toString().slice(-4)}`;
    try {
      const created = await api.createSession({
        driver_id: "DRV-001",
        driver_name: "Primary Driver",
        vehicle_type: "car",
        camera_label: demoMode ? "Demo Cabin Video" : "Front Facing Camera",
      });
      createdId = created.id;
    } catch {
      // backend will auto-create session on WS connect if needed
    }

    setSessionId(createdId);
    sessionStartRef.current = Date.now();
    setMonitoring(true);
    setPaused(false);
    inFlightRef.current = false;

    const ws = new WebSocket(buildWsUrl(`/ws/monitor/${createdId}`));
    wsRef.current = ws;

    ws.onopen = () => {
      setWsConnected(true);
      lastAckAtRef.current = Date.now();
    };

    ws.onclose = () => {
      setWsConnected(false);
      inFlightRef.current = false;
    };

    ws.onerror = () => {
      setWsConnected(false);
      inFlightRef.current = false;
    };

    ws.onmessage = (event) => {
      inFlightRef.current = false;
      lastAckAtRef.current = Date.now();
      try {
        const data = JSON.parse(event.data);
        if (data.type === "pong" || data.error) return;
        setResult(data);
        drawOverlay(data);
        if (data.alert) {
          setRecentAlerts((prev) => [data.alert, ...prev].slice(0, 8));
          triggerAlertAudio(data.alert, audioEnabledRef.current);
        }
      } catch {
        // ignore malformed message
      }
    };

    if (!captureCanvasRef.current) {
      captureCanvasRef.current = document.createElement("canvas");
    }

    // Send latest frame only when no prior inference is in-flight (or 1.5s watchdog elapsed)
    loopTimerRef.current = setInterval(() => {
      if (pausedRef.current) return;
      const socket = wsRef.current;
      const video = videoRef.current;
      if (!socket || socket.readyState !== WebSocket.OPEN || !video) return;
      if (video.readyState < 2 || video.videoWidth === 0) return;

      const now = Date.now();
      if (inFlightRef.current && now - lastAckAtRef.current < 1500) {
        return;
      }

      const targetW = 480;
      const scale = targetW / video.videoWidth;
      const targetH = Math.max(1, Math.round(video.videoHeight * scale));
      const c = captureCanvasRef.current;
      if (c.width !== targetW || c.height !== targetH) {
        c.width = targetW;
        c.height = targetH;
      }
      const ctx = c.getContext("2d");
      ctx.drawImage(video, 0, 0, targetW, targetH);

      inFlightRef.current = true;
      c.toBlob(
        (blob) => {
          if (!blob || socket.readyState !== WebSocket.OPEN) {
            inFlightRef.current = false;
            return;
          }
          socket.send(blob);
        },
        "image/jpeg",
        0.68
      );
    }, 100);
  };

  useEffect(() => {
    startFrontCamera();
    return () => {
      if (loopTimerRef.current) clearInterval(loopTimerRef.current);
      if (wsRef.current) wsRef.current.close();
      stopCameraTracks();
    };
  }, [startFrontCamera, stopCameraTracks]);

  const driverStatus = result?.driver_status || "NORMAL";
  const theme = STATUS_THEMES[driverStatus] || STATUS_THEMES.NORMAL;
  const tel = result?.telemetry || {};
  const metrics = result?.metrics || {};
  const risk = result?.risk || {};
  const topDetConf = (result?.detections || [])[0]?.confidence;

  return (
    <div className="space-y-5">
      {/* Header & Controls */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl sm:text-2xl font-semibold text-white">Live Driver Monitoring</h1>
          <p className="text-xs sm:text-sm text-[#94A9BD]">
            Real-time webcam frame streaming to FastAPI AI engine •{" "}
            <span className="font-mono text-[#56C8FF]">
              {sessionId || "READY TO START"}
            </span>
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {!monitoring ? (
            <button
              onClick={startMonitoring}
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-[#2498F5] hover:bg-[#35A3FB] text-white text-sm font-semibold shadow-[0_6px_20px_rgba(36,152,245,0.3)]"
            >
              <Play className="w-4 h-4 fill-current" />
              Start Monitoring
            </button>
          ) : (
            <>
              <button
                onClick={() => setPaused((p) => !p)}
                className="inline-flex items-center gap-2 px-3.5 py-2.5 rounded-xl bg-[#0D1B2A] border border-[#1C324B] hover:border-[#2498F5]/50 text-white text-sm font-medium"
              >
                {paused ? <Play className="w-4 h-4" /> : <Pause className="w-4 h-4" />}
                {paused ? "Resume" : "Pause"}
              </button>
              <button
                onClick={stopMonitoring}
                className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-red-500/20 border border-red-500/40 hover:bg-red-500/30 text-red-300 text-sm font-semibold"
              >
                <Square className="w-4 h-4 fill-current" />
                Stop
              </button>
            </>
          )}

          <button
            onClick={demoMode ? startFrontCamera : startDemoVideo}
            className="px-3 py-2.5 rounded-xl bg-[#0D1B2A] border border-[#1C324B] hover:border-[#56C8FF]/40 text-xs font-medium text-[#94A9BD] hover:text-white"
            title="Switch between Live Camera and Cabin Verification Video"
          >
            {demoMode ? "Live Camera" : "Demo Video"}
          </button>

          <button
            onClick={() => {
              const next = !audioEnabled;
              setAudioEnabled(next);
              try {
                localStorage.setItem("driveguard_audio", String(next));
              } catch {
                // ignore
              }
            }}
            className={`p-2.5 rounded-xl border text-sm ${
              audioEnabled
                ? "bg-[#0D1B2A] border-[#2498F5]/40 text-[#56C8FF]"
                : "bg-[#0D1B2A] border-[#1C324B] text-[#94A9BD]"
            }`}
            title={audioEnabled ? "Audio alerts enabled" : "Audio alerts muted"}
          >
            {audioEnabled ? <Volume2 className="w-4 h-4" /> : <VolumeX className="w-4 h-4" />}
          </button>
        </div>
      </div>

      {/* Main Grid: Camera Preview + Telemetry HUD */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Camera Feed Box */}
        <div className={`lg:col-span-7 automotive-card rounded-2xl p-3 border ${theme.ring}`}>
          <div className="relative w-full aspect-[4/3] rounded-xl overflow-hidden bg-[#040A12] border border-[#1C324B]">
            <video
              ref={videoRef}
              playsInline
              muted
              loop={demoMode}
              className="w-full h-full object-cover"
            />
            <canvas
              ref={overlayRef}
              className="absolute inset-0 w-full h-full pointer-events-none"
            />

            {/* Subtle scanning line when monitoring & face searching */}
            {monitoring && !paused && !tel.face_detected && (
              <div className="absolute inset-x-0 top-0 h-1 bg-gradient-to-r from-transparent via-[#56C8FF] to-transparent animate-scan-line pointer-events-none" />
            )}

            {/* Top HUD Pills */}
            <div className="absolute top-3 left-3 right-3 flex items-center justify-between gap-2 pointer-events-none">
              <div className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-[#07111F]/85 border border-[#1C324B] text-xs backdrop-blur-sm">
                {wsConnected ? (
                  <>
                    <Wifi className="w-3.5 h-3.5 text-emerald-400" />
                    <span className="font-mono text-white">
                      {metrics.fps ?? 0} FPS • {metrics.inference_ms ?? 0} ms
                    </span>
                  </>
                ) : (
                  <>
                    <WifiOff className="w-3.5 h-3.5 text-[#94A9BD]" />
                    <span className="text-[#94A9BD]">
                      {monitoring ? "Connecting WS..." : "Preview Mode"}
                    </span>
                  </>
                )}
              </div>

              <span className={`px-3 py-1 rounded-full text-xs font-semibold border ${theme.badge}`}>
                {paused ? "PAUSED" : theme.label}
              </span>
            </div>

            {/* Camera Error Fallback */}
            {cameraError && (
              <div className="absolute inset-0 bg-[#07111F]/95 flex flex-col items-center justify-center p-6 text-center gap-3">
                <Camera className="w-10 h-10 text-amber-400" />
                <p className="text-sm text-white font-medium max-w-md">{cameraError}</p>
                <div className="flex flex-wrap items-center justify-center gap-2.5">
                  <button
                    onClick={startFrontCamera}
                    className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-[#2498F5] text-white text-xs font-semibold"
                  >
                    <RotateCcw className="w-3.5 h-3.5" /> Retry Camera Permission
                  </button>
                  <button
                    onClick={startDemoVideo}
                    className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-[#0D1B2A] border border-[#1C324B] hover:border-[#56C8FF]/50 text-[#56C8FF] text-xs font-semibold"
                  >
                    <Video className="w-3.5 h-3.5" /> Use Demo Cabin Feed
                  </button>
                </div>
              </div>
            )}
          </div>

          <div className="mt-2.5 px-1 flex flex-wrap items-center justify-between text-xs text-[#94A9BD] gap-2">
            <span>
              Camera: {demoMode ? "Cabin Demo Stream" : cameraReady ? "Front Camera Active" : "Unavailable"}
            </span>
            <span>
              Confidence:{" "}
              <strong className="text-white font-mono">
                {topDetConf != null ? `${Math.round(topDetConf * 100)}%` : "—"}
              </strong>
            </span>
          </div>
        </div>

        {/* Live Telemetry Cards */}
        <div className="lg:col-span-5 space-y-3.5">
          {/* Prototype Risk Score Bar */}
          <div className="automotive-card rounded-2xl p-4">
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs uppercase tracking-wider text-[#94A9BD] font-semibold">
                Prototype Risk Indicator
              </span>
              <span className="text-lg font-mono font-semibold text-white">
                {risk.score ?? 0} / 100
              </span>
            </div>
            <div className="w-full h-2.5 rounded-full bg-[#07111F] overflow-hidden border border-[#1C324B]">
              <div
                className={`h-full transition-all duration-300 ${
                  driverStatus === "CRITICAL"
                    ? "bg-red-500"
                    : driverStatus === "WARNING"
                    ? "bg-amber-400"
                    : "bg-[#2498F5]"
                }`}
                style={{ width: `${Math.min(100, risk.score ?? 0)}%` }}
              />
            </div>
            <p className="text-[11px] text-[#94A9BD] mt-2">
              Heuristic telemetry index (non-medical prototype indicator).
            </p>
          </div>

          {/* Metric Grid */}
          <div className="grid grid-cols-2 gap-3">
            <div className="automotive-card rounded-2xl p-3.5">
              <div className="flex items-center gap-2 text-xs text-[#94A9BD] mb-1">
                <Eye className="w-3.5 h-3.5 text-[#56C8FF]" />
                Eye Status
              </div>
              <div className="text-base font-semibold text-white">
                {tel.eye_status || "READY"}
              </div>
              <div className="text-[11px] text-[#94A9BD] font-mono mt-0.5">
                EAR: {tel.ear ?? "—"} • PERCLOS: {tel.perclos_pct ?? 0}%
              </div>
            </div>

            <div className="automotive-card rounded-2xl p-3.5">
              <div className="flex items-center gap-2 text-xs text-[#94A9BD] mb-1">
                <Activity className="w-3.5 h-3.5 text-[#2498F5]" />
                Drowsiness
              </div>
              <div className="text-base font-semibold text-white truncate">
                {tel.drowsiness_status || "STANDBY"}
              </div>
              <div className="text-[11px] text-[#94A9BD] font-mono mt-0.5">
                MAR: {tel.mar ?? "—"} • Shut: {tel.closed_duration_s ?? 0}s
              </div>
            </div>

            <div className="automotive-card rounded-2xl p-3.5">
              <div className="flex items-center gap-2 text-xs text-[#94A9BD] mb-1">
                <Compass className="w-3.5 h-3.5 text-[#56C8FF]" />
                Head Position
              </div>
              <div className="text-base font-semibold text-white">
                {tel.head_position || "—"}
              </div>
              <div className="text-[11px] text-[#94A9BD] font-mono mt-0.5">
                Pitch {tel.pitch ?? 0}° • Yaw {tel.yaw ?? 0}°
              </div>
            </div>

            <div className="automotive-card rounded-2xl p-3.5">
              <div className="flex items-center gap-2 text-xs text-[#94A9BD] mb-1">
                <Smartphone className="w-3.5 h-3.5 text-amber-400" />
                Phone Usage
              </div>
              <div
                className={`text-base font-semibold ${
                  tel.phone_detected ? "text-red-400" : "text-emerald-400"
                }`}
              >
                {tel.phone_detected ? "DETECTED" : "CLEAR"}
              </div>
              <div className="text-[11px] text-[#94A9BD] font-mono mt-0.5">
                {tel.phone_detected
                  ? `Conf ${(tel.phone_confidence * 100).toFixed(0)}%`
                  : "YOLOv8n COCO-67"}
              </div>
            </div>
          </div>

          {/* Live Session Alert Stream */}
          <div className="automotive-card rounded-2xl p-4">
            <div className="flex items-center justify-between mb-2.5">
              <span className="text-xs uppercase tracking-wider text-[#94A9BD] font-semibold">
                Session Alerts
              </span>
              <Video className="w-3.5 h-3.5 text-[#56C8FF]" />
            </div>
            {recentAlerts.length === 0 ? (
              <div className="text-xs text-[#94A9BD] py-3">
                No alerts triggered in this session yet.
              </div>
            ) : (
              <div className="space-y-2 max-h-40 overflow-y-auto pr-1">
                {recentAlerts.map((a, idx) => (
                  <div
                    key={`${a.id || idx}-${a.timestamp}`}
                    className={`p-2.5 rounded-xl border text-xs ${
                      a.severity === "CRITICAL"
                        ? "bg-red-500/10 border-red-500/35 text-red-200"
                        : "bg-amber-500/10 border-amber-500/35 text-amber-200"
                    }`}
                  >
                    <div className="flex items-center justify-between font-semibold">
                      <span className="flex items-center gap-1.5">
                        <AlertTriangle className="w-3.5 h-3.5" />
                        {a.event_name}
                      </span>
                      <span className="font-mono text-[10px] opacity-80">
                        {new Date(a.timestamp).toLocaleTimeString()}
                      </span>
                    </div>
                    <div className="opacity-85 mt-0.5">{a.recommended_action}</div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
