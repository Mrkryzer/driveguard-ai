import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Play,
  ShieldCheck,
  AlertTriangle,
  Activity,
  Clock,
  Cpu,
  ChevronRight,
  Bell,
} from "lucide-react";
import { api } from "../services/api";

function StatusBadge({ status }) {
  const s = (status || "NORMAL").toUpperCase();
  const styles =
    s === "CRITICAL"
      ? "bg-red-500/15 text-red-400 border-red-500/30"
      : s === "WARNING"
      ? "bg-amber-500/15 text-amber-400 border-amber-500/30"
      : "bg-emerald-500/15 text-emerald-400 border-emerald-500/30";
  return (
    <span className={`px-2.5 py-0.5 rounded-full text-[11px] font-semibold border ${styles}`}>
      {s}
    </span>
  );
}

export function HomeDashboard({ health, backendOnline }) {
  const navigate = useNavigate();
  const [summary, setSummary] = useState(null);
  const [alerts, setAlerts] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let mounted = true;
    async function load() {
      try {
        const [sumRes, alertRes] = await Promise.all([
          api.getAnalyticsSummary(),
          api.getAlerts(6),
        ]);
        if (mounted) {
          setSummary(sumRes);
          setAlerts(alertRes.alerts || []);
        }
      } catch {
        // handled via backendOnline banner
      } finally {
        if (mounted) setLoading(false);
      }
    }
    load();
    return () => {
      mounted = false;
    };
  }, [backendOnline]);

  const totalSessions = summary?.total_sessions ?? 0;
  const totalMinutes = summary
    ? (summary.total_duration_seconds / 60).toFixed(1)
    : "0.0";
  const totalEvents = summary?.total_events ?? 0;
  const meanFps = summary?.mean_fps ? summary.mean_fps.toFixed(1) : "—";
  const recentSessions = (summary?.session_history || []).slice(0, 4);
  const latestStatus = recentSessions[0]?.final_driver_status || "NORMAL";

  return (
    <div className="space-y-6">
      {/* Hero / Welcome Section */}
      <section className="automotive-card rounded-2xl p-6 sm:p-7 relative overflow-hidden">
        <div className="absolute -right-12 -top-12 w-56 h-56 rounded-full bg-[#2498F5]/10 blur-3xl pointer-events-none" />
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-5 relative">
          <div className="space-y-2 max-w-xl">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-[#2498F5]/10 border border-[#2498F5]/30 text-[#56C8FF] text-xs font-medium">
              <ShieldCheck className="w-3.5 h-3.5" />
              REAL-TIME DRIVER MONITORING SYSTEM
            </div>
            <h1 className="text-2xl sm:text-3xl font-semibold tracking-tight text-white">
              DriveGuard AI Cockpit
            </h1>
            <p className="text-sm text-[#94A9BD] leading-relaxed">
              Continuous driver fatigue, distraction, yawning, and mobile phone usage monitoring
              powered by your local MediaPipe &amp; YOLOv8 inference engine.
            </p>
          </div>

          <button
            onClick={() => navigate("/monitor")}
            className="inline-flex items-center justify-center gap-2.5 px-6 py-3.5 rounded-xl bg-gradient-to-r from-[#2498F5] to-[#1D7FD6] hover:from-[#36A4FF] hover:to-[#2498F5] text-white font-semibold text-sm shadow-[0_8px_24px_rgba(36,152,245,0.35)] transition-all active:scale-[0.98] shrink-0"
          >
            <Play className="w-4 h-4 fill-current" />
            Start Monitoring
          </button>
        </div>

        {/* AI Engine Connection & Safety Overview Bar */}
        <div className="mt-6 pt-5 border-t border-[#1C324B] grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-xl bg-[#07111F] border border-[#1C324B]">
              <Cpu className={`w-4 h-4 ${backendOnline ? "text-emerald-400" : "text-red-400"}`} />
            </div>
            <div>
              <div className="text-xs text-[#94A9BD]">AI Engine Status</div>
              <div className="text-sm font-medium text-white">
                {backendOnline
                  ? `Connected (${health?.models_loaded ?? 0}/${health?.models_total ?? 4} Models)`
                  : "Disconnected"}
              </div>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-xl bg-[#07111F] border border-[#1C324B]">
              <ShieldCheck className="w-4 h-4 text-[#56C8FF]" />
            </div>
            <div>
              <div className="text-xs text-[#94A9BD]">Driver Safety Overview</div>
              <div className="flex items-center gap-2 mt-0.5">
                <StatusBadge status={latestStatus} />
                <span className="text-xs text-[#94A9BD]">Latest Session</span>
              </div>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-xl bg-[#07111F] border border-[#1C324B]">
              <Activity className="w-4 h-4 text-[#2498F5]" />
            </div>
            <div>
              <div className="text-xs text-[#94A9BD]">Processing Speed</div>
              <div className="text-sm font-medium text-white font-mono">
                {meanFps === "—" ? "No sessions yet" : `${meanFps} FPS avg`}
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Quick Statistics */}
      <section className="grid grid-cols-2 lg:grid-cols-4 gap-3.5">
        <div className="automotive-card rounded-2xl p-4">
          <div className="flex items-center justify-between text-[#94A9BD] text-xs mb-2">
            <span>Total Sessions</span>
            <Activity className="w-4 h-4 text-[#2498F5]" />
          </div>
          <div className="text-2xl font-semibold font-mono text-white">
            {loading ? "—" : totalSessions}
          </div>
          <div className="text-[11px] text-[#94A9BD] mt-1">Recorded in SQLite</div>
        </div>

        <div className="automotive-card rounded-2xl p-4">
          <div className="flex items-center justify-between text-[#94A9BD] text-xs mb-2">
            <span>Monitored Time</span>
            <Clock className="w-4 h-4 text-[#56C8FF]" />
          </div>
          <div className="text-2xl font-semibold font-mono text-white">
            {loading ? "—" : `${totalMinutes}m`}
          </div>
          <div className="text-[11px] text-[#94A9BD] mt-1">Active camera telemetry</div>
        </div>

        <div className="automotive-card rounded-2xl p-4">
          <div className="flex items-center justify-between text-[#94A9BD] text-xs mb-2">
            <span>Detected Events</span>
            <AlertTriangle className="w-4 h-4 text-amber-400" />
          </div>
          <div className="text-2xl font-semibold font-mono text-white">
            {loading ? "—" : totalEvents}
          </div>
          <div className="text-[11px] text-[#94A9BD] mt-1">Drowsy, distraction &amp; phone</div>
        </div>

        <div className="automotive-card rounded-2xl p-4">
          <div className="flex items-center justify-between text-[#94A9BD] text-xs mb-2">
            <span>Recent Alerts</span>
            <Bell className="w-4 h-4 text-red-400" />
          </div>
          <div className="text-2xl font-semibold font-mono text-white">
            {loading ? "—" : alerts.length}
          </div>
          <div className="text-[11px] text-[#94A9BD] mt-1">Latest safety triggers</div>
        </div>
      </section>

      {/* Two-Column Recent Sessions & Alerts */}
      <section className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {/* Recent Sessions */}
        <div className="automotive-card rounded-2xl p-5">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm font-semibold tracking-wide text-white uppercase">
              Recent Monitoring Sessions
            </h2>
            <button
              onClick={() => navigate("/analytics")}
              className="text-xs text-[#56C8FF] hover:underline flex items-center gap-1"
            >
              View All <ChevronRight className="w-3.5 h-3.5" />
            </button>
          </div>

          {recentSessions.length === 0 ? (
            <div className="py-8 text-center text-sm text-[#94A9BD] border border-dashed border-[#1C324B] rounded-xl">
              No sessions recorded yet. Tap <strong>Start Monitoring</strong> to begin.
            </div>
          ) : (
            <div className="space-y-2.5">
              {recentSessions.map((s) => (
                <div
                  key={s.id}
                  className="flex items-center justify-between p-3 rounded-xl bg-[#07111F]/70 border border-[#1C324B]"
                >
                  <div>
                    <div className="text-sm font-medium font-mono text-white">{s.id}</div>
                    <div className="text-xs text-[#94A9BD]">
                      {new Date(s.started_at).toLocaleString()} • {Math.round(s.duration_seconds)}s
                    </div>
                  </div>
                  <div className="text-right">
                    <StatusBadge status={s.final_driver_status} />
                    <div className="text-[11px] text-[#94A9BD] mt-1 font-mono">
                      {s.total_events} events • {s.avg_fps || 0} FPS
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Recent Alerts */}
        <div className="automotive-card rounded-2xl p-5">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm font-semibold tracking-wide text-white uppercase">
              Recent Alerts
            </h2>
            <button
              onClick={() => navigate("/alerts")}
              className="text-xs text-[#56C8FF] hover:underline flex items-center gap-1"
            >
              Alert Log <ChevronRight className="w-3.5 h-3.5" />
            </button>
          </div>

          {alerts.length === 0 ? (
            <div className="py-8 text-center text-sm text-[#94A9BD] border border-dashed border-[#1C324B] rounded-xl">
              All clear. No driver safety alerts recorded yet.
            </div>
          ) : (
            <div className="space-y-2.5">
              {alerts.map((al) => (
                <div
                  key={al.id}
                  className="flex items-start justify-between gap-3 p-3 rounded-xl bg-[#07111F]/70 border border-[#1C324B]"
                >
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <StatusBadge status={al.severity} />
                      <span className="text-sm font-medium text-white truncate">
                        {al.event_name}
                      </span>
                    </div>
                    <p className="text-xs text-[#94A9BD] mt-1 truncate">
                      {al.recommended_action}
                    </p>
                  </div>
                  <span className="text-[11px] text-[#94A9BD] font-mono shrink-0">
                    {new Date(al.timestamp).toLocaleTimeString()}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
