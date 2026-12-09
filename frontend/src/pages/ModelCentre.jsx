import React, { useEffect, useState } from "react";
import { Cpu, CheckCircle2, XCircle, Gauge, Activity } from "lucide-react";
import { api } from "../services/api";

export function ModelCentre() {
  const [models, setModels] = useState([]);
  const [evaluations, setEvaluations] = useState([]);
  const [note, setNote] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .getModels()
      .then((res) => {
        setModels(res.models || []);
        setEvaluations(res.evaluations || []);
        setNote(res.note || "");
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl sm:text-2xl font-semibold text-white">AI Model Centre</h1>
        <p className="text-sm text-[#94A9BD]">
          Live model inventory, runtime latency telemetry, and evaluation metrics computed on labelled test data.
        </p>
      </div>

      {note && (
        <div className="px-4 py-3 rounded-xl bg-[#0D1B2A] border border-[#2498F5]/30 text-xs text-[#94A9BD]">
          {note}
        </div>
      )}

      {loading ? (
        <div className="automotive-card rounded-2xl p-8 text-center text-sm text-[#94A9BD]">
          Inspecting model weights...
        </div>
      ) : (
        <>
          {/* Model Status Cards */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {models.map((m) => (
              <div key={m.id} className="automotive-card rounded-2xl p-5 space-y-3">
                <div className="flex items-start justify-between gap-3">
                  <div className="flex items-start gap-3">
                    <div className="p-2.5 rounded-xl bg-[#07111F] border border-[#1C324B]">
                      <Cpu className="w-5 h-5 text-[#56C8FF]" />
                    </div>
                    <div>
                      <h3 className="text-sm sm:text-base font-semibold text-white">{m.name}</h3>
                      <p className="text-xs text-[#94A9BD]">{m.version}</p>
                    </div>
                  </div>
                  {m.loaded ? (
                    <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-emerald-500/15 text-emerald-400 border border-emerald-500/30 text-[11px] font-semibold">
                      <CheckCircle2 className="w-3.5 h-3.5" /> Loaded
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-red-500/15 text-red-400 border border-red-500/30 text-[11px] font-semibold">
                      <XCircle className="w-3.5 h-3.5" /> Unavailable
                    </span>
                  )}
                </div>

                <div className="text-xs font-mono text-[#94A9BD] bg-[#07111F]/80 rounded-lg px-3 py-2 border border-[#1C324B] truncate">
                  {m.path}
                </div>

                <div className="grid grid-cols-3 gap-2 pt-1">
                  <div className="bg-[#07111F]/60 rounded-xl p-2.5 border border-[#1C324B]">
                    <div className="text-[10px] text-[#94A9BD] uppercase">Frames</div>
                    <div className="text-sm font-mono font-semibold text-white">
                      {m.total_processed_frames}
                    </div>
                  </div>
                  <div className="bg-[#07111F]/60 rounded-xl p-2.5 border border-[#1C324B]">
                    <div className="text-[10px] text-[#94A9BD] uppercase">Avg Latency</div>
                    <div className="text-sm font-mono font-semibold text-white">
                      {m.avg_inference_ms} ms
                    </div>
                  </div>
                  <div className="bg-[#07111F]/60 rounded-xl p-2.5 border border-[#1C324B]">
                    <div className="text-[10px] text-[#94A9BD] uppercase">Throughput</div>
                    <div className="text-sm font-mono font-semibold text-[#56C8FF]">
                      {m.fps} FPS
                    </div>
                  </div>
                </div>

                <div className="flex flex-wrap gap-1.5">
                  {(m.capabilities || []).map((cap) => (
                    <span
                      key={cap}
                      className="px-2 py-0.5 rounded-md bg-[#122438] text-[11px] text-[#94A9BD] border border-[#1C324B]"
                    >
                      {cap}
                    </span>
                  ))}
                </div>
              </div>
            ))}
          </div>

          {/* Labelled Evaluation Metrics */}
          <div className="automotive-card rounded-2xl p-5 space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Gauge className="w-4 h-4 text-[#56C8FF]" />
                <h2 className="text-sm font-semibold uppercase tracking-wide text-white">
                  Labelled Evaluation Benchmarks
                </h2>
              </div>
              <Activity className="w-4 h-4 text-[#2498F5]" />
            </div>

            {evaluations.length === 0 ? (
              <div className="py-6 text-center text-sm text-[#94A9BD] border border-dashed border-[#1C324B] rounded-xl">
                No evaluation run persisted yet. Run{" "}
                <code className="text-[#56C8FF] font-mono">
                  python -m backend.evaluation.evaluate_models
                </code>{" "}
                to benchmark precision, recall, F1-score, and confusion matrices.
              </div>
            ) : (
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                {evaluations.map((ev) => {
                  const cm = ev.confusion_matrix || {};
                  const labels = cm.labels || ["Positive", "Negative"];
                  const matrix = cm.matrix || [];
                  return (
                    <div
                      key={ev.id}
                      className="p-4 rounded-xl bg-[#07111F]/80 border border-[#1C324B] space-y-3"
                    >
                      <div className="flex items-center justify-between">
                        <div>
                          <div className="text-sm font-semibold text-white">{ev.model_name}</div>
                          <div className="text-xs text-[#94A9BD]">
                            Dataset: {ev.dataset_name} ({ev.sample_count} samples)
                          </div>
                        </div>
                        <span className="text-xs font-mono text-[#56C8FF]">
                          {ev.avg_latency_ms} ms • {ev.fps} FPS
                        </span>
                      </div>

                      <div className="grid grid-cols-4 gap-2 text-center">
                        <div className="p-2 rounded-lg bg-[#0D1B2A] border border-[#1C324B]">
                          <div className="text-[10px] text-[#94A9BD]">ACCURACY</div>
                          <div className="text-sm font-mono font-semibold text-white">
                            {(ev.accuracy * 100).toFixed(1)}%
                          </div>
                        </div>
                        <div className="p-2 rounded-lg bg-[#0D1B2A] border border-[#1C324B]">
                          <div className="text-[10px] text-[#94A9BD]">PRECISION</div>
                          <div className="text-sm font-mono font-semibold text-white">
                            {(ev.precision * 100).toFixed(1)}%
                          </div>
                        </div>
                        <div className="p-2 rounded-lg bg-[#0D1B2A] border border-[#1C324B]">
                          <div className="text-[10px] text-[#94A9BD]">RECALL</div>
                          <div className="text-sm font-mono font-semibold text-white">
                            {(ev.recall * 100).toFixed(1)}%
                          </div>
                        </div>
                        <div className="p-2 rounded-lg bg-[#0D1B2A] border border-[#1C324B]">
                          <div className="text-[10px] text-[#94A9BD]">F1-SCORE</div>
                          <div className="text-sm font-mono font-semibold text-[#56C8FF]">
                            {(ev.f1_score * 100).toFixed(1)}%
                          </div>
                        </div>
                      </div>

                      {matrix.length > 0 && (
                        <div>
                          <div className="text-[11px] text-[#94A9BD] mb-1.5">
                            Confusion Matrix (Rows = Actual, Cols = Predicted)
                          </div>
                          <div className="overflow-x-auto">
                            <table className="w-full text-center text-xs font-mono border-collapse">
                              <thead>
                                <tr className="text-[#94A9BD]">
                                  <th className="p-1.5 border border-[#1C324B]">Actual \ Pred</th>
                                  {labels.map((l) => (
                                    <th key={l} className="p-1.5 border border-[#1C324B]">
                                      {l}
                                    </th>
                                  ))}
                                </tr>
                              </thead>
                              <tbody>
                                {matrix.map((row, idx) => (
                                  <tr key={idx}>
                                    <td className="p-1.5 border border-[#1C324B] text-[#94A9BD]">
                                      {labels[idx] || idx}
                                    </td>
                                    {row.map((val, cIdx) => (
                                      <td
                                        key={cIdx}
                                        className={`p-1.5 border border-[#1C324B] ${
                                          idx === cIdx
                                            ? "bg-[#2498F5]/20 text-white font-semibold"
                                            : "text-[#94A9BD]"
                                        }`}
                                      >
                                        {val}
                                      </td>
                                    ))}
                                  </tr>
                                ))}
                              </tbody>
                            </table>
                          </div>
                        </div>
                      )}

                      {ev.notes && <p className="text-[11px] text-[#94A9BD]">{ev.notes}</p>}
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
}
