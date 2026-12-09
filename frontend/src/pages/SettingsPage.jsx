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
      <div className="flex items-center justify-between gap-3">
        <div>
          <h1 className="text-xl sm:text-2xl font-semibold tracking-tight text-[#172033]">
            Settings
          </h1>
          <p className="text-sm text-[#8490A2]">
            Camera preferences, DMS thresholds, audio warnings, and privacy settings.
          </p>
        </div>

        <button
          onClick={handleSave}
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg bg-[#2878E8] hover:bg-[#1F68CF] text-white text-sm font-semibold transition-colors shadow-sm shrink-0"
        >
          {savedBanner ? <Check className="w-4 h-4" /> : <Save className="w-4 h-4" />}
          {savedBanner ? "Saved" : "Save Settings"}
        </button>
      </div>

      {/* Camera Selection */}
      <section className="ios-card rounded-xl p-5 space-y-3">
        <div className="flex items-center gap-2 text-sm font-semibold text-[#172033]">
          <Camera className="w-4 h-4 text-[#2878E8]" />
          Camera Selection
        </div>
        <select
          value={selectedCamera}
          onChange={(e) => setSelectedCamera(e.target.value)}
          className="w-full rounded-lg bg-[#F5F7FA] border border-[#E8EDF3] px-3.5 py-2.5 text-sm text-[#172033] focus:outline-none focus:border-[#2878E8]"
        >
          <option value="">Default Front-Facing Camera (facingMode: user)</option>
          {devices.map((d, i) => (
            <option key={d.deviceId || i} value={d.deviceId}>
              {d.label || `Camera ${i + 1}`}
            </option>
          ))}
        </select>
        <p className="text-xs text-[#8490A2]">
          Browser camera access requires HTTPS (or localhost). AI inference requires an active FastAPI
          backend connection.
        </p>
      </section>

      {/* Monitoring Thresholds */}
      <section className="ios-card rounded-xl p-5 space-y-4">
        <div className="flex items-center gap-2 text-sm font-semibold text-[#172033]">
          <Settings className="w-4 h-4 text-[#2878E8]" />
          Driver Monitoring Thresholds
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <label className="block text-xs text-[#8490A2] font-medium space-y-1.5">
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
              className="w-full accent-[#2878E8]"
            />
          </label>

          <label className="block text-xs text-[#8490A2] font-medium space-y-1.5">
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
              className="w-full accent-[#2878E8]"
            />
          </label>

          <label className="block text-xs text-[#8490A2] font-medium space-y-1.5">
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
              className="w-full accent-[#2878E8]"
            />
          </label>

          <label className="block text-xs text-[#8490A2] font-medium space-y-1.5">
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
              className="w-full accent-[#2878E8]"
            />
          </label>
        </div>

        <div className="flex flex-col sm:flex-row gap-4 pt-2 border-t border-[#E8EDF3]">
          <label className="flex items-center gap-2.5 text-sm text-[#172033] font-medium cursor-pointer">
            <input
              type="checkbox"
              checked={settings.audio_alerts_enabled}
              onChange={(e) =>
                setSettings({ ...settings, audio_alerts_enabled: e.target.checked })
              }
              className="w-4 h-4 accent-[#2878E8] rounded"
            />
            <Volume2 className="w-4 h-4 text-[#2878E8]" />
            Browser Speech &amp; Tone Warnings
          </label>

          <label className="flex items-center gap-2.5 text-sm text-[#172033] font-medium cursor-pointer">
            <input
              type="checkbox"
              checked={settings.phone_detection_enabled}
              onChange={(e) =>
                setSettings({ ...settings, phone_detection_enabled: e.target.checked })
              }
              className="w-4 h-4 accent-[#2878E8] rounded"
            />
            YOLOv8n Phone Detection
          </label>
        </div>
      </section>

      {/* Backend Connection */}
      <section className="ios-card rounded-xl p-5 space-y-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2 text-sm font-semibold text-[#172033]">
            <Server className="w-4 h-4 text-[#2878E8]" />
            Backend Connection
          </div>
          <span
            className={`text-xs font-semibold ${
              backendOnline ? "text-[#16A36A]" : "text-[#E5484D]"
            }`}
          >
            {backendOnline ? "Connected" : "Unreachable"}
          </span>
        </div>
        <input
          type="text"
          value={backendUrl}
          onChange={(e) => setBackendUrl(e.target.value)}
          placeholder="Leave blank for same-origin / Vite proxy (e.g. https://your-backend-url)"
          className="w-full rounded-lg bg-[#F5F7FA] border border-[#E8EDF3] px-3.5 py-2.5 text-sm font-mono text-[#172033] focus:outline-none focus:border-[#2878E8]"
        />
      </section>

      {/* Privacy & About */}
      <section className="ios-card rounded-xl p-5 space-y-3">
        <div className="flex items-center gap-2 text-sm font-semibold text-[#172033]">
          <Shield className="w-4 h-4 text-[#16A36A]" />
          Privacy &amp; About DriveGuard AI
        </div>
        <p className="text-xs sm:text-sm text-[#8490A2] leading-relaxed">
          DriveGuard AI is an AI-powered Driver Monitoring System (DMS) that uses computer vision to
          detect driver presence, drowsiness, eye closure, yawning, distraction and other observable
          driver behaviours, providing real-time safety alerts. Camera frames are processed in memory
          and continuous raw video is not stored by default.
        </p>
        <div className="pt-2 border-t border-[#E8EDF3] flex items-center gap-2 text-xs text-[#8490A2]">
          <Info className="w-4 h-4 text-[#2878E8]" />
          <span>DRIVEGUARD AI — Intelligent Driver Detection System • Driver Monitoring System (DMS)</span>
        </div>
      </section>
    </div>
  );
}
