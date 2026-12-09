import React, { useEffect, useState } from "react";
import { BellRing, CheckCircle2, AlertTriangle, ShieldAlert, Volume2 } from "lucide-react";
import { api } from "../services/api";
import { triggerAlertAudio, unlockBrowserAudio } from "../services/speech";

export function DriverAlerts() {
  const [alerts, setAlerts] = useState([]);
  const [filter, setFilter] = useState("ALL");
  const [loading, setLoading] = useState(true);

  const loadAlerts = async () => {
    try {
      const res = await api.getAlerts(60);
      setAlerts(res.alerts || []);
    } catch {
      // handled gracefully
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAlerts();
  }, []);

  const handleAck = async (id) => {
    try {
      await api.ackAlert(id);
      setAlerts((prev) => prev.map((a) => (a.id === id ? { ...a, acknowledged: 1 } : a)));
    } catch {
      // ignore
    }
  };

  const filtered = alerts.filter((a) => filter === "ALL" || a.severity === filter);

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl sm:text-2xl font-semibold text-white">Driver Alerts</h1>
          <p className="text-sm text-[#94A9BD]">
            Deduplicated driver warnings, severity classification, and recommended actions.
          </p>
        </div>

        <div className="flex items-center gap-2">
          {["ALL", "CRITICAL", "WARNING"].map((f) => (
            <button
              key={f}
              onClick={() => setFilter(f)}
              className={`px-3.5 py-1.5 rounded-xl text-xs font-semibold border transition-colors ${
                filter === f
                  ? "bg-[#2498F5]/20 border-[#2498F5] text-[#56C8FF]"
                  : "bg-[#0D1B2A] border-[#1C324B] text-[#94A9BD] hover:text-white"
              }`}
            >
              {f}
            </button>
          ))}
          <button
            onClick={() => {
              unlockBrowserAudio();
              triggerAlertAudio(
                {
                  event_type: "TEST_AUDIO",
                  event_name: "Driver audio alert check",
                  severity: "WARNING",
                  recommended_action: "DriveGuard voice warnings are operational.",
                },
                true
              );
            }}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-[#0D1B2A] border border-[#1C324B] hover:border-[#56C8FF]/40 text-xs text-[#56C8FF]"
          >
            <Volume2 className="w-3.5 h-3.5" /> Test Audio
          </button>
        </div>
      </div>

      {loading ? (
        <div className="automotive-card rounded-2xl p-8 text-center text-sm text-[#94A9BD]">
          Loading alert feed...
        </div>
      ) : filtered.length === 0 ? (
        <div className="automotive-card rounded-2xl p-10 text-center space-y-2">
          <CheckCircle2 className="w-10 h-10 text-emerald-400 mx-auto" />
          <div className="text-base font-medium text-white">Normal Status — All Clear</div>
          <p className="text-sm text-[#94A9BD]">
            No {filter === "ALL" ? "" : filter.toLowerCase()} driver alerts recorded yet.
          </p>
        </div>
      ) : (
        <div className="space-y-3">
          {filtered.map((al) => {
            const isCrit = al.severity === "CRITICAL";
            return (
              <div
                key={al.id}
                className={`automotive-card rounded-2xl p-4 border ${
                  isCrit ? "border-red-500/40" : "border-amber-500/35"
                }`}
              >
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <div className="flex items-start gap-3">
                    <div
                      className={`p-2.5 rounded-xl ${
                        isCrit ? "bg-red-500/15 text-red-400" : "bg-amber-500/15 text-amber-400"
                      }`}
                    >
                      {isCrit ? (
                        <ShieldAlert className="w-5 h-5" />
                      ) : (
                        <AlertTriangle className="w-5 h-5" />
                      )}
                    </div>
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <span
                          className={`px-2 py-0.5 rounded-full text-[11px] font-semibold border ${
                            isCrit
                              ? "bg-red-500/15 text-red-400 border-red-500/30"
                              : "bg-amber-500/15 text-amber-400 border-amber-500/30"
                          }`}
                        >
                          {al.severity}
                        </span>
                        <h3 className="text-sm sm:text-base font-semibold text-white">
                          {al.event_name}
                        </h3>
                      </div>
                      <p className="text-xs sm:text-sm text-[#94A9BD] mt-1">
                        Recommended Action: <span className="text-white">{al.recommended_action}</span>
                      </p>
                      <div className="flex flex-wrap items-center gap-3 text-[11px] text-[#94A9BD] font-mono mt-2">
                        <span>Session: {al.session_id}</span>
                        <span>Conf: {Math.round((al.confidence || 0) * 100)}%</span>
                        <span>Risk Index: {al.risk_score}</span>
                        <span>{new Date(al.timestamp).toLocaleString()}</span>
                      </div>
                    </div>
                  </div>

                  <div className="flex items-center gap-2 self-end sm:self-center">
                    {al.acknowledged ? (
                      <span className="inline-flex items-center gap-1 text-xs text-emerald-400 px-3 py-1.5 rounded-xl bg-emerald-500/10 border border-emerald-500/25">
                        <CheckCircle2 className="w-3.5 h-3.5" /> Acknowledged
                      </span>
                    ) : (
                      <button
                        onClick={() => handleAck(al.id)}
                        className="px-3.5 py-1.5 rounded-xl bg-[#07111F] border border-[#1C324B] hover:border-[#2498F5] text-xs font-medium text-white"
                      >
                        Acknowledge
                      </button>
                    )}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
