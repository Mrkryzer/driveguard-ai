import React, { useEffect, useState } from "react";
import { CheckCircle2, AlertTriangle, ShieldAlert, Volume2 } from "lucide-react";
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
          <h1 className="text-xl sm:text-2xl font-semibold tracking-tight text-[#172033]">
            Driver Alerts
          </h1>
          <p className="text-sm text-[#8490A2]">
            Deduplicated driver warnings, severity classification, and recommended actions.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="inline-flex p-0.5 rounded-lg bg-[#E8EDF3]/70 border border-[#E8EDF3]">
            {["ALL", "CRITICAL", "WARNING"].map((f) => (
              <button
                key={f}
                onClick={() => setFilter(f)}
                className={`px-3 py-1.5 rounded-md text-xs font-semibold transition-colors ${
                  filter === f
                    ? "bg-white text-[#2878E8] shadow-sm"
                    : "text-[#8490A2] hover:text-[#172033]"
                }`}
              >
                {f}
              </button>
            ))}
          </div>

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
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-white border border-[#E8EDF3] hover:bg-[#EAF2FF] text-xs font-semibold text-[#2878E8] transition-colors"
          >
            <Volume2 className="w-3.5 h-3.5" /> Test Audio
          </button>
        </div>
      </div>

      {loading ? (
        <div className="ios-card rounded-xl p-8 text-center text-sm text-[#8490A2]">
          Loading alert feed...
        </div>
      ) : filtered.length === 0 ? (
        <div className="ios-card rounded-xl p-10 text-center space-y-2">
          <CheckCircle2 className="w-9 h-9 text-[#16A36A] mx-auto" />
          <div className="text-base font-semibold text-[#172033]">Normal Status — All Clear</div>
          <p className="text-sm text-[#8490A2]">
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
                className={`ios-card rounded-xl p-4 border-l-4 ${
                  isCrit ? "border-l-[#E5484D]" : "border-l-[#E9A23B]"
                }`}
              >
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <div className="flex items-start gap-3">
                    <div
                      className={`p-2 rounded-lg ${
                        isCrit
                          ? "bg-[#E5484D]/10 text-[#E5484D]"
                          : "bg-[#E9A23B]/15 text-[#B87414]"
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
                          className={`px-2 py-0.5 rounded-md text-[11px] font-semibold border ${
                            isCrit
                              ? "bg-[#E5484D]/10 text-[#E5484D] border-[#E5484D]/25"
                              : "bg-[#E9A23B]/15 text-[#B87414] border-[#E9A23B]/30"
                          }`}
                        >
                          {al.severity}
                        </span>
                        <h3 className="text-sm sm:text-base font-semibold text-[#172033]">
                          {al.event_name}
                        </h3>
                      </div>
                      <p className="text-xs sm:text-sm text-[#8490A2] mt-1">
                        Recommended Action:{" "}
                        <span className="text-[#172033] font-medium">{al.recommended_action}</span>
                      </p>
                      <div className="flex flex-wrap items-center gap-3 text-[11px] text-[#8490A2] tabular-nums mt-2">
                        <span className="font-mono">Session: {al.session_id}</span>
                        <span>Confidence: {Math.round((al.confidence || 0) * 100)}%</span>
                        <span>Risk Index: {al.risk_score}</span>
                        <span>{new Date(al.timestamp).toLocaleString()}</span>
                      </div>
                    </div>
                  </div>

                  <div className="flex items-center gap-2 self-end sm:self-center">
                    {al.acknowledged ? (
                      <span className="inline-flex items-center gap-1 text-xs font-medium text-[#16A36A] px-3 py-1.5 rounded-lg bg-[#16A36A]/10 border border-[#16A36A]/20">
                        <CheckCircle2 className="w-3.5 h-3.5" /> Acknowledged
                      </span>
                    ) : (
                      <button
                        onClick={() => handleAck(al.id)}
                        className="px-3.5 py-1.5 rounded-lg bg-[#F5F7FA] border border-[#E8EDF3] hover:bg-[#EAF2FF] hover:border-[#2878E8]/30 hover:text-[#2878E8] text-xs font-semibold text-[#172033] transition-colors"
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
