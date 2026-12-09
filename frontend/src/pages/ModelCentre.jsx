import React, { useEffect, useState } from "react";
import { Cpu, CheckCircle2, XCircle, Gauge } from "lucide-react";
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
        <h1 className="text-xl sm:text-2xl font-semibold tracking-tight text-[#172033]">
          AI Model Centre
        </h1>
        <p className="text-sm text-[#8490A2]">
          Loaded DMS computer vision models, runtime latency, and evaluation metrics computed on labelled data.
        </p>
      </div>

      {note && (
        <div className="px-4 py-3 rounded-lg bg-[#EAF2FF] border border-[#2878E8]/20 text-xs text-[#172033]">
          {note}
        </div>
      )}

      {loading ? (
        <div className="ios-card rounded-xl p-8 text-center text-sm text-[#8490A2]">
          Inspecting model weights...
        </div>
      ) : (
        <>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {models.map((m) => (
              <div key={m.id} className="ios-card rounded-xl p-5 space-y-3">
                <div className="flex items-start justify-between gap-3">
                  <div className="flex items-start gap-3">
                    <div className="p-2.5 rounded-lg bg-[#EAF2FF] border border-[#2878E8]/15">
                      <Cpu className="w-5 h-5 text-[#2878E8]" />
                    </div>
                    <div>
                      <h3 className="text-sm sm:text-base font-semibold text-[#172033]">{m.name}</h3>
                      <p className="text-xs text-[#8490A2]">{m.version}</p>
                    </div>
                  </div>
                  {m.loaded ? (
                    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-[#16A36A]/10 text-[#16A36A] border border-[#16A36A]/20 text-[11px] font-semibold">
                      <CheckCircle2 className="w-3.5 h-3.5" /> Loaded
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-[#E5484D]/10 text-[#E5484D] border border-[#E5484D]/20 text-[11px] font-semibold">
                      <XCircle className="w-3.5 h-3.5" /> Unavailable
                    </span>
                  )}
                </div>

                <div className="text-xs font-mono text-[#8490A2] bg-[#F5F7FA] rounded-lg px-3 py-2 border border-[#E8EDF3] truncate">
                  {m.path}
                </div>

                <div className="grid grid-cols-3 gap-2 pt-1">
                  <div className="bg-[#F5F7FA] rounded-lg p-2.5 border border-[#E8EDF3]">
                    <div className="text-[10px] text-[#8490A2] font-medium uppercase">Frames</div>
                    <div className="text-sm font-semibold text-[#172033] tabular-nums">
                      {m.total_processed_frames}
                    </div>
                  </div>
                  <div className="bg-[#F5F7FA] rounded-lg p-2.5 border border-[#E8EDF3]">
                    <div className="text-[10px] text-[#8490A2] font-medium uppercase">Avg Latency</div>
                    <div className="text-sm font-semibold text-[#172033] tabular-nums">
                      {m.avg_inference_ms} ms
                    </div>
                  </div>
                  <div className="bg-[#F5F7FA] rounded-lg p-2.5 border border-[#E8EDF3]">
                    <div className="text-[10px] text-[#8490A2] font-medium uppercase">Throughput</div>
                    <div className="text-sm font-semibold text-[#2878E8] tabular-nums">
                      {m.fps} FPS
                    </div>
                  </div>
                </div>

                <div className="flex flex-wrap gap-1.5">
                  {(m.capabilities || []).map((cap) => (
                    <span
                      key={cap}
                      className="px-2 py-0.5 rounded-md bg-[#F5F7FA] text-[11px] text-[#8490A2] border border-[#E8EDF3]"
                    >
                      {cap}
                    </span>
                  ))}
                </div>
              </div>
            ))}
          </div>

          <div className="ios-card rounded-xl p-5 space-y-4">
            <div className="flex items-center gap-2">
              <Gauge className="w-4 h-4 text-[#2878E8]" />
              <h2 className="text-sm font-semibold text-[#172033]">
                Labelled Evaluation Benchmarks
              </h2>
            </div>

            {evaluations.length === 0 ? (
              <div className="py-6 text-center text-sm text-[#8490A2] bg-[#F5F7FA] border border-dashed border-[#E8EDF3] rounded-lg">
                No evaluation run persisted yet. Run{" "}
                <code className="text-[#2878E8] font-mono">
                  python -m backend.evaluation.evaluate_models
                </code>{" "}
                to compute precision, recall, F1-score, and confusion matrices.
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
                      className="p-4 rounded-lg bg-[#F5F7FA] border border-[#E8EDF3] space-y-3"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <div>
                          <div className="text-sm font-semibold text-[#172033]">{ev.model_name}</div>
                          <div className="text-xs text-[#8490A2]">
                            Dataset: {ev.dataset_name} ({ev.sample_count} samples)
                          </div>
                        </div>
                        <span className="text-xs font-mono font-medium text-[#2878E8] shrink-0">
                          {ev.avg_latency_ms} ms • {ev.fps} FPS
                        </span>
                      </div>

                      <div className="grid grid-cols-4 gap-2 text-center">
                        <div className="p-2 rounded-lg bg-white border border-[#E8EDF3]">
                          <div className="text-[10px] text-[#8490A2] font-medium">ACCURACY</div>
                          <div className="text-sm font-semibold text-[#172033] tabular-nums">
                            {(ev.accuracy * 100).toFixed(1)}%
                          </div>
                        </div>
                        <div className="p-2 rounded-lg bg-white border border-[#E8EDF3]">
                          <div className="text-[10px] text-[#8490A2] font-medium">PRECISION</div>
                          <div className="text-sm font-semibold text-[#172033] tabular-nums">
                            {(ev.precision * 100).toFixed(1)}%
                          </div>
                        </div>
                        <div className="p-2 rounded-lg bg-white border border-[#E8EDF3]">
                          <div className="text-[10px] text-[#8490A2] font-medium">RECALL</div>
                          <div className="text-sm font-semibold text-[#172033] tabular-nums">
                            {(ev.recall * 100).toFixed(1)}%
                          </div>
                        </div>
                        <div className="p-2 rounded-lg bg-white border border-[#E8EDF3]">
                          <div className="text-[10px] text-[#8490A2] font-medium">F1-SCORE</div>
                          <div className="text-sm font-semibold text-[#2878E8] tabular-nums">
                            {(ev.f1_score * 100).toFixed(1)}%
                          </div>
                        </div>
                      </div>

                      {matrix.length > 0 && (
                        <div>
                          <div className="text-[11px] text-[#8490A2] mb-1.5">
                            Confusion Matrix (Rows = Actual, Cols = Predicted)
                          </div>
                          <div className="overflow-x-auto bg-white rounded-lg border border-[#E8EDF3]">
                            <table className="w-full text-center text-xs font-mono border-collapse">
                              <thead>
                                <tr className="text-[#8490A2] border-b border-[#E8EDF3]">
                                  <th className="p-2 border-r border-[#E8EDF3]">Actual \ Pred</th>
                                  {labels.map((l) => (
                                    <th key={l} className="p-2 border-r last:border-r-0 border-[#E8EDF3]">
                                      {l}
                                    </th>
                                  ))}
                                </tr>
                              </thead>
                              <tbody>
                                {matrix.map((row, idx) => (
                                  <tr key={idx} className="border-b last:border-b-0 border-[#E8EDF3]">
                                    <td className="p-2 border-r border-[#E8EDF3] text-[#8490A2]">
                                      {labels[idx] || idx}
                                    </td>
                                    {row.map((val, cIdx) => (
                                      <td
                                        key={cIdx}
                                        className={`p-2 border-r last:border-r-0 border-[#E8EDF3] ${
                                          idx === cIdx
                                            ? "bg-[#EAF2FF] text-[#2878E8] font-semibold"
                                            : "text-[#8490A2]"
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

                      {ev.notes && <p className="text-[11px] text-[#8490A2]">{ev.notes}</p>}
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
