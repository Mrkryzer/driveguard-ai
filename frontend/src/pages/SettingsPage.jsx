import React, { useEffect, useState } from "react";
import { Settings, Camera, Volume2, Shield, Server, Info, Save, Check } from "lucide-react";
import { api, getBackendBaseUrl, setBackendBaseUrl } from "../services/api";

export function SettingsPage({ backendOnline, onRefreshHealth }) {
  const [devices, setDevices] = useState([]);
  const [selectedCamera, setSelectedCamera] = useState(() => {
    try {
      return localStorage.getItem("driveguard_camera_id") || "";
    } catch {
      return "";
    }
  });
  const [backendUrl, setBackendUrl] = useState(() => getBackendBaseUrl());
  const [settings, setSettings] = useState({
    ear_threshold: 0.235,
    ear_close_seconds: 0.9,
    mar_threshold: 0.58,
    yawn_seconds: 0.9,
    yaw_threshold_deg: 24.0,
    phone_detection_enabled: true,
    phone_confidence_threshold: 0.35,
    audio_alerts_enabled: true,
    save_snapshots_on_critical: false,
  });
  const [savedBanner, setSavedBanner] = useState(false);

  useEffect(() => {
    api
      .getSettings()
      .then((res) => {
        if (res?.settings) setSettings((prev) => ({ ...prev, ...res.settings }));
      })
      .catch(() => {});

    if (navigator.mediaDevices?.enumerateDevices) {
      navigator.mediaDevices
        .enumerateDevices()
        .then((list) => setDevices(list.filter((d) => d.kind === "videoinput")))
        .catch(() => {});
    }
  }, []);

  const handleSave = async () => {
    setBackendBaseUrl(backendUrl);
    try {
      localStorage.setItem("driveguard_camera_id", selectedCamera);
      localStorage.setItem("driveguard_audio", String(settings.audio_alerts_enabled));
    } catch {
      // ignore
    }
    try {
      await api.updateSettings(settings);
    } catch {
      // ignore offline
    }
    if (onRefreshHealth) onRefreshHealth();
    setSavedBanner(true);
    setTimeout(() => setSavedBanner(false), 2500);
  };

  return (
    <div className="space-y-5 max-w-3xl">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl sm:text-2xl font-semibold text-white">Settings</h1>
          <p className="text-sm text-[#94A9BD]">
            Camera preferences, AI threshold calibration, audio alerts, and privacy controls.
          </p>
        </div>

        <button
          onClick={handleSave}
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-[#2498F5] hover:bg-[#35A3FB] text-white text-sm font-semibold"
        >
          {savedBanner ? <Check className="w-4 h-4" /> : <Save className="w-4 h-4" />}
          {savedBanner ? "Saved" : "Save Settings"}
        </button>
      </div>

      {/* Camera Selection */}
      <section className="automotive-card rounded-2xl p-5 space-y-3">
        <div className="flex items-center gap-2 text-sm font-semibold text-white">
          <Camera className="w-4 h-4 text-[#56C8FF]" />
          Camera Selection &amp; HTTPS Notice
        </div>
        <select
          value={selectedCamera}
          onChange={(e) => setSelectedCamera(e.target.value)}
          className="w-full rounded-xl bg-[#07111F] border border-[#1C324B] px-3.5 py-2.5 text-sm text-white"
        >
          <option value="">Default Front-Facing Camera (facingMode: user)</option>
          {devices.map((d, i) => (
            <option key={d.deviceId || i} value={d.deviceId}>
              {d.label || `Camera ${i + 1}`}
            </option>
          ))}
        </select>
        <p className="text-xs text-[#94A9BD]">
          Mobile browsers require HTTPS (or localhost) for camera access via getUserMedia. AI inference
          requires an active FastAPI backend connection.
        </p>
      </section>

      {/* AI Thresholds & Audio Preferences */}
      <section className="automotive-card rounded-2xl p-5 space-y-4">
        <div className="flex items-center gap-2 text-sm font-semibold text-white">
          <Settings className="w-4 h-4 text-[#2498F5]" />
          Monitoring Preferences &amp; Thresholds
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <label className="block text-xs text-[#94A9BD] space-y-1">
            <span>EAR Closure Threshold ({settings.ear_threshold})</span>
            <input
              type="range"
              min="0.16"
              max="0.30"
              step="0.005"
              value={settings.ear_threshold}
              onChange={(e) =>
                setSettings({ ...settings, ear_threshold: parseFloat(e.target.value) })
              }
              className="w-full accent-[#2498F5]"
            />
          </label>

          <label className="block text-xs text-[#94A9BD] space-y-1">
            <span>Prolonged Closure Duration ({settings.ear_close_seconds}s)</span>
            <input
              type="range"
              min="0.4"
              max="2.5"
              step="0.1"
              value={settings.ear_close_seconds}
              onChange={(e) =>
                setSettings({ ...settings, ear_close_seconds: parseFloat(e.target.value) })
              }
              className="w-full accent-[#2498F5]"
            />
          </label>

          <label className="block text-xs text-[#94A9BD] space-y-1">
            <span>Head Yaw Distraction Threshold ({settings.yaw_threshold_deg}°)</span>
            <input
              type="range"
              min="12"
              max="45"
              step="1"
              value={settings.yaw_threshold_deg}
              onChange={(e) =>
                setSettings({ ...settings, yaw_threshold_deg: parseFloat(e.target.value) })
              }
              className="w-full accent-[#2498F5]"
            />
          </label>

          <label className="block text-xs text-[#94A9BD] space-y-1">
            <span>Phone Confidence Threshold ({settings.phone_confidence_threshold})</span>
            <input
              type="range"
              min="0.20"
              max="0.75"
              step="0.05"
              value={settings.phone_confidence_threshold}
              onChange={(e) =>
                setSettings({ ...settings, phone_confidence_threshold: parseFloat(e.target.value) })
              }
              className="w-full accent-[#2498F5]"
            />
          </label>
        </div>

        <div className="flex flex-col sm:flex-row gap-4 pt-2">
          <label className="flex items-center gap-2.5 text-sm text-white cursor-pointer">
            <input
              type="checkbox"
              checked={settings.audio_alerts_enabled}
              onChange={(e) =>
                setSettings({ ...settings, audio_alerts_enabled: e.target.checked })
              }
              className="w-4 h-4 accent-[#2498F5]"
            />
            <Volume2 className="w-4 h-4 text-[#56C8FF]" />
            Browser Speech &amp; Tone Warnings
          </label>

          <label className="flex items-center gap-2.5 text-sm text-white cursor-pointer">
            <input
              type="checkbox"
              checked={settings.phone_detection_enabled}
              onChange={(e) =>
                setSettings({ ...settings, phone_detection_enabled: e.target.checked })
              }
              className="w-4 h-4 accent-[#2498F5]"
            />
            YOLOv8n Phone Detection
          </label>
        </div>
      </section>

      {/* Connection Status */}
      <section className="automotive-card rounded-2xl p-5 space-y-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2 text-sm font-semibold text-white">
            <Server className="w-4 h-4 text-[#56C8FF]" />
            Backend Connection
          </div>
          <span
            className={`text-xs font-medium ${
              backendOnline ? "text-emerald-400" : "text-red-400"
            }`}
          >
            {backendOnline ? "Connected" : "Unreachable"}
          </span>
        </div>
        <input
          type="text"
          value={backendUrl}
          onChange={(e) => setBackendUrl(e.target.value)}
          placeholder="Leave blank for same-origin / Vite proxy (e.g. http://192.168.1.10:8000)"
          className="w-full rounded-xl bg-[#07111F] border border-[#1C324B] px-3.5 py-2.5 text-sm font-mono text-white"
        />
      </section>

      {/* Privacy & About */}
      <section className="automotive-card rounded-2xl p-5 space-y-3">
        <div className="flex items-center gap-2 text-sm font-semibold text-white">
          <Shield className="w-4 h-4 text-emerald-400" />
          Privacy &amp; Data Policy
        </div>
        <p className="text-xs sm:text-sm text-[#94A9BD]">
          DriveGuard AI processes camera frames in memory and does NOT record or store continuous
          raw video by default. Only structured detection timestamps, telemetry metrics, and
          alerts are stored in the local SQLite database.
        </p>
        <div className="pt-2 border-t border-[#1C324B] flex items-center gap-2 text-xs text-[#94A9BD]">
          <Info className="w-4 h-4 text-[#2498F5]" />
          <span>DriveGuard AI v2.0 • Every Journey. Safer. • Phase 3 Prototype</span>
        </div>
      </section>
    </div>
  );
}
