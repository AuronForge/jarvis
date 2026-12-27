import { useState } from "react";
import { BookCheck, Compass, Loader2, Send, ShieldAlert, Sparkles, X } from "lucide-react";
import type { AdvisorOutput, ProjectState, StageName, WarRoomResponse } from "@productforge/shared";
import { api } from "../api";

interface Props {
  open: boolean;
  onClose: () => void;
  state: ProjectState;
  currentStage: StageName;
  onRefresh: () => Promise<void>;
}

export function AdvisorDrawer({ open, onClose, state, currentStage, onRefresh }: Props) {
  const [tab, setTab] = useState<"war_room" | "advisor" | "decisions">("war_room");
  const [question, setQuestion] = useState("");
  const [selectedRoles, setSelectedRoles] = useState<string[]>(["pm", "architect", "appsec"]);
  const [loading, setLoading] = useState(false);
  const [savingId, setSavingId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  if (!open) return null;

  const toggleRole = (roleId: string) => {
    setSelectedRoles((prev) => (prev.includes(roleId) ? prev.filter((r) => r !== roleId) : [...prev, roleId]));
  };

  const handleSubmit = async () => {
    if (!question.trim()) return;
    setLoading(true);
    setError(null);
    try {
      if (tab === "war_room") {
        await api.summonWarRoom(state.id, question.trim(), selectedRoles);
      } else {
        await api.askAdvisor(state.id, question.trim(), currentStage);
      }
      setQuestion("");
      await onRefresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setLoading(false);
    }
  };

  const saveDecision = async (
    key: string,
    payload: { title: string; context: string; decision: string; rationale: string; source: string }
  ) => {
    setSavingId(key);
    try {
      await api.recordDecision(state.id, { ...payload, stage: currentStage });
      await onRefresh();
      setTab("decisions");
    } finally {
      setSavingId(null);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-black/60 backdrop-blur-sm">
      <div className="w-full max-w-2xl bg-ink border-l border-surface-border h-full flex flex-col">
        <div className="flex items-center justify-between px-5 py-4 border-b border-surface-border">
          <div className="flex items-center gap-2">
            <Compass className="w-5 h-5 text-jarvis-500" />
            <h2 className="font-semibold text-paper">Sala de Guerra, Conselheiro & Decision Log</h2>
          </div>
          <button onClick={onClose} className="text-fg-muted hover:text-paper">
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="flex border-b border-surface-border px-5 pt-2 gap-4">
          <button
            onClick={() => setTab("war_room")}
            className={`pb-2.5 text-sm font-medium border-b-2 transition ${
              tab === "war_room" ? "border-forge-gold text-paper" : "border-transparent text-fg-muted"
            }`}
          >
            Sala de Guerra ({state.war_room_history?.length ?? 0})
          </button>
          <button
            onClick={() => setTab("advisor")}
            className={`pb-2.5 text-sm font-medium border-b-2 transition ${
              tab === "advisor" ? "border-jarvis-500 text-paper" : "border-transparent text-fg-muted"
            }`}
          >
            Conselheiro ({state.advisor_history.length})
          </button>
          <button
            onClick={() => setTab("decisions")}
            className={`pb-2.5 text-sm font-medium border-b-2 transition ${
              tab === "decisions" ? "border-emerald-500 text-paper" : "border-transparent text-fg-muted"
            }`}
          >
            Decision Log ({state.decision_log.length})
          </button>
        </div>

        {tab === "war_room" && (
          <div className="flex-1 flex flex-col min-h-0">
            <div className="px-5 py-3 border-b border-surface-border bg-surface/50">
              <p className="text-[11px] text-fg-muted mb-2">Convocar especialistas da Squad para debater:</p>
              <div className="flex flex-wrap gap-1.5">
                {state.squad.seats
                  .filter((s) => s.mode !== "off")
                  .map((s) => (
                    <button
                      key={s.role_id}
                      onClick={() => toggleRole(s.role_id)}
                      className={`px-2 py-1 rounded-md text-[11px] border transition ${
                        selectedRoles.includes(s.role_id)
                          ? "bg-petrol-700 border-jarvis-300 text-paper-fixed"
                          : "bg-ink border-surface-border text-fg-muted hover:text-paper"
                      }`}
                    >
                      {s.name}
                    </button>
                  ))}
              </div>
            </div>

            <div className="flex-1 overflow-y-auto p-5 space-y-4">
              {(!state.war_room_history || state.war_room_history.length === 0) && (
                <div className="rounded-xl border border-surface-border bg-surface/50 p-4 text-sm text-fg-muted">
                  <ShieldAlert className="w-5 h-5 text-forge-gold mb-2" />
                  Selecione 2 ou mais especialistas acima (ex.: PM + Solutions Architect + AppSec) e traga um impasse
                  ou decisão complexa. Cada especialista responde sob sua ótica e o Jarvis gera um consenso gravável no
                  Decision Log + Ultron.
                </div>
              )}

              {[...(state.war_room_history ?? [])].reverse().map((item, idx) => {
                const wr: WarRoomResponse = item.response;
                const key = `wr_${item.timestamp}_${idx}`;
                return (
                  <div key={key} className="rounded-xl border border-petrol-800/60 bg-surface/70 p-4 space-y-3">
                    <p className="text-sm font-semibold text-forge-gold">{wr.question}</p>
                    <div className="space-y-2">
                      {wr.perspectives.map((p) => (
                        <div key={p.role_id} className="rounded-lg bg-ink/70 border border-surface-border p-3 text-xs">
                          <span className="font-semibold text-paper">{p.role_name}</span>
                          <p className="text-fg-secondary mt-1">{p.analysis}</p>
                          {p.key_recommendations.map((r, ri) => (
                            <p key={ri} className="text-jarvis-200/90 mt-0.5">• {r}</p>
                          ))}
                        </div>
                      ))}
                    </div>
                    <div className="rounded-lg bg-petrol-950/40 border border-petrol-700/60 p-3 text-xs text-jarvis-200">
                      <strong>Síntese da Squad:</strong> {wr.synthesis}
                    </div>
                    <button
                      onClick={() =>
                        saveDecision(key, {
                          title: wr.recommended_decision_title,
                          context: wr.question,
                          decision: wr.recommended_decision_summary,
                          rationale: wr.synthesis,
                          source: "war_room",
                        })
                      }
                      disabled={savingId === key}
                      className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-medium text-paper-fixed-fixed"
                    >
                      <BookCheck className="w-3.5 h-3.5" />
                      {savingId === key ? "Salvando..." : "Registrar Consenso no Decision Log"}
                    </button>
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {tab === "advisor" && (
          <div className="flex-1 overflow-y-auto p-5 space-y-4">
            {state.advisor_history.length === 0 && (
              <div className="rounded-xl border border-surface-border bg-surface/50 p-4 text-sm text-fg-muted">
                <Sparkles className="w-5 h-5 text-jarvis-500 mb-2" />
                Compare opções com prós, contras e esforço para qualquer dúvida de produto ou arquitetura.
              </div>
            )}
            {[...state.advisor_history].reverse().map((item, idx) => {
              const adv: AdvisorOutput = item.advice;
              const key = `adv_${item.timestamp}_${idx}`;
              return (
                <div key={key} className="rounded-xl border border-surface-border bg-surface/70 p-4 space-y-3">
                  <p className="text-sm font-semibold text-jarvis-300">{adv.question}</p>
                  <p className="text-sm text-paper">{adv.direct_answer}</p>
                  {adv.options.map((opt) => (
                    <div key={opt.name} className="rounded-lg bg-ink/70 border border-surface-border p-3 text-xs">
                      <span className="font-semibold text-paper">{opt.name}</span> ({opt.effort})
                      <p className="text-fg-secondary mt-1">{opt.summary}</p>
                    </div>
                  ))}
                  <div className="rounded-lg bg-petrol-950/40 border border-petrol-700/60 p-3 text-xs text-jarvis-200">
                    <strong>Recomendação:</strong> {adv.recommendation}
                  </div>
                  <button
                    onClick={() =>
                      saveDecision(key, {
                        title: adv.suggested_decision_title,
                        context: adv.question,
                        decision: adv.suggested_decision_summary,
                        rationale: adv.recommendation,
                        source: "advisor",
                      })
                    }
                    disabled={savingId === key}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-medium text-paper-fixed-fixed"
                  >
                    <BookCheck className="w-3.5 h-3.5" /> Salvar no Decision Log
                  </button>
                </div>
              );
            })}
          </div>
        )}

        {tab === "decisions" && (
          <div className="flex-1 overflow-y-auto p-5 space-y-3">
            {state.decision_log.length === 0 ? (
              <p className="text-sm text-fg-muted">Nenhuma decisão registrada ainda.</p>
            ) : (
              [...state.decision_log].reverse().map((d) => (
                <div key={d.id} className="rounded-xl border border-surface-border bg-surface/70 p-4 space-y-1.5">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-mono text-jarvis-500">
                      {d.id} • {d.stage} ({d.source})
                    </span>
                    <span className="text-[11px] text-fg-muted">{d.created_at.slice(0, 10)}</span>
                  </div>
                  <h3 className="text-sm font-semibold text-paper">{d.title}</h3>
                  <p className="text-xs text-paper">{d.decision}</p>
                  {d.rationale && <p className="text-xs text-fg-muted">Justificativa: {d.rationale}</p>}
                </div>
              ))
            )}
          </div>
        )}

        {tab !== "decisions" && (
          <div className="p-4 border-t border-surface-border bg-surface/80 space-y-2">
            {error && <p className="text-xs text-rose-400">{error}</p>}
            <div className="flex gap-2">
              <textarea
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                rows={2}
                placeholder={
                  tab === "war_room"
                    ? "Pauta para os especialistas convocados..."
                    : "Pergunte sobre trade-offs ou decisões do projeto..."
                }
                className="flex-1 rounded-lg bg-ink border border-surface-border px-3 py-2 text-sm text-paper"
              />
              <button
                onClick={handleSubmit}
                disabled={loading || !question.trim()}
                className="px-4 rounded-lg bg-petrol-700 hover:bg-jarvis-500 disabled:opacity-50 text-paper-fixed"
              >
                {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
