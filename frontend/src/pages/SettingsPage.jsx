import React, { useEffect, useState } from "react";
import {
  Camera,
  Sliders,
  Volume2,
  Smartphone,
  Shield,
  Server,
  Info,
  Check,
} from "lucide-react";
import { api, getBackendBaseUrl, setBackendBaseUrl } from "../services/api";

function IOSToggle({ checked, onChange, label }) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      aria-label={label}
      onClick={() => onChange(!checked)}
      className={`relative inline-flex h-6 w-11 shrink-0 cursor-pointer rounded-full border-2 border-transparent transition-colors duration-200 ease-in-out focus:outline-none ${
        checked ? "bg-[#2878E8]" : "bg-[#D5DDE7]"
      }`}
    >
      <span
        className={`pointer-events-none inline-block h-5 w-5 transform rounded-full bg-white shadow-sm ring-0 transition duration-200 ease-in-out ${
          checked ? "translate-x-5" : "translate-x-0"
        }`}
      />
    </button>
  );
}

function SliderRow({ label, value, displayValue, min, max, step, onChange }) {
  const pct = Math.max(0, Math.min(100, ((value - min) / (max - min)) * 100));
  return (
    <div className="py-3.5 first:pt-0 last:pb-0">
      <div className="flex items-center justify-between mb-2.5">
        <span className="text-[13px] font-medium text-[#172033]">{label}</span>
        <span className="text-[13px] font-semibold text-[#2878E8] tabular-nums bg-[#EAF2FF] px-2 py-0.5 rounded-md">
          {displayValue}
        </span>
      </div>
      <input
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(e) => onChange(parseFloat(e.target.value))}
        className="ios-slider w-full"
        style={{
          background: `linear-gradient(to right, #2878E8 0%, #2878E8 ${pct}%, #E8EDF3 ${pct}%, #E8EDF3 100%)`,
        }}
      />
    </div>
  );
}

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
      .catch(() => { });

    if (navigator.mediaDevices?.enumerateDevices) {
      navigator.mediaDevices
        .enumerateDevices()
        .then((list) => setDevices(list.filter((d) => d.kind === "videoinput")))
        .catch(() => { });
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
    <div className="space-y-6 max-w-2xl">
      {/* Page Title & Primary Save Action */}
      <div className="flex items-center justify-between gap-3">
        <div>
          <h1 className="text-[22px] sm:text-[26px] font-semibold tracking-tight text-[#172033]">
            Settings
          </h1>
          <p className="text-[13px] text-[#8490A2]">
            Detection calibration, alert controls, connection, and privacy preferences.
          </p>
        </div>

        <button
          onClick={handleSave}
          className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#2878E8] hover:bg-[#1F68CF] text-white text-[13px] font-semibold transition-colors shadow-sm shrink-0"
        >
          {savedBanner ? <Check className="w-4 h-4" /> : null}
          {savedBanner ? "Saved" : "Save Changes"}
        </button>
      </div>

      {/* 1. Camera Selection */}
      <div className="space-y-2">
        <div className="px-1 text-[11px] font-semibold uppercase tracking-wider text-[#8490A2]">
          Camera Input
        </div>
        <section className="ios-card rounded-xl p-4 sm:p-5 space-y-3">
          <div className="flex items-center gap-2.5 text-[14px] font-semibold text-[#172033]">
            <div className="p-1.5 rounded-lg bg-[#EAF2FF] text-[#2878E8]">
              <Camera className="w-4 h-4" />
            </div>
            Camera Source
          </div>
          <select
            value={selectedCamera}
            onChange={(e) => setSelectedCamera(e.target.value)}
            className="w-full rounded-lg bg-[#F5F7FA] border border-[#E8EDF3] px-3 py-2.5 text-[13px] text-[#172033] font-medium focus:outline-none focus:border-[#2878E8]"
          >
            <option value="">Default Front-Facing Camera (facingMode: user)</option>
            {devices.map((d, i) => (
              <option key={d.deviceId || i} value={d.deviceId}>
                {d.label || `Camera ${i + 1}`}
              </option>
            ))}
          </select>
          <p className="text-[12px] text-[#8490A2]">
            Browser camera access requires HTTPS (or localhost). Real-time AI inference requires an
            active FastAPI backend connection.
          </p>
        </section>
      </div>

      {/* 2. Detection Threshold Sliders */}
      <div className="space-y-2">
        <div className="px-1 text-[11px] font-semibold uppercase tracking-wider text-[#8490A2]">
          Detection Thresholds
        </div>
        <section className="ios-card rounded-xl p-4 sm:p-5">
          <div className="flex items-center gap-2.5 text-[14px] font-semibold text-[#172033] mb-3">
            <div className="p-1.5 rounded-lg bg-[#EAF2FF] text-[#2878E8]">
              <Sliders className="w-4 h-4" />
            </div>
            Sensitivity Calibration
          </div>

          <div className="divide-y divide-[#E8EDF3]">
            <SliderRow
              label="Eye Aspect Ratio (EAR) Threshold"
              value={settings.ear_threshold}
              displayValue={settings.ear_threshold.toFixed(3)}
              min={0.16}
              max={0.30}
              step={0.005}
              onChange={(val) => setSettings({ ...settings, ear_threshold: val })}
            />
            <SliderRow
              label="Prolonged Eye Closure Duration"
              value={settings.ear_close_seconds}
              displayValue={`${settings.ear_close_seconds.toFixed(1)}s`}
              min={0.4}
              max={2.5}
              step={0.1}
              onChange={(val) => setSettings({ ...settings, ear_close_seconds: val })}
            />
            <SliderRow
              label="Head Yaw Distraction Threshold"
              value={settings.yaw_threshold_deg}
              displayValue={`${settings.yaw_threshold_deg.toFixed(0)}°`}
              min={12}
              max={45}
              step={1}
              onChange={(val) => setSettings({ ...settings, yaw_threshold_deg: val })}
            />
            <SliderRow
              label="Phone Confidence Threshold"
              value={settings.phone_confidence_threshold}
              displayValue={settings.phone_confidence_threshold.toFixed(2)}
              min={0.20}
              max={0.75}
              step={0.05}
              onChange={(val) => setSettings({ ...settings, phone_confidence_threshold: val })}
            />
          </div>
        </section>
      </div>

      {/* 3. Audio Warnings & YOLOv8 Phone Detection Switches */}
      <div className="space-y-2">
        <div className="px-1 text-[11px] font-semibold uppercase tracking-wider text-[#8490A2]">
          Alerts &amp; Feature Controls
        </div>
        <section className="ios-card rounded-xl divide-y divide-[#E8EDF3] px-4 sm:px-5">
          <div className="py-3.5 flex items-center justify-between gap-4">
            <div className="flex items-center gap-3 min-w-0">
              <div className="p-2 rounded-lg bg-[#EAF2FF] text-[#2878E8] shrink-0">
                <Volume2 className="w-4 h-4" />
              </div>
              <div>
                <div className="text-[14px] font-medium text-[#172033]">
                  Browser Speech &amp; Tone Warnings
                </div>
                <div className="text-[12px] text-[#8490A2]">
                  Audible voice alerts and chime for warning and critical events
                </div>
              </div>
            </div>
            <IOSToggle
              label="Browser Speech and Tone Warnings"
              checked={settings.audio_alerts_enabled}
              onChange={(val) => setSettings({ ...settings, audio_alerts_enabled: val })}
            />
          </div>

          <div className="py-3.5 flex items-center justify-between gap-4">
            <div className="flex items-center gap-3 min-w-0">
              <div className="p-2 rounded-lg bg-[#EAF2FF] text-[#2878E8] shrink-0">
                <Smartphone className="w-4 h-4" />
              </div>
              <div>
                <div className="text-[14px] font-medium text-[#172033]">
                  YOLOv8 Phone Detection
                </div>
                <div className="text-[12px] text-[#8490A2]">
                  Detect handheld mobile phone usage in cabin frames (COCO-67)
                </div>
              </div>
            </div>
            <IOSToggle
              label="YOLOv8 Phone Detection"
              checked={settings.phone_detection_enabled}
              onChange={(val) => setSettings({ ...settings, phone_detection_enabled: val })}
            />
          </div>
        </section>
      </div>

      {/* 4. Backend Connection Card */}
      <div className="space-y-2">
        <div className="px-1 text-[11px] font-semibold uppercase tracking-wider text-[#8490A2]">
          Inference Server
        </div>
        <section className="ios-card rounded-xl p-4 sm:p-5 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2.5 text-[14px] font-semibold text-[#172033]">
              <div className="p-1.5 rounded-lg bg-[#EAF2FF] text-[#2878E8]">
                <Server className="w-4 h-4" />
              </div>
              Backend Connection
            </div>
            <span
              className={`inline-flex items-center gap-1.5 text-[12px] font-semibold ${
                backendOnline ? "text-[#16A36A]" : "text-[#E5484D]"
              }`}
            >
              <span
                className={`w-2 h-2 rounded-full ${
                  backendOnline ? "bg-[#16A36A]" : "bg-[#E5484D]"
                }`}
              />
              {backendOnline ? "Connected" : "Unreachable"}
            </span>
          </div>

          <input
            type="text"
            value={backendUrl}
            onChange={(e) => setBackendUrl(e.target.value)}
            placeholder="Leave blank for same-origin / Vite proxy (e.g. https://your-backend)"
            className="w-full rounded-lg bg-[#F5F7FA] border border-[#E8EDF3] px-3.5 py-2.5 text-[13px] font-mono text-[#172033] placeholder:text-[#8490A2] focus:outline-none focus:border-[#2878E8]"
          />
        </section>
      </div>

      {/* 5. Privacy & Data Policy */}
      <div className="space-y-2">
        <div className="px-1 text-[11px] font-semibold uppercase tracking-wider text-[#8490A2]">
          Privacy &amp; System Info
        </div>
        <section className="ios-card rounded-xl p-4 sm:p-5 space-y-3.5">
          <div className="flex items-center gap-2.5 text-[14px] font-semibold text-[#172033]">
            <div className="p-1.5 rounded-lg bg-[#16A36A]/10 text-[#16A36A]">
              <Shield className="w-4 h-4" />
            </div>
            Privacy &amp; Data Policy
          </div>
          <p className="text-[13px] text-[#8490A2] leading-relaxed">
            DriveGuard AI processes camera frames in memory and does not record or store continuous
            raw video by default. Only structured detection timestamps, telemetry metrics, and
            alerts are saved in the local SQLite database.
          </p>
          <div className="pt-3 border-t border-[#E8EDF3] flex items-center gap-2.5 text-[12px] text-[#8490A2]">
            <Info className="w-4 h-4 text-[#2878E8] shrink-0" />
            <span>
              <strong className="text-[#172033]">DRIVEGUARD AI</strong> — Intelligent Driver
              Detection System • Driver Monitoring System (DMS)
            </span>
          </div>
        </section>
      </div>
    </div>
  );
}
