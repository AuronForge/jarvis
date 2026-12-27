import { useEffect, useState } from "react";
import {
  Activity,
  CheckCircle2,
  Cpu,
  FastForward,
  Globe,
  Loader2,
  PackageCheck,
  Play,
  Radar,
  RefreshCw,
  RotateCcw,
  Send,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import {
  OPTIONAL_STAGES,
  STAGE_LABELS,
  type ArtifactFileInfo,
  type MinervaPublishResult,
  type ProjectDetail,
  type StageName,
} from "@productforge/shared";
import { api } from "../api";
import { ArtifactViewer } from "./ArtifactViewer";

interface LiveEventItem {
  id: string;
  type: string;
  time: string;
  label: string;
  tone: "cyan" | "gold" | "emerald" | "red" | "muted";
}

function formatSseEvent(raw: Record<string, unknown>): LiveEventItem | null {
  const type = String(raw.type || "");
  if (!type || type === "connected") return null;
  const ts = typeof raw.timestamp === "string" ? raw.timestamp.slice(11, 19) : new Date().toTimeString().slice(0, 8);
  const st = raw.stage ? `[${String(raw.stage)}] ` : "";

  switch (type) {
    case "stage_running":
      return {
        id: `${ts}_${Math.random()}`,
        type,
        time: ts,
        label: `${st}Iniciando execução (${String(raw.phase || "squad")} · ${String(raw.provider || "")})`,
        tone: "cyan",
      };
    case "author_done":
      return {
        id: `${ts}_${Math.random()}`,
        type,
        time: ts,
        label: `${st}Rascunho gerado pelo provedor ${String(raw.provider || "")}`,
        tone: "cyan",
      };
    case "cross_review_started": {
      const revs = Array.isArray(raw.reviewers) ? (raw.reviewers as string[]).join(", ") : "";
      return {
        id: `${ts}_${Math.random()}`,
        type,
        time: ts,
        label: `${st}Sala de Guerra convocada: ${revs}`,
        tone: "gold",
      };
    }
    case "cross_review_opinion":
      return {
        id: `${ts}_${Math.random()}`,
        type,
        time: ts,
        label: `${st}Parecer [${String(raw.role_name || raw.role_id)}]: ${String(raw.verdict || "")} (${String(raw.score ?? "-")}/100)`,
        tone: "gold",
      };
    case "cross_review_done":
      return {
        id: `${ts}_${Math.random()}`,
        type,
        time: ts,
        label: `${st}Revisão Cruzada concluída (${String(raw.reviews_count ?? 0)} pareceres)`,
        tone: "gold",
      };
    case "deterministic_checks_done":
      return {
        id: `${ts}_${Math.random()}`,
        type,
        time: ts,
        label: `${st}Skills Determinísticas (0 tok): ${String(raw.passed_count ?? 0)}/${String(raw.checks_count ?? 0)} aprovadas (Score ${String(raw.score ?? "-")}/100)`,
        tone: "emerald",
      };
    case "gate_ready":
      return {
        id: `${ts}_${Math.random()}`,
        type,
        time: ts,
        label: `${st}◆ Decision Gate pronto (v${String(raw.version ?? "?")} · Quality Score ${String(raw.quality_score ?? "-")}/100)`,
        tone: "emerald",
      };
    case "stage_approved":
      return {
        id: `${ts}_${Math.random()}`,
        type,
        time: ts,
        label: `${st}◆ Gate aprovado! Próxima etapa: ${String(raw.current_stage || "")}`,
        tone: "emerald",
      };
    case "stage_skipped":
      return {
        id: `${ts}_${Math.random()}`,
        type,
        time: ts,
        label: `${st}» Etapa opcional pulada`,
        tone: "muted",
      };
    case "clarification_needed":
      return {
        id: `${ts}_${Math.random()}`,
        type,
        time: ts,
        label: `${st}Rodada de clarificação/Radar concluída`,
        tone: "cyan",
      };
    case "war_room_replied":
      return {
        id: `${ts}_${Math.random()}`,
        type,
        time: ts,
        label: `Sala de Guerra respondeu (${Array.isArray(raw.roles) ? (raw.roles as string[]).join(", ") : ""})`,
        tone: "gold",
      };
    case "stage_failed":
      return {
        id: `${ts}_${Math.random()}`,
        type,
        time: ts,
        label: `${st}✕ Falha: ${String(raw.error || "erro desconhecido")}`,
        tone: "red",
      };
    case "export_completed":
      return {
        id: `${ts}_${Math.random()}`,
        type,
        time: ts,
        label: `Pacote final exportado com sucesso`,
        tone: "emerald",
      };
    default:
      return {
        id: `${ts}_${Math.random()}`,
        type,
        time: ts,
        label: `${st}${type}`,
        tone: "muted",
      };
  }
}

interface Props {
  detail: ProjectDetail;
  stage: StageName;
  onRefresh: () => Promise<void>;
}

export function StageWorkspace({ detail, stage, onRefresh }: Props) {
  const { state, artifacts, config } = detail;
  const record = state.stages[stage];
  const stageArtifacts = artifacts.filter((a) => a.stage === stage);

  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [feedback, setFeedback] = useState("");
  const [approvalNote, setApprovalNote] = useState("");
  const [selectedArtifact, setSelectedArtifact] = useState<ArtifactFileInfo | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [publishResult, setPublishResult] = useState<MinervaPublishResult | null>(null);
  const [liveEvents, setLiveEvents] = useState<LiveEventItem[]>([]);
  const [sseConnected, setSseConnected] = useState(false);

  // Subscribe to live Server-Sent Events for real-time Squad & War Room updates
  useEffect(() => {
    setLiveEvents([]);
    setSseConnected(false);
    if (typeof EventSource === "undefined") return;
    const es = new EventSource(`/api/projects/${encodeURIComponent(state.id)}/events`);
    es.onopen = () => setSseConnected(true);
    es.onmessage = (evt) => {
      try {
        const parsed = JSON.parse(evt.data) as Record<string, unknown>;
        if (parsed.type === "connected") {
          setSseConnected(true);
          return;
        }
        const item = formatSseEvent(parsed);
        if (item) {
          setLiveEvents((prev) => [...prev.slice(-24), item]);
        }
      } catch {
        // ignore malformed frames
      }
    };
    es.onerror = () => setSseConnected(false);
    return () => {
      es.close();
      setSseConnected(false);
    };
  }, [state.id]);

  useEffect(() => {
    const initial: Record<string, string> = {};
    for (const q of record.clarifications) {
      if (q.answer) initial[q.id] = q.answer;
    }
    setAnswers(initial);
    setSelectedArtifact(stageArtifacts[0] ?? null);
    setError(null);
    setPublishResult(null);
  }, [stage, state.id, record.version, record.clarifications.length]);

  const effectiveProvider = config.stage_providers[stage] || config.default_provider;

  const runAction = async (label: string, fn: () => Promise<unknown>) => {
    setBusy(label);
    setError(null);
    try {
      await fn();
      await onRefresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(null);
    }
  };

  return (
    <div className="space-y-5">
      {/* Header + Actions */}
      <div className="rounded-xl border border-surface-border bg-surface/70 p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <div className="flex items-center gap-2.5">
              <h2 className="text-lg font-semibold text-paper">{STAGE_LABELS[stage]}</h2>
              {record.quality_score != null && (
                <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-emerald-950/70 border border-emerald-700 text-emerald-300">
                  Quality Score: {record.quality_score}/100
                </span>
              )}
            </div>
            <p className="text-xs text-fg-muted mt-0.5">
              Status: <strong className="text-paper">{record.status}</strong> • Provedor:{" "}
              <code className="text-jarvis-300">{effectiveProvider}</code> • Revisão Cruzada:{" "}
              <strong>{config.enable_cross_review ? "Ativa" : "Off"}</strong>
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {stage === "export" ? (
              <>
                <button
                  onClick={() => runAction("Exportando pacote completo...", () => api.exportAll(state.id))}
                  disabled={Boolean(busy)}
                  className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-petrol-700 hover:bg-jarvis-500 disabled:opacity-50 text-sm font-medium text-paper-fixed transition"
                >
                  {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <PackageCheck className="w-4 h-4" />}
                  Gerar Pacote (.docx + .pdf + .xlsx + .zip)
                </button>
                <button
                  onClick={() =>
                    runAction("Publicando na Minerva...", async () => {
                      const r = await api.publishMinerva(state.id);
                      setPublishResult(r);
                    })
                  }
                  disabled={Boolean(busy)}
                  className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-amber-600 hover:bg-amber-500 disabled:opacity-50 text-sm font-medium text-paper-fixed transition"
                >
                  <Globe className="w-4 h-4" /> Publicar na Minerva
                </button>
              </>
            ) : (
              record.status !== "locked" && (
                <>
                  <button
                    onClick={() =>
                      runAction(
                        stage === "discovery"
                          ? "Avaliando Radar de Lacunas (nova rodada)..."
                          : "Gerando perguntas de clarificação...",
                        () => api.clarifyStage(state.id, stage, answers)
                      )
                    }
                    disabled={Boolean(busy)}
                    className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg border border-jarvis-500/70 bg-petrol-950/50 hover:bg-petrol-900/60 disabled:opacity-50 text-sm font-medium text-jarvis-200 transition"
                  >
                    <Radar className="w-4 h-4" />
                    {stage === "discovery"
                      ? `Radar Discovery (Rodada ${(record.clarification_round || 0) + 1})`
                      : "Perguntar antes"}
                  </button>
                  <button
                    onClick={() =>
                      runAction("Executando Squad + Revisão Cruzada + Skills Determinísticas...", () =>
                        api.runStage(state.id, stage, answers)
                      )
                    }
                    disabled={Boolean(busy)}
                    className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-petrol-700 hover:bg-jarvis-500 disabled:opacity-50 text-sm font-medium text-paper-fixed transition"
                  >
                    {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />}
                    {record.version > 0 ? "Regerar Etapa" : "Gerar Etapa"}
                  </button>
                  {OPTIONAL_STAGES.includes(stage) && record.status !== "approved" && record.status !== "skipped" && (
                    <button
                      onClick={() =>
                        runAction("Pulando etapa opcional...", () => api.skipStage(state.id, stage))
                      }
                      disabled={Boolean(busy)}
                      className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border border-surface-border hover:border-jarvis-500/60 text-xs font-medium text-fg-secondary"
                    >
                      <FastForward className="w-3.5 h-3.5" /> Pular etapa opcional
                    </button>
                  )}
                  {record.status === "failed" && (
                    <button
                      onClick={() =>
                        runAction("Retomando do último Checkpoint...", () =>
                          api.runStage(state.id, stage, answers, undefined, true)
                        )
                      }
                      disabled={Boolean(busy)}
                      className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-amber-600 hover:bg-amber-500 text-xs font-semibold text-paper-fixed"
                    >
                      <RotateCcw className="w-3.5 h-3.5" /> Retomar Checkpoint
                    </button>
                  )}
                </>
              )
            )}
          </div>
        </div>

        {busy && (
          <div className="mt-4 flex items-center gap-2 text-sm text-jarvis-300 bg-petrol-950/40 border border-petrol-700/50 rounded-lg px-3 py-2">
            <Loader2 className="w-4 h-4 animate-spin" /> {busy}
          </div>
        )}
        {(busy || liveEvents.length > 0) && (
          <div className="mt-3 rounded-[10px] border border-surface-border bg-ink/80 p-3 space-y-2">
            <div className="flex items-center justify-between text-[11px] font-mono">
              <span className="inline-flex items-center gap-2 text-jarvis-300 font-semibold">
                <Activity className={`w-3.5 h-3.5 ${busy ? "animate-pulse text-forge-gold" : ""}`} />
                Stream ao Vivo (SSE)
                <span
                  className={`inline-block w-1.5 h-1.5 rounded-full ${
                    sseConnected ? "bg-emerald-400" : "bg-fg-muted"
                  }`}
                />
              </span>
              {liveEvents.length > 0 && (
                <button
                  onClick={() => setLiveEvents([])}
                  className="text-fg-muted hover:text-paper transition"
                >
                  Limpar
                </button>
              )}
            </div>
            {liveEvents.length === 0 ? (
              <p className="text-[11px] font-mono text-fg-muted">
                Aguardando eventos da Squad Híbrida e da Revisão Cruzada...
              </p>
            ) : (
              <div className="max-h-36 overflow-y-auto space-y-1 pr-1 font-mono text-[11px]">
                {liveEvents.map((ev) => {
                  const toneCls =
                    ev.tone === "emerald"
                      ? "text-emerald-300"
                      : ev.tone === "gold"
                        ? "text-forge-gold"
                        : ev.tone === "red"
                          ? "text-rose-400"
                          : ev.tone === "cyan"
                            ? "text-jarvis-300"
                            : "text-fg-muted";
                  return (
                    <div key={ev.id} className="flex items-start gap-2">
                      <span className="text-fg-muted shrink-0">{ev.time}</span>
                      <span className={toneCls}>{ev.label}</span>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        )}
        {publishResult && (
          <div className="mt-4 text-xs bg-amber-950/40 border border-amber-700/60 text-amber-200 rounded-lg px-3.5 py-2.5">
            <strong>[{publishResult.mode.toUpperCase()}]</strong> {publishResult.message}
            {publishResult.portal_url && (
              <a href={publishResult.portal_url} target="_blank" rel="noreferrer" className="underline ml-2 text-paper">
                Abrir Portal Minerva
              </a>
            )}
          </div>
        )}
        {(error || record.last_error) && (
          <div className="mt-4 text-sm text-rose-300 bg-rose-950/40 border border-rose-800/60 rounded-lg px-3 py-2">
            {error || record.last_error}
          </div>
        )}
      </div>

      {/* Discovery Multi-Round Radar */}
      {stage === "discovery" && record.discovery_radar && (
        <div className="rounded-xl border border-petrol-700/60 bg-petrol-950/20 p-5 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <Radar className="w-5 h-5 text-jarvis-500" />
              <h3 className="text-sm font-semibold text-paper">
                Discovery Radar — Rodada {record.discovery_radar.round_number} (Prontidão:{" "}
                <span className="text-jarvis-300">{record.discovery_radar.overall_readiness}%</span>)
              </h3>
            </div>
            <span
              className={`px-2.5 py-0.5 rounded-full text-xs font-medium ${
                record.discovery_radar.ready_to_close
                  ? "bg-emerald-950 text-emerald-300 border border-emerald-700"
                  : "bg-amber-950 text-amber-300 border border-amber-700"
              }`}
            >
              {record.discovery_radar.ready_to_close ? "Pronto para fechar" : "Lacunas em aberto"}
            </span>
          </div>
          <p className="text-xs text-fg-secondary">{record.discovery_radar.summary}</p>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5">
            {record.discovery_radar.dimensions.map((dim) => (
              <div key={dim.key} className="rounded-lg bg-surface/80 border border-surface-border p-3">
                <div className="flex items-center justify-between text-xs mb-1">
                  <span className="font-semibold text-paper">{dim.label}</span>
                  <span className={dim.score >= 80 ? "text-emerald-400 font-semibold" : "text-amber-300 font-semibold"}>
                    {dim.score}%
                  </span>
                </div>
                <div className="w-full h-1.5 rounded-full bg-surface-elevated overflow-hidden mb-1.5">
                  <div
                    className={`h-full rounded-full ${dim.score >= 80 ? "bg-emerald-500" : "bg-amber-500"}`}
                    style={{ width: `${dim.score}%` }}
                  />
                </div>
                <p className="text-[11px] text-fg-muted">{dim.gap_summary}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Clarification Questions */}
      {record.clarifications.length > 0 && stage !== "export" && (
        <div className="rounded-xl border border-petrol-700/60 bg-petrol-950/20 p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-sm font-semibold text-jarvis-300">
              Entrevista de Clarificação ({record.clarifications.length} pergunta(s))
            </h3>
            <div className="flex gap-2">
              {stage === "discovery" && (
                <button
                  onClick={() =>
                    runAction("Aprofundando nova rodada do Discovery Radar...", () =>
                      api.clarifyStage(state.id, stage, answers)
                    )
                  }
                  disabled={Boolean(busy)}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-jarvis-500 text-xs font-medium text-jarvis-200 hover:bg-petrol-900/40"
                >
                  <Sparkles className="w-3.5 h-3.5" /> + Rodada de Aprofundamento
                </button>
              )}
              <button
                onClick={() =>
                  runAction("Consolidando etapa com suas respostas...", () => api.runStage(state.id, stage, answers))
                }
                disabled={Boolean(busy)}
                className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-petrol-700 hover:bg-jarvis-500 text-xs font-semibold text-paper-fixed"
              >
                <Send className="w-3.5 h-3.5" /> Fechar e Gerar Artefatos
              </button>
            </div>
          </div>

          <div className="space-y-3">
            {record.clarifications.map((q) => (
              <div key={q.id} className="rounded-lg bg-surface/80 border border-surface-border p-3.5 space-y-2">
                <p className="text-sm font-medium text-paper">
                  <span className="text-jarvis-500 font-mono mr-1.5">{q.id}</span>
                  {q.question}
                </p>
                {q.why_it_matters && <p className="text-xs text-fg-muted">{q.why_it_matters}</p>}
                {q.suggested_options.length > 0 && (
                  <div className="flex flex-wrap gap-1.5">
                    {q.suggested_options.map((opt) => (
                      <button
                        key={opt}
                        type="button"
                        onClick={() => setAnswers((prev) => ({ ...prev, [q.id]: opt }))}
                        className={`px-2.5 py-1 rounded-md text-xs border transition ${
                          answers[q.id] === opt
                            ? "bg-petrol-700 border-jarvis-300 text-paper-fixed"
                            : "bg-ink border-surface-border text-fg-secondary hover:border-jarvis-500/60"
                        }`}
                      >
                        {opt}
                      </button>
                    ))}
                  </div>
                )}
                <input
                  type="text"
                  value={answers[q.id] || ""}
                  onChange={(e) => setAnswers((prev) => ({ ...prev, [q.id]: e.target.value }))}
                  placeholder="Digite sua resposta ou clique em uma opção sugerida..."
                  className="w-full rounded-lg bg-ink border border-surface-border px-3 py-1.5 text-sm text-paper"
                />
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Deterministic Skills + Cross-Review War Room Panel */}
      {((record.deterministic_checks && record.deterministic_checks.length > 0) ||
        (record.cross_reviews && record.cross_reviews.length > 0)) && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {record.deterministic_checks && record.deterministic_checks.length > 0 && (
            <div className="rounded-xl border border-emerald-800/60 bg-emerald-950/15 p-4 space-y-2.5">
              <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-emerald-300">
                <Cpu className="w-4 h-4" /> Skills Determinísticas (Custo: 0 Tokens)
              </div>
              {record.deterministic_checks.map((ck) => (
                <div key={ck.skill_id} className="rounded-lg bg-surface/80 border border-surface-border p-3 text-xs space-y-1">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-paper">{ck.skill_name}</span>
                    <span className={ck.passed ? "text-emerald-400 font-bold" : "text-amber-400 font-bold"}>
                      {ck.score}/100
                    </span>
                  </div>
                  {ck.errors.map((e, i) => (
                    <p key={i} className="text-rose-400">• Erro: {e}</p>
                  ))}
                  {ck.warnings.map((w, i) => (
                    <p key={i} className="text-amber-300">• Aviso: {w}</p>
                  ))}
                  {ck.errors.length === 0 && ck.warnings.length === 0 && (
                    <p className="text-emerald-300/80">Todas as invariantes validadas com sucesso.</p>
                  )}
                </div>
              ))}
            </div>
          )}

          {record.cross_reviews && record.cross_reviews.length > 0 && (
            <div className="rounded-xl border border-petrol-700/60 bg-petrol-950/15 p-4 space-y-2.5">
              <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-forge-gold">
                <ShieldCheck className="w-4 h-4" /> Sala de Guerra — Revisão Cruzada Paralela
              </div>
              {record.cross_reviews.map((rv) => (
                <div key={rv.role_id} className="rounded-lg bg-surface/80 border border-surface-border p-3 text-xs space-y-1">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-paper">{rv.role_name}</span>
                    <span className="text-forge-gold font-semibold">
                      {rv.verdict} ({rv.score}/100)
                    </span>
                  </div>
                  {rv.critical_gaps.slice(0, 2).map((g, i) => (
                    <p key={i} className="text-amber-200">• Lacuna: {g}</p>
                  ))}
                  {rv.recommendations.slice(0, 2).map((recText, i) => (
                    <p key={i} className="text-fg-secondary">• Sugestão: {recText}</p>
                  ))}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Decision Gate */}
      {record.status === "awaiting_approval" && stage !== "export" && (
        <div className="rounded-xl border border-amber-700/70 bg-amber-950/20 p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h3 className="text-sm font-semibold text-amber-300">
                Decision Gate — Revisão Humana (v{record.version})
              </h3>
              <p className="text-xs text-fg-secondary mt-0.5">
                Revise o Score, os pareceres da Sala de Guerra e os artefatos abaixo antes de avançar.
              </p>
            </div>
            <div className="flex items-center gap-2">
              <input
                type="text"
                value={approvalNote}
                onChange={(e) => setApprovalNote(e.target.value)}
                placeholder="Nota para o Decision Log..."
                className="rounded-lg bg-ink border border-surface-border px-3 py-1.5 text-xs text-paper w-56"
              />
              <button
                onClick={() =>
                  runAction("Aprovando Decision Gate...", () =>
                    api.approveStage(state.id, stage, approvalNote || undefined)
                  ).then(() => setApprovalNote(""))
                }
                disabled={Boolean(busy)}
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-sm font-semibold text-paper-fixed-fixed"
              >
                <CheckCircle2 className="w-4 h-4" /> Aprovar Gate & Avançar
              </button>
            </div>
          </div>

          <div className="flex gap-2">
            <input
              type="text"
              value={feedback}
              onChange={(e) => setFeedback(e.target.value)}
              placeholder="Solicitar refinamento completo da etapa com feedback específico..."
              className="flex-1 rounded-lg bg-ink border border-surface-border px-3 py-2 text-sm text-paper"
            />
            <button
              onClick={() => {
                if (!feedback.trim()) return;
                runAction("Refinando etapa...", () => api.refineStage(state.id, stage, feedback.trim())).then(() =>
                  setFeedback("")
                );
              }}
              disabled={Boolean(busy) || !feedback.trim()}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-amber-600 hover:bg-amber-500 disabled:opacity-50 text-sm font-medium text-paper-fixed"
            >
              <RefreshCw className="w-4 h-4" /> Refinar
            </button>
          </div>
        </div>
      )}

      {/* Artifacts Selector & Viewer */}
      {stageArtifacts.length > 0 && (
        <div className="space-y-3">
          <div className="flex flex-wrap items-center gap-2">
            {stageArtifacts.map((art) => {
              const active = selectedArtifact?.relative_path === art.relative_path;
              return (
                <button
                  key={art.relative_path}
                  onClick={() => setSelectedArtifact(art)}
                  className={`px-3 py-1.5 rounded-lg text-xs font-medium border transition ${
                    active
                      ? "bg-petrol-700 border-jarvis-300 text-paper-fixed"
                      : "bg-surface border-surface-border text-fg-secondary hover:border-jarvis-500/60"
                  }`}
                >
                  {art.name}
                </button>
              );
            })}
          </div>
          {selectedArtifact && <ArtifactViewer projectId={state.id} artifact={selectedArtifact} />}
        </div>
      )}
    </div>
  );
}
