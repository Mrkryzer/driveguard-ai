import React, { useEffect, useState } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  AreaChart,
  Area,
  CartesianGrid,
} from "recharts";
import { BarChart3, Clock, AlertTriangle, Smartphone, EyeOff, Compass } from "lucide-react";
import { api } from "../services/api";

export function AnalyticsPage() {
  const [data, setData] = useState(null);
  const [selectedReport, setSelectedReport] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let mounted = true;
    api
      .getAnalyticsSummary()
      .then((res) => {
        if (mounted) setData(res);
      })
      .catch(() => {})
      .finally(() => {
        if (mounted) setLoading(false);
      });
    return () => {
      mounted = false;
    };
  }, []);

  const loadReport = async (sessionId) => {
    try {
      const rep = await api.getSessionReport(sessionId);
      setSelectedReport(rep);
    } catch {
      // ignore
    }
  };

  if (loading) {
    return (
      <div className="automotive-card rounded-2xl p-8 text-center text-sm text-[#94A9BD]">
        Loading session analytics...
      </div>
    );
  }

  const hasSessions = (data?.total_sessions || 0) > 0;
  const distData = (data?.event_distribution || []).map((d) => ({
    name: d.event_type.replace(/_/g, " "),
    count: d.count,
  }));
  const trendData = (data?.risk_trend || []).map((t) => ({
    session: t.session_id.replace("DG-", ""),
    risk: t.max_risk_score,
    events: t.total_events,
  }));

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl sm:text-2xl font-semibold text-white">Analytics &amp; Reports</h1>
        <p className="text-sm text-[#94A9BD]">
          Aggregated driver safety sessions, event distributions, and heuristic risk trends from SQLite.
        </p>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-6 gap-3">
        <div className="automotive-card rounded-2xl p-4">
          <div className="flex items-center justify-between text-xs text-[#94A9BD] mb-1">
            <span>Sessions</span>
            <BarChart3 className="w-3.5 h-3.5 text-[#2498F5]" />
          </div>
          <div className="text-xl font-mono font-semibold text-white">
            {data?.total_sessions ?? 0}
          </div>
        </div>

        <div className="automotive-card rounded-2xl p-4">
          <div className="flex items-center justify-between text-xs text-[#94A9BD] mb-1">
            <span>Duration</span>
            <Clock className="w-3.5 h-3.5 text-[#56C8FF]" />
          </div>
          <div className="text-xl font-mono font-semibold text-white">
            {((data?.total_duration_seconds || 0) / 60).toFixed(1)}m
          </div>
        </div>

        <div className="automotive-card rounded-2xl p-4">
          <div className="flex items-center justify-between text-xs text-[#94A9BD] mb-1">
            <span>All Events</span>
            <AlertTriangle className="w-3.5 h-3.5 text-amber-400" />
          </div>
          <div className="text-xl font-mono font-semibold text-white">
            {data?.total_events ?? 0}
          </div>
        </div>

        <div className="automotive-card rounded-2xl p-4">
          <div className="flex items-center justify-between text-xs text-[#94A9BD] mb-1">
            <span>Drowsiness</span>
            <EyeOff className="w-3.5 h-3.5 text-red-400" />
          </div>
          <div className="text-xl font-mono font-semibold text-white">
            {data?.drowsiness_events ?? 0}
          </div>
        </div>

        <div className="automotive-card rounded-2xl p-4">
          <div className="flex items-center justify-between text-xs text-[#94A9BD] mb-1">
            <span>Distraction</span>
            <Compass className="w-3.5 h-3.5 text-amber-400" />
          </div>
          <div className="text-xl font-mono font-semibold text-white">
            {data?.distraction_events ?? 0}
          </div>
        </div>

        <div className="automotive-card rounded-2xl p-4">
          <div className="flex items-center justify-between text-xs text-[#94A9BD] mb-1">
            <span>Phone Usage</span>
            <Smartphone className="w-3.5 h-3.5 text-[#56C8FF]" />
          </div>
          <div className="text-xl font-mono font-semibold text-white">
            {data?.phone_events ?? 0}
          </div>
        </div>
      </div>

      {!hasSessions ? (
        <div className="automotive-card rounded-2xl p-10 text-center space-y-2 border border-dashed border-[#1C324B]">
          <BarChart3 className="w-10 h-10 text-[#2498F5] mx-auto" />
          <div className="text-base font-medium text-white">No Monitoring Data Recorded Yet</div>
          <p className="text-sm text-[#94A9BD] max-w-md mx-auto">
            Start a Live Driver Monitoring session to generate real session telemetry, detection event
            distributions, and risk trends.
          </p>
        </div>
      ) : (
        <>
          {/* Charts Row */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <div className="automotive-card rounded-2xl p-5">
              <h2 className="text-sm font-semibold uppercase tracking-wide text-white mb-4">
                Event Distribution
              </h2>
              {distData.length === 0 ? (
                <div className="h-56 flex items-center justify-center text-sm text-[#94A9BD]">
                  No hazard events detected across sessions.
                </div>
              ) : (
                <div className="h-56">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={distData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1C324B" />
                      <XAxis dataKey="name" tick={{ fill: "#94A9BD", fontSize: 10 }} />
                      <YAxis allowDecimals={false} tick={{ fill: "#94A9BD", fontSize: 11 }} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: "#0D1B2A",
                          borderColor: "#1C324B",
                          borderRadius: 12,
                          color: "#fff",
                        }}
                      />
                      <Bar dataKey="count" fill="#2498F5" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </div>

            <div className="automotive-card rounded-2xl p-5">
              <h2 className="text-sm font-semibold uppercase tracking-wide text-white mb-4">
                Peak Risk Trend Across Sessions
              </h2>
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={trendData}>
                    <defs>
                      <linearGradient id="riskFill" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#56C8FF" stopOpacity={0.35} />
                        <stop offset="95%" stopColor="#56C8FF" stopOpacity={0.0} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1C324B" />
                    <XAxis dataKey="session" tick={{ fill: "#94A9BD", fontSize: 10 }} />
                    <YAxis domain={[0, 100]} tick={{ fill: "#94A9BD", fontSize: 11 }} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#0D1B2A",
                        borderColor: "#1C324B",
                        borderRadius: 12,
                        color: "#fff",
                      }}
                    />
                    <Area
                      type="monotone"
                      dataKey="risk"
                      stroke="#56C8FF"
                      strokeWidth={2}
                      fillOpacity={1}
                      fill="url(#riskFill)"
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* Session History Table */}
          <div className="automotive-card rounded-2xl p-5 overflow-x-auto">
            <h2 className="text-sm font-semibold uppercase tracking-wide text-white mb-3">
              Session History
            </h2>
            <table className="w-full text-left text-xs sm:text-sm">
              <thead>
                <tr className="border-b border-[#1C324B] text-[#94A9BD]">
                  <th className="py-2.5 pr-4">Session ID</th>
                  <th className="py-2.5 pr-4">Started</th>
                  <th className="py-2.5 pr-4">Duration</th>
                  <th className="py-2.5 pr-4">Frames</th>
                  <th className="py-2.5 pr-4">Events</th>
                  <th className="py-2.5 pr-4">Max Risk</th>
                  <th className="py-2.5 pr-4">Status</th>
                  <th className="py-2.5">Report</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1C324B]/60">
                {(data?.session_history || []).map((s) => (
                  <tr key={s.id} className="hover:bg-[#122438]/40">
                    <td className="py-2.5 pr-4 font-mono text-white">{s.id}</td>
                    <td className="py-2.5 pr-4 text-[#94A9BD]">
                      {new Date(s.started_at).toLocaleString()}
                    </td>
                    <td className="py-2.5 pr-4 font-mono">{Math.round(s.duration_seconds)}s</td>
                    <td className="py-2.5 pr-4 font-mono">{s.frames_processed}</td>
                    <td className="py-2.5 pr-4 font-mono">{s.total_events}</td>
                    <td className="py-2.5 pr-4 font-mono">{s.max_risk_score}</td>
                    <td className="py-2.5 pr-4">
                      <span
                        className={`px-2 py-0.5 rounded-full text-[11px] font-semibold ${
                          s.final_driver_status === "CRITICAL"
                            ? "bg-red-500/15 text-red-400"
                            : s.final_driver_status === "WARNING"
                            ? "bg-amber-500/15 text-amber-400"
                            : "bg-emerald-500/15 text-emerald-400"
                        }`}
                      >
                        {s.final_driver_status}
                      </span>
                    </td>
                    <td className="py-2.5">
                      <button
                        onClick={() => loadReport(s.id)}
                        className="text-xs text-[#56C8FF] hover:underline"
                      >
                        Inspect
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>

            {selectedReport && (
              <div className="mt-4 p-4 rounded-xl bg-[#07111F] border border-[#2498F5]/40 space-y-2 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-[#56C8FF]">
                    Session Report: {selectedReport.session.id}
                  </span>
                  <button
                    onClick={() => setSelectedReport(null)}
                    className="text-[#94A9BD] hover:text-white"
                  >
                    Close
                  </button>
                </div>
                <div className="text-[#94A9BD]">
                  Events: {selectedReport.summary.total_events} • Alerts:{" "}
                  {selectedReport.summary.total_alerts} • Max Risk:{" "}
                  {selectedReport.summary.max_risk_score}
                </div>
                <div className="text-[11px] text-[#94A9BD] italic">
                  {selectedReport.summary.disclaimer}
                </div>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
}
