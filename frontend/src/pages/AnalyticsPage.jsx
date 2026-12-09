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
import { BarChart2, Clock, AlertTriangle, Smartphone, EyeOff, Compass } from "lucide-react";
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
      <div className="ios-card rounded-xl p-8 text-center text-sm text-[#8490A2]">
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
        <h1 className="text-xl sm:text-2xl font-semibold tracking-tight text-[#172033]">
          Analytics &amp; Reports
        </h1>
        <p className="text-sm text-[#8490A2]">
          Driver Monitoring System session history, event distributions, and risk trends from SQLite.
        </p>
      </div>

      {/* KPI Row */}
      <div className="grid grid-cols-2 lg:grid-cols-6 gap-3">
        <div className="ios-card rounded-xl p-4">
          <div className="flex items-center justify-between text-xs text-[#8490A2] font-medium mb-1">
            <span>Sessions</span>
            <BarChart2 className="w-3.5 h-3.5 text-[#2878E8]" />
          </div>
          <div className="text-xl font-semibold text-[#172033] tabular-nums">
            {data?.total_sessions ?? 0}
          </div>
        </div>

        <div className="ios-card rounded-xl p-4">
          <div className="flex items-center justify-between text-xs text-[#8490A2] font-medium mb-1">
            <span>Duration</span>
            <Clock className="w-3.5 h-3.5 text-[#2878E8]" />
          </div>
          <div className="text-xl font-semibold text-[#172033] tabular-nums">
            {((data?.total_duration_seconds || 0) / 60).toFixed(1)}m
          </div>
        </div>

        <div className="ios-card rounded-xl p-4">
          <div className="flex items-center justify-between text-xs text-[#8490A2] font-medium mb-1">
            <span>All Events</span>
            <AlertTriangle className="w-3.5 h-3.5 text-[#E9A23B]" />
          </div>
          <div className="text-xl font-semibold text-[#172033] tabular-nums">
            {data?.total_events ?? 0}
          </div>
        </div>

        <div className="ios-card rounded-xl p-4">
          <div className="flex items-center justify-between text-xs text-[#8490A2] font-medium mb-1">
            <span>Drowsiness</span>
            <EyeOff className="w-3.5 h-3.5 text-[#E5484D]" />
          </div>
          <div className="text-xl font-semibold text-[#172033] tabular-nums">
            {data?.drowsiness_events ?? 0}
          </div>
        </div>

        <div className="ios-card rounded-xl p-4">
          <div className="flex items-center justify-between text-xs text-[#8490A2] font-medium mb-1">
            <span>Distraction</span>
            <Compass className="w-3.5 h-3.5 text-[#E9A23B]" />
          </div>
          <div className="text-xl font-semibold text-[#172033] tabular-nums">
            {data?.distraction_events ?? 0}
          </div>
        </div>

        <div className="ios-card rounded-xl p-4">
          <div className="flex items-center justify-between text-xs text-[#8490A2] font-medium mb-1">
            <span>Phone Usage</span>
            <Smartphone className="w-3.5 h-3.5 text-[#2878E8]" />
          </div>
          <div className="text-xl font-semibold text-[#172033] tabular-nums">
            {data?.phone_events ?? 0}
          </div>
        </div>
      </div>

      {!hasSessions ? (
        <div className="ios-card rounded-xl p-10 text-center space-y-2 border-dashed">
          <BarChart2 className="w-9 h-9 text-[#2878E8] mx-auto" />
          <div className="text-base font-semibold text-[#172033]">No Monitoring Data Recorded Yet</div>
          <p className="text-sm text-[#8490A2] max-w-md mx-auto">
            Start a Live Driver Monitoring session to generate session telemetry, detection event
            distributions, and risk trends.
          </p>
        </div>
      ) : (
        <>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <div className="ios-card rounded-xl p-5">
              <h2 className="text-sm font-semibold text-[#172033] mb-4">Event Distribution</h2>
              {distData.length === 0 ? (
                <div className="h-56 flex items-center justify-center text-sm text-[#8490A2]">
                  No observable safety events detected across recorded sessions.
                </div>
              ) : (
                <div className="h-56">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={distData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E8EDF3" vertical={false} />
                      <XAxis dataKey="name" tick={{ fill: "#8490A2", fontSize: 10 }} axisLine={{ stroke: "#E8EDF3" }} tickLine={false} />
                      <YAxis allowDecimals={false} tick={{ fill: "#8490A2", fontSize: 11 }} axisLine={false} tickLine={false} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: "#FFFFFF",
                          borderColor: "#E8EDF3",
                          borderRadius: 10,
                          color: "#172033",
                          boxShadow: "0 4px 12px rgba(23, 32, 51, 0.08)",
                        }}
                      />
                      <Bar dataKey="count" fill="#2878E8" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </div>

            <div className="ios-card rounded-xl p-5">
              <h2 className="text-sm font-semibold text-[#172033] mb-4">
                Peak Risk Trend Across Sessions
              </h2>
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={trendData}>
                    <defs>
                      <linearGradient id="iosRiskFill" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#2878E8" stopOpacity={0.22} />
                        <stop offset="95%" stopColor="#2878E8" stopOpacity={0.0} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E8EDF3" vertical={false} />
                    <XAxis dataKey="session" tick={{ fill: "#8490A2", fontSize: 10 }} axisLine={{ stroke: "#E8EDF3" }} tickLine={false} />
                    <YAxis domain={[0, 100]} tick={{ fill: "#8490A2", fontSize: 11 }} axisLine={false} tickLine={false} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#FFFFFF",
                        borderColor: "#E8EDF3",
                        borderRadius: 10,
                        color: "#172033",
                        boxShadow: "0 4px 12px rgba(23, 32, 51, 0.08)",
                      }}
                    />
                    <Area
                      type="monotone"
                      dataKey="risk"
                      stroke="#2878E8"
                      strokeWidth={2}
                      fillOpacity={1}
                      fill="url(#iosRiskFill)"
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          <div className="ios-card rounded-xl p-5 overflow-x-auto">
            <h2 className="text-sm font-semibold text-[#172033] mb-3">Session History</h2>
            <table className="w-full text-left text-xs sm:text-sm">
              <thead>
                <tr className="border-b border-[#E8EDF3] text-[#8490A2] font-medium">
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
              <tbody className="divide-y divide-[#E8EDF3]">
                {(data?.session_history || []).map((s) => (
                  <tr key={s.id} className="hover:bg-[#F5F7FA] transition-colors">
                    <td className="py-2.5 pr-4 font-mono font-medium text-[#172033]">{s.id}</td>
                    <td className="py-2.5 pr-4 text-[#8490A2]">
                      {new Date(s.started_at).toLocaleString()}
                    </td>
                    <td className="py-2.5 pr-4 tabular-nums">{Math.round(s.duration_seconds)}s</td>
                    <td className="py-2.5 pr-4 tabular-nums">{s.frames_processed}</td>
                    <td className="py-2.5 pr-4 tabular-nums">{s.total_events}</td>
                    <td className="py-2.5 pr-4 tabular-nums">{s.max_risk_score}</td>
                    <td className="py-2.5 pr-4">
                      <span
                        className={`px-2 py-0.5 rounded-md text-[11px] font-semibold ${
                          s.final_driver_status === "CRITICAL"
                            ? "bg-[#E5484D]/10 text-[#E5484D]"
                            : s.final_driver_status === "WARNING"
                            ? "bg-[#E9A23B]/15 text-[#B87414]"
                            : "bg-[#16A36A]/10 text-[#16A36A]"
                        }`}
                      >
                        {s.final_driver_status}
                      </span>
                    </td>
                    <td className="py-2.5">
                      <button
                        onClick={() => loadReport(s.id)}
                        className="text-xs font-medium text-[#2878E8] hover:underline"
                      >
                        Inspect
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>

            {selectedReport && (
              <div className="mt-4 p-4 rounded-lg bg-[#F5F7FA] border border-[#E8EDF3] space-y-1.5 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-[#2878E8]">
                    Session Report: {selectedReport.session.id}
                  </span>
                  <button
                    onClick={() => setSelectedReport(null)}
                    className="text-[#8490A2] hover:text-[#172033] font-medium"
                  >
                    Close
                  </button>
                </div>
                <div className="text-[#172033]">
                  Events: {selectedReport.summary.total_events} • Alerts:{" "}
                  {selectedReport.summary.total_alerts} • Max Risk:{" "}
                  {selectedReport.summary.max_risk_score}
                </div>
                <div className="text-[11px] text-[#8490A2]">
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
