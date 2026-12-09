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
    badge: "bg-[#16A36A]/10 text-[#16A36A] border-[#16A36A]/25",
    cardBorder: "border-[#E8EDF3]",
    label: "NORMAL",
  },
  WARNING: {
    badge: "bg-[#E9A23B]/15 text-[#B87414] border-[#E9A23B]/35",
    cardBorder: "border-[#E9A23B]/60",
    label: "WARNING",
  },
  CRITICAL: {
    badge: "bg-[#E5484D]/12 text-[#E5484D] border-[#E5484D]/35",
    cardBorder: "border-[#E5484D]/70",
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
        "Camera access requires HTTPS or localhost. On Android over LAN, serve over HTTPS or select Demo Video."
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
      status === "CRITICAL" ? "#E5484D" : status === "WARNING" ? "#E9A23B" : "#2878E8";

    // Face bounding box
    if (tel.face_detected && tel.face_bbox) {
      const [x1, y1, x2, y2] = tel.face_bbox;
      const rx = x1 * sx;
      const ry = y1 * sy;
      const rw = (x2 - x1) * sx;
      const rh = (y2 - y1) * sy;

      ctx.strokeStyle = strokeMain;
      ctx.lineWidth = 2;
      ctx.strokeRect(rx, ry, rw, rh);

      ctx.fillStyle = "rgba(255, 255, 255, 0.92)";
      ctx.fillRect(rx, Math.max(0, ry - 22), 146, 20);
      ctx.fillStyle = "#172033";
      ctx.font = "600 11px -apple-system, BlinkMacSystemFont, sans-serif";
      ctx.fillText(
        `EAR ${tel.ear ?? "—"} • ${tel.eye_status}`,
        rx + 6,
        Math.max(13, ry - 8)
      );
    }

    // Eye landmarks
    const eyeColor = tel.eye_status === "CLOSED" ? "#E5484D" : "#16A36A";
    ctx.fillStyle = eyeColor;
    [...(tel.left_eye_points || []), ...(tel.right_eye_points || [])].forEach(([px, py]) => {
      ctx.beginPath();
      ctx.arc(px * sx, py * sy, 2.2, 0, Math.PI * 2);
      ctx.fill();
    });

    // Mouth landmarks
    ctx.fillStyle = "#2878E8";
    (tel.mouth_points || []).forEach(([px, py]) => {
      ctx.beginPath();
      ctx.arc(px * sx, py * sy, 2.2, 0, Math.PI * 2);
      ctx.fill();
    });

    // Head pose orientation vector
    if (tel.nose_point && tel.nose_endpoint) {
      ctx.strokeStyle = tel.head_position === "FORWARD" ? "#2878E8" : "#E9A23B";
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(tel.nose_point[0] * sx, tel.nose_point[1] * sy);
      ctx.lineTo(tel.nose_endpoint[0] * sx, tel.nose_endpoint[1] * sy);
      ctx.stroke();
    }

    // Phone bounding box
    (tel.phone_boxes || []).forEach(([x1, y1, x2, y2]) => {
      const rx = x1 * sx;
      const ry = y1 * sy;
      ctx.strokeStyle = "#E5484D";
      ctx.lineWidth = 2.5;
      ctx.strokeRect(rx, ry, (x2 - x1) * sx, (y2 - y1) * sy);
      ctx.fillStyle = "#E5484D";
      ctx.fillRect(rx, Math.max(0, ry - 20), 116, 20);
      ctx.fillStyle = "#FFFFFF";
      ctx.font = "600 11px -apple-system, BlinkMacSystemFont, sans-serif";
      ctx.fillText(
        `PHONE ${(tel.phone_confidence * 100).toFixed(0)}%`,
        rx + 6,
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
      // backend auto-creates session if needed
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
          <h1 className="text-xl sm:text-2xl font-semibold tracking-tight text-[#172033]">
            Live Driver Monitoring
          </h1>
          <p className="text-xs sm:text-sm text-[#8490A2]">
            Real-time DMS camera stream •{" "}
            <span className="font-mono font-medium text-[#2878E8]">
              {sessionId || "READY TO START"}
            </span>
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {!monitoring ? (
            <button
              onClick={startMonitoring}
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg bg-[#2878E8] hover:bg-[#1F68CF] text-white text-sm font-semibold transition-colors duration-150 shadow-sm"
            >
              <Play className="w-4 h-4 fill-current" />
              Start Monitoring
            </button>
          ) : (
            <>
              <button
                onClick={() => setPaused((p) => !p)}
                className="inline-flex items-center gap-2 px-3.5 py-2.5 rounded-lg bg-white border border-[#E8EDF3] hover:bg-[#F5F7FA] text-[#172033] text-sm font-medium transition-colors"
              >
                {paused ? <Play className="w-4 h-4" /> : <Pause className="w-4 h-4" />}
                {paused ? "Resume" : "Pause"}
              </button>
              <button
                onClick={stopMonitoring}
                className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg bg-[#E5484D] hover:bg-[#CC3B40] text-white text-sm font-semibold transition-colors"
              >
                <Square className="w-4 h-4 fill-current" />
                Stop
              </button>
            </>
          )}

          <button
            onClick={demoMode ? startFrontCamera : startDemoVideo}
            className="px-3.5 py-2.5 rounded-lg bg-white border border-[#E8EDF3] hover:bg-[#F5F7FA] text-xs font-medium text-[#172033] transition-colors"
            title="Switch between Live Camera and Demo Video"
          >
            {demoMode ? "Use Live Camera" : "Demo Video"}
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
            className={`p-2.5 rounded-lg border transition-colors ${
              audioEnabled
                ? "bg-[#EAF2FF] border-[#2878E8]/25 text-[#2878E8]"
                : "bg-white border-[#E8EDF3] text-[#8490A2]"
            }`}
            title={audioEnabled ? "Audio warnings enabled" : "Audio warnings muted"}
          >
            {audioEnabled ? <Volume2 className="w-4 h-4" /> : <VolumeX className="w-4 h-4" />}
          </button>
        </div>
      </div>

      {/* Camera Feed & Telemetry Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Camera Preview Container */}
        <div className={`lg:col-span-7 ios-card rounded-xl p-3 border ${theme.cardBorder}`}>
          <div className="relative w-full aspect-[4/3] rounded-lg overflow-hidden bg-[#172033] border border-[#E8EDF3]">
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

            {/* Top Overlay Status Bar */}
            <div className="absolute top-3 left-3 right-3 flex items-center justify-between gap-2 pointer-events-none">
              <div className="flex items-center gap-2 px-3 py-1.5 rounded-md bg-white/95 border border-[#E8EDF3] text-xs shadow-sm">
                {wsConnected ? (
                  <>
                    <Wifi className="w-3.5 h-3.5 text-[#16A36A]" />
                    <span className="font-mono font-medium text-[#172033] tabular-nums">
                      {metrics.fps ?? 0} FPS • {metrics.inference_ms ?? 0} ms
                    </span>
                  </>
                ) : (
                  <>
                    <WifiOff className="w-3.5 h-3.5 text-[#8490A2]" />
                    <span className="font-medium text-[#8490A2]">
                      {monitoring ? "Connecting WS..." : "Preview Mode"}
                    </span>
                  </>
                )}
              </div>

              <span
                className={`px-2.5 py-1 rounded-md text-xs font-semibold border bg-white/95 shadow-sm ${theme.badge}`}
              >
                {paused ? "PAUSED" : theme.label}
              </span>
            </div>

            {/* Camera Error Fallback */}
            {cameraError && (
              <div className="absolute inset-0 bg-[#F5F7FA] flex flex-col items-center justify-center p-6 text-center gap-3">
                <div className="p-3 rounded-xl bg-white border border-[#E8EDF3]">
                  <Camera className="w-8 h-8 text-[#E9A23B]" />
                </div>
                <p className="text-sm text-[#172033] font-medium max-w-md">{cameraError}</p>
                <div className="flex flex-wrap items-center justify-center gap-2.5">
                  <button
                    onClick={startFrontCamera}
                    className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-[#2878E8] text-white text-xs font-semibold"
                  >
                    <RotateCcw className="w-3.5 h-3.5" /> Retry Camera Permission
                  </button>
                  <button
                    onClick={startDemoVideo}
                    className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-white border border-[#E8EDF3] text-[#2878E8] text-xs font-semibold"
                  >
                    <Video className="w-3.5 h-3.5" /> Use Demo Video
                  </button>
                </div>
              </div>
            )}
          </div>

          <div className="mt-2.5 px-1 flex flex-wrap items-center justify-between text-xs text-[#8490A2] gap-2">
            <span>
              Source:{" "}
              <strong className="text-[#172033] font-medium">
                {demoMode ? "Cabin Demo Video" : cameraReady ? "Front Camera" : "Unavailable"}
              </strong>
            </span>
            <span>
              Detection Confidence:{" "}
              <strong className="text-[#172033] font-mono tabular-nums">
                {topDetConf != null ? `${Math.round(topDetConf * 100)}%` : "—"}
              </strong>
            </span>
          </div>
        </div>

        {/* Driver Telemetry Cards */}
        <div className="lg:col-span-5 space-y-3.5">
          {/* Risk Score Card */}
          <div className="ios-card rounded-xl p-4">
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs font-semibold text-[#8490A2] uppercase tracking-wider">
                Prototype Risk Indicator
              </span>
              <span className="text-lg font-semibold text-[#172033] tabular-nums">
                {risk.score ?? 0} / 100
              </span>
            </div>
            <div className="w-full h-2 rounded-full bg-[#F5F7FA] overflow-hidden border border-[#E8EDF3]">
              <div
                className={`h-full transition-all duration-300 ${
                  driverStatus === "CRITICAL"
                    ? "bg-[#E5484D]"
                    : driverStatus === "WARNING"
                    ? "bg-[#E9A23B]"
                    : "bg-[#2878E8]"
                }`}
                style={{ width: `${Math.min(100, risk.score ?? 0)}%` }}
              />
            </div>
            <p className="text-[11px] text-[#8490A2] mt-2">
              Heuristic DMS indicator (not a clinical or medical prediction).
            </p>
          </div>

          {/* 4 Metric Subcards */}
          <div className="grid grid-cols-2 gap-3">
            <div className="ios-card rounded-xl p-3.5">
              <div className="flex items-center gap-1.5 text-xs text-[#8490A2] font-medium mb-1">
                <Eye className="w-3.5 h-3.5 text-[#2878E8]" />
                Eye Status
              </div>
              <div className="text-base font-semibold text-[#172033]">
                {tel.eye_status || "READY"}
              </div>
              <div className="text-[11px] text-[#8490A2] tabular-nums mt-0.5">
                EAR: {tel.ear ?? "—"} • PERCLOS: {tel.perclos_pct ?? 0}%
              </div>
            </div>

            <div className="ios-card rounded-xl p-3.5">
              <div className="flex items-center gap-1.5 text-xs text-[#8490A2] font-medium mb-1">
                <Activity className="w-3.5 h-3.5 text-[#2878E8]" />
                Drowsiness
              </div>
              <div className="text-base font-semibold text-[#172033] truncate">
                {tel.drowsiness_status || "STANDBY"}
              </div>
              <div className="text-[11px] text-[#8490A2] tabular-nums mt-0.5">
                MAR: {tel.mar ?? "—"} • Shut: {tel.closed_duration_s ?? 0}s
              </div>
            </div>

            <div className="ios-card rounded-xl p-3.5">
              <div className="flex items-center gap-1.5 text-xs text-[#8490A2] font-medium mb-1">
                <Compass className="w-3.5 h-3.5 text-[#2878E8]" />
                Head Position
              </div>
              <div className="text-base font-semibold text-[#172033]">
                {tel.head_position || "—"}
              </div>
              <div className="text-[11px] text-[#8490A2] tabular-nums mt-0.5">
                Pitch {tel.pitch ?? 0}° • Yaw {tel.yaw ?? 0}°
              </div>
            </div>

            <div className="ios-card rounded-xl p-3.5">
              <div className="flex items-center gap-1.5 text-xs text-[#8490A2] font-medium mb-1">
                <Smartphone className="w-3.5 h-3.5 text-[#E9A23B]" />
                Phone Usage
              </div>
              <div
                className={`text-base font-semibold ${
                  tel.phone_detected ? "text-[#E5484D]" : "text-[#16A36A]"
                }`}
              >
                {tel.phone_detected ? "DETECTED" : "CLEAR"}
              </div>
              <div className="text-[11px] text-[#8490A2] tabular-nums mt-0.5">
                {tel.phone_detected
                  ? `Conf ${(tel.phone_confidence * 100).toFixed(0)}%`
                  : "YOLOv8n COCO-67"}
              </div>
            </div>
          </div>

          {/* Live Session Alerts */}
          <div className="ios-card rounded-xl p-4">
            <div className="flex items-center justify-between mb-2.5">
              <span className="text-xs font-semibold text-[#8490A2] uppercase tracking-wider">
                Session Alerts
              </span>
              <Video className="w-3.5 h-3.5 text-[#2878E8]" />
            </div>
            {recentAlerts.length === 0 ? (
              <div className="text-xs text-[#8490A2] py-2">
                No alerts triggered in this session yet.
              </div>
            ) : (
              <div className="space-y-2 max-h-40 overflow-y-auto pr-1">
                {recentAlerts.map((a, idx) => (
                  <div
                    key={`${a.id || idx}-${a.timestamp}`}
                    className={`p-2.5 rounded-lg border text-xs ${
                      a.severity === "CRITICAL"
                        ? "bg-[#E5484D]/8 border-[#E5484D]/25 text-[#172033]"
                        : "bg-[#E9A23B]/10 border-[#E9A23B]/30 text-[#172033]"
                    }`}
                  >
                    <div className="flex items-center justify-between font-semibold">
                      <span className="flex items-center gap-1.5">
                        <AlertTriangle
                          className={`w-3.5 h-3.5 ${
                            a.severity === "CRITICAL" ? "text-[#E5484D]" : "text-[#E9A23B]"
                          }`}
                        />
                        {a.event_name}
                      </span>
                      <span className="text-[10px] text-[#8490A2] tabular-nums">
                        {new Date(a.timestamp).toLocaleTimeString()}
                      </span>
                    </div>
                    <div className="text-[#8490A2] mt-0.5">{a.recommended_action}</div>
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
