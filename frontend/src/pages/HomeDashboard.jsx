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

function StatusTag({ status }) {
  const s = (status || "NORMAL").toUpperCase();
  const styles =
    s === "CRITICAL"
      ? "bg-[#E5484D]/10 text-[#E5484D] border-[#E5484D]/25"
      : s === "WARNING"
      ? "bg-[#E9A23B]/12 text-[#B87414] border-[#E9A23B]/30"
      : "bg-[#16A36A]/10 text-[#16A36A] border-[#16A36A]/25";
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded-md text-[11px] font-semibold border ${styles}`}>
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
        // handled via backendOnline indicator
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
      {/* Product Overview Card */}
      <section className="ios-card rounded-xl p-6 sm:p-7">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-5">
          <div className="space-y-2 max-w-2xl">
            <div className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-[#EAF2FF] text-[#2878E8] text-xs font-semibold">
              <ShieldCheck className="w-3.5 h-3.5" />
              Driver Monitoring System (DMS)
            </div>
            <h1 className="text-2xl sm:text-[28px] font-semibold tracking-tight text-[#172033]">
              DRIVEGUARD AI
            </h1>
            <p className="text-sm font-medium text-[#2878E8]">
              Intelligent Driver Detection System
            </p>
            <p className="text-sm text-[#8490A2] leading-relaxed">
              An AI-powered Driver Monitoring System that uses computer vision to detect driver
              presence, drowsiness, eye closure, yawning, distraction and other observable driver
              behaviours, providing real-time safety alerts.
            </p>
          </div>

          <button
            onClick={() => navigate("/monitor")}
            className="inline-flex items-center justify-center gap-2 px-5 py-3 rounded-lg bg-[#2878E8] hover:bg-[#1F68CF] text-white font-semibold text-sm transition-colors duration-150 shrink-0 shadow-sm"
          >
            <Play className="w-4 h-4 fill-current" />
            Start Monitoring
          </button>
        </div>

        {/* System Status Strip */}
        <div className="mt-6 pt-5 border-t border-[#E8EDF3] grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-lg bg-[#F5F7FA] border border-[#E8EDF3]">
              <Cpu className={`w-4 h-4 ${backendOnline ? "text-[#16A36A]" : "text-[#E5484D]"}`} />
            </div>
            <div>
              <div className="text-xs text-[#8490A2]">AI Engine Status</div>
              <div className="text-sm font-semibold text-[#172033]">
                {backendOnline
                  ? `Connected (${health?.models_loaded ?? 0}/${health?.models_total ?? 4} Models)`
                  : "Disconnected"}
              </div>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-lg bg-[#F5F7FA] border border-[#E8EDF3]">
              <ShieldCheck className="w-4 h-4 text-[#2878E8]" />
            </div>
            <div>
              <div className="text-xs text-[#8490A2]">Driver Safety Overview</div>
              <div className="flex items-center gap-2 mt-0.5">
                <StatusTag status={latestStatus} />
                <span className="text-xs text-[#8490A2]">Latest Session</span>
              </div>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-lg bg-[#F5F7FA] border border-[#E8EDF3]">
              <Activity className="w-4 h-4 text-[#2878E8]" />
            </div>
            <div>
              <div className="text-xs text-[#8490A2]">Inference Throughput</div>
              <div className="text-sm font-semibold text-[#172033] tabular-nums">
                {meanFps === "—" ? "No sessions yet" : `${meanFps} FPS avg`}
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Quick Statistics */}
      <section className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="ios-card rounded-xl p-4">
          <div className="flex items-center justify-between text-[#8490A2] text-xs font-medium mb-2">
            <span>Total Sessions</span>
            <Activity className="w-4 h-4 text-[#2878E8]" />
          </div>
          <div className="text-2xl font-semibold text-[#172033] tabular-nums">
            {loading ? "—" : totalSessions}
          </div>
          <div className="text-[11px] text-[#8490A2] mt-1">Saved in local SQLite</div>
        </div>

        <div className="ios-card rounded-xl p-4">
          <div className="flex items-center justify-between text-[#8490A2] text-xs font-medium mb-2">
            <span>Monitored Time</span>
            <Clock className="w-4 h-4 text-[#2878E8]" />
          </div>
          <div className="text-2xl font-semibold text-[#172033] tabular-nums">
            {loading ? "—" : `${totalMinutes}m`}
          </div>
          <div className="text-[11px] text-[#8490A2] mt-1">Active DMS telemetry</div>
        </div>

        <div className="ios-card rounded-xl p-4">
          <div className="flex items-center justify-between text-[#8490A2] text-xs font-medium mb-2">
            <span>Detected Events</span>
            <AlertTriangle className="w-4 h-4 text-[#E9A23B]" />
          </div>
          <div className="text-2xl font-semibold text-[#172033] tabular-nums">
            {loading ? "—" : totalEvents}
          </div>
          <div className="text-[11px] text-[#8490A2] mt-1">Drowsy, distraction &amp; phone</div>
        </div>

        <div className="ios-card rounded-xl p-4">
          <div className="flex items-center justify-between text-[#8490A2] text-xs font-medium mb-2">
            <span>Recent Alerts</span>
            <Bell className="w-4 h-4 text-[#E5484D]" />
          </div>
          <div className="text-2xl font-semibold text-[#172033] tabular-nums">
            {loading ? "—" : alerts.length}
          </div>
          <div className="text-[11px] text-[#8490A2] mt-1">Latest DMS safety triggers</div>
        </div>
      </section>

      {/* Recent Sessions & Recent Alerts */}
      <section className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="ios-card rounded-xl p-5">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm font-semibold text-[#172033]">Recent Monitoring Sessions</h2>
            <button
              onClick={() => navigate("/analytics")}
              className="text-xs font-medium text-[#2878E8] hover:underline flex items-center gap-0.5"
            >
              View All <ChevronRight className="w-3.5 h-3.5" />
            </button>
          </div>

          {recentSessions.length === 0 ? (
            <div className="py-8 text-center text-sm text-[#8490A2] bg-[#F5F7FA] border border-dashed border-[#E8EDF3] rounded-lg">
              No sessions recorded yet. Select <strong className="text-[#172033]">Start Monitoring</strong> to begin.
            </div>
          ) : (
            <div className="divide-y divide-[#E8EDF3]">
              {recentSessions.map((s) => (
                <div
                  key={s.id}
                  className="py-3 first:pt-0 last:pb-0 flex items-center justify-between gap-3"
                >
                  <div>
                    <div className="text-sm font-semibold font-mono text-[#172033]">{s.id}</div>
                    <div className="text-xs text-[#8490A2]">
                      {new Date(s.started_at).toLocaleString()} • {Math.round(s.duration_seconds)}s
                    </div>
                  </div>
                  <div className="text-right">
                    <StatusTag status={s.final_driver_status} />
                    <div className="text-[11px] text-[#8490A2] mt-1 tabular-nums">
                      {s.total_events} events • {s.avg_fps || 0} FPS
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="ios-card rounded-xl p-5">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm font-semibold text-[#172033]">Recent Alerts</h2>
            <button
              onClick={() => navigate("/alerts")}
              className="text-xs font-medium text-[#2878E8] hover:underline flex items-center gap-0.5"
            >
              Alert Log <ChevronRight className="w-3.5 h-3.5" />
            </button>
          </div>

          {alerts.length === 0 ? (
            <div className="py-8 text-center text-sm text-[#8490A2] bg-[#F5F7FA] border border-dashed border-[#E8EDF3] rounded-lg">
              Normal status. No driver safety alerts recorded yet.
            </div>
          ) : (
            <div className="divide-y divide-[#E8EDF3]">
              {alerts.map((al) => (
                <div
                  key={al.id}
                  className="py-3 first:pt-0 last:pb-0 flex items-start justify-between gap-3"
                >
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <StatusTag status={al.severity} />
                      <span className="text-sm font-medium text-[#172033] truncate">
                        {al.event_name}
                      </span>
                    </div>
                    <p className="text-xs text-[#8490A2] mt-1 truncate">
                      {al.recommended_action}
                    </p>
                  </div>
                  <span className="text-[11px] text-[#8490A2] tabular-nums shrink-0">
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
