import { useEffect, useState } from "react";
import { BookmarkPlus, GitFork, Lightbulb, Plus, Trash2, X, Zap } from "lucide-react";
import type {
  BaselineComparison,
  BaselineSummary,
  ImpactAnalysisResult,
  LessonLearned,
  TraceabilityGraph,
} from "@productforge/shared";
import { api } from "../api";
import { MermaidBlock } from "./MermaidBlock";

interface Props {
  open: boolean;
  onClose: () => void;
  projectId: string;
  projectName: string;
}

export function GovernanceModal({ open, onClose, projectId, projectName }: Props) {
  const [tab, setTab] = useState<"trace" | "baselines" | "lessons">("trace");
  const [graph, setGraph] = useState<TraceabilityGraph | null>(null);
  const [impact, setImpact] = useState<ImpactAnalysisResult | null>(null);
  const [changeText, setChangeText] = useState("");
  const [baselines, setBaselines] = useState<BaselineSummary[]>([]);
  const [baseLabel, setBaseLabel] = useState("v1.0");
  const [baseNote, setBaseNote] = useState("");
  const [comparison, setComparison] = useState<BaselineComparison | null>(null);
  const [lessons, setLessons] = useState<LessonLearned[]>([]);

  const [lessonTitle, setLessonTitle] = useState("");
  const [lessonCat, setLessonCat] = useState("Arquitetura");
  const [lessonWhat, setLessonWhat] = useState("");
  const [lessonRule, setLessonRule] = useState("");

  useEffect(() => {
    if (!open) return;
    api.getTraceability(projectId).then(setGraph).catch(console.error);
    api.listBaselines(projectId).then(setBaselines).catch(console.error);
    api.listLessons().then(setLessons).catch(console.error);
  }, [open, projectId]);

  if (!open) return null;

  const handleClickNode = async (nodeId: string) => {
    const res = await api.analyzeImpact(projectId, nodeId);
    setImpact(res);
  };

  const handleTextImpact = async () => {
    if (!changeText.trim()) return;
    const res = await api.analyzeImpact(projectId, undefined, changeText.trim());
    setImpact(res);
  };

  const handleCreateBaseline = async () => {
    if (!baseLabel.trim()) return;
    await api.saveBaseline(projectId, baseLabel.trim(), baseNote.trim());
    setBaseNote("");
    const updated = await api.listBaselines(projectId);
    setBaselines(updated);
    setBaseLabel(`v1.${updated.length}`);
  };

  const handleCompareLatest = async () => {
    if (baselines.length < 2) return;
    const cmp = await api.compareBaselines(
      projectId,
      baselines[baselines.length - 2].label,
      baselines[baselines.length - 1].label
    );
    setComparison(cmp);
  };

  const handleAddLesson = async () => {
    if (!lessonTitle.trim() || !lessonWhat.trim() || !lessonRule.trim()) return;
    await api.addLesson({
      title: lessonTitle.trim(),
      category: lessonCat,
      what_happened: lessonWhat.trim(),
      preventive_rule: lessonRule.trim(),
      source_project_id: projectId,
    });
    setLessonTitle("");
    setLessonWhat("");
    setLessonRule("");
    setLessons(await api.listLessons());
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4">
      <div className="w-full max-w-5xl rounded-2xl border border-surface-border bg-surface flex flex-col max-h-[92vh]">
        <div className="flex items-center justify-between px-6 py-4 border-b border-surface-border">
          <div className="flex items-center gap-2">
            <GitFork className="w-5 h-5 text-emerald-400" />
            <div>
              <h3 className="text-base font-semibold text-paper">Governança, Rastreabilidade & Memória — {projectName}</h3>
              <p className="text-xs text-fg-muted">
                Grafo determinístico (0 tokens), Análise de Impacto, Baselines (v1.0/v1.1) e Lições Aprendidas Cross-Project
              </p>
            </div>
          </div>
          <button onClick={onClose} className="text-fg-muted hover:text-paper">
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="flex border-b border-surface-border px-6 pt-2 gap-5">
          <button
            onClick={() => setTab("trace")}
            className={`pb-2.5 text-sm font-medium border-b-2 transition ${
              tab === "trace" ? "border-emerald-500 text-paper" : "border-transparent text-fg-muted"
            }`}
          >
            Rastreabilidade & Impacto ({graph?.nodes.length ?? 0} nós)
          </button>
          <button
            onClick={() => setTab("baselines")}
            className={`pb-2.5 text-sm font-medium border-b-2 transition ${
              tab === "baselines" ? "border-jarvis-500 text-paper" : "border-transparent text-fg-muted"
            }`}
          >
            Baselines ({baselines.length})
          </button>
          <button
            onClick={() => setTab("lessons")}
            className={`pb-2.5 text-sm font-medium border-b-2 transition ${
              tab === "lessons" ? "border-amber-500 text-paper" : "border-transparent text-fg-muted"
            }`}
          >
            Lições Aprendidas ({lessons.length})
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-6 space-y-5">
          {tab === "trace" && graph && (
            <>
              <div className="grid grid-cols-2 sm:grid-cols-5 gap-2.5">
                <div className="rounded-xl bg-ink/60 border border-surface-border p-3">
                  <div className="text-[11px] text-fg-muted">Nós Rastreados</div>
                  <div className="text-xl font-bold text-paper">{graph.metrics.total_nodes}</div>
                </div>
                <div className="rounded-xl bg-ink/60 border border-surface-border p-3">
                  <div className="text-[11px] text-fg-muted">Conexões</div>
                  <div className="text-xl font-bold text-jarvis-300">{graph.metrics.total_edges}</div>
                </div>
                <div className="rounded-xl bg-ink/60 border border-surface-border p-3">
                  <div className="text-[11px] text-fg-muted">User Stories</div>
                  <div className="text-xl font-bold text-jarvis-300">{graph.metrics.user_stories}</div>
                </div>
                <div className="rounded-xl bg-ink/60 border border-surface-border p-3">
                  <div className="text-[11px] text-fg-muted">Cobertura QA</div>
                  <div className="text-xl font-bold text-emerald-400">{graph.metrics.qa_coverage_pct}%</div>
                </div>
                <div className="rounded-xl bg-ink/60 border border-surface-border p-3">
                  <div className="text-[11px] text-fg-muted">Órfãos</div>
                  <div className="text-xl font-bold text-amber-300">{graph.metrics.orphan_count}</div>
                </div>
              </div>

              <div className="rounded-xl border border-surface-border bg-ink/50 p-4 space-y-3">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-emerald-300">
                    Clique em qualquer nó abaixo ou descreva uma mudança para calcular o Impacto (0 tokens):
                  </span>
                </div>
                <div className="flex gap-2">
                  <input
                    value={changeText}
                    onChange={(e) => setChangeText(e.target.value)}
                    placeholder="Ex: Alterar modelo de autenticação ou remover FinOps..."
                    className="flex-1 rounded-lg bg-surface border border-surface-border px-3 py-1.5 text-xs text-paper"
                  />
                  <button
                    onClick={handleTextImpact}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-semibold text-paper-fixed-fixed"
                  >
                    <Zap className="w-3.5 h-3.5" /> Simular Impacto
                  </button>
                </div>

                <div className="flex flex-wrap gap-1.5 max-h-40 overflow-y-auto pt-1">
                  {graph.nodes.map((n) => (
                    <button
                      key={n.id}
                      onClick={() => handleClickNode(n.id)}
                      className={`px-2.5 py-1 rounded-md text-[11px] border transition ${
                        impact?.trigger_node_id === n.id
                          ? "bg-emerald-600 border-emerald-400 text-paper-fixed-fixed"
                          : "bg-surface border-surface-border text-fg-secondary hover:border-emerald-600"
                      }`}
                    >
                      <span className="font-mono text-jarvis-300 mr-1">{n.id}</span>
                      {n.label.slice(0, 32)}
                    </button>
                  ))}
                </div>
              </div>

              {impact && (
                <div className="rounded-xl border border-amber-700/60 bg-amber-950/20 p-4 space-y-2 text-xs">
                  <p className="font-semibold text-amber-300">{impact.ai_summary}</p>
                  <p className="text-fg-secondary">
                    <strong>Etapas afetadas:</strong> {impact.affected_stages.join(", ") || "Nenhuma"}
                  </p>
                  <p className="text-fg-secondary">
                    <strong>Upstream ({impact.upstream_nodes.length}):</strong>{" "}
                    {impact.upstream_nodes.map((n) => n.id).join(", ") || "—"}
                  </p>
                  <p className="text-fg-secondary">
                    <strong>Downstream ({impact.downstream_nodes.length}):</strong>{" "}
                    {impact.downstream_nodes.map((n) => n.id).join(", ") || "—"}
                  </p>
                  <div className="pt-1 space-y-1">
                    {impact.recommended_actions.map((a, i) => (
                      <p key={i} className="text-amber-100">• {a}</p>
                    ))}
                  </div>
                </div>
              )}

              {graph.mermaid && graph.nodes.length > 0 && <MermaidBlock code={graph.mermaid} />}
            </>
          )}

          {tab === "baselines" && (
            <div className="space-y-4">
              <div className="rounded-xl border border-surface-border bg-ink/60 p-4 flex flex-wrap gap-2 items-center">
                <input
                  value={baseLabel}
                  onChange={(e) => setBaseLabel(e.target.value)}
                  placeholder="v1.0"
                  className="w-28 rounded-lg bg-surface border border-surface-border px-3 py-1.5 text-xs text-paper"
                />
                <input
                  value={baseNote}
                  onChange={(e) => setBaseNote(e.target.value)}
                  placeholder="Nota da baseline (ex: Escopo congelado para MVP 1)"
                  className="flex-1 rounded-lg bg-surface border border-surface-border px-3 py-1.5 text-xs text-paper"
                />
                <button
                  onClick={handleCreateBaseline}
                  className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-petrol-700 hover:bg-jarvis-500 text-xs font-semibold text-paper-fixed"
                >
                  <BookmarkPlus className="w-3.5 h-3.5" /> Congelar Baseline
                </button>
                {baselines.length >= 2 && (
                  <button
                    onClick={handleCompareLatest}
                    className="px-3 py-1.5 rounded-lg bg-amber-600 hover:bg-amber-500 text-xs font-semibold text-paper-fixed"
                  >
                    Comparar 2 últimas
                  </button>
                )}
              </div>

              {comparison && (
                <div className="rounded-xl border border-petrol-700/60 bg-petrol-950/25 p-4 text-xs space-y-1">
                  <p className="font-semibold text-jarvis-300">
                    Comparativo {comparison.from_label} → {comparison.to_label}
                  </p>
                  <p className="text-emerald-300">+ Nós adicionados: {comparison.added_nodes.length}</p>
                  <p className="text-rose-300">- Nós removidos: {comparison.removed_nodes.length}</p>
                  <p className="text-fg-secondary">
                    Etapas alteradas: {comparison.changed_stages.join(", ") || "nenhuma"} | Novas decisões:{" "}
                    {comparison.new_decisions_count}
                  </p>
                </div>
              )}

              <div className="space-y-2">
                {baselines.length === 0 ? (
                  <p className="text-xs text-fg-muted">Nenhuma baseline congelada ainda.</p>
                ) : (
                  baselines.map((b) => (
                    <div key={b.label} className="rounded-lg border border-surface-border bg-ink/50 p-3 text-xs flex justify-between">
                      <div>
                        <span className="font-mono font-bold text-jarvis-300">{b.label}</span>
                        <span className="text-fg-secondary ml-2">{b.note || "Snapshot de projeto"}</span>
                      </div>
                      <span className="text-fg-muted">
                        {b.nodes_count} nós • {b.decisions_count} decisões • {b.created_at.slice(0, 10)}
                      </span>
                    </div>
                  ))
                )}
              </div>
            </div>
          )}

          {tab === "lessons" && (
            <div className="space-y-4">
              <div className="rounded-xl border border-surface-border bg-ink/60 p-4 space-y-2">
                <div className="flex items-center gap-2 text-xs font-semibold text-amber-300">
                  <Lightbulb className="w-4 h-4" /> Registrar Nova Lição Aprendida (injetada em futuros projetos)
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                  <input
                    value={lessonTitle}
                    onChange={(e) => setLessonTitle(e.target.value)}
                    placeholder="Título curto da lição"
                    className="sm:col-span-2 rounded-lg bg-surface border border-surface-border px-3 py-1.5 text-xs text-paper"
                  />
                  <select
                    value={lessonCat}
                    onChange={(e) => setLessonCat(e.target.value)}
                    className="rounded-lg bg-surface border border-surface-border px-3 py-1.5 text-xs text-paper"
                  >
                    {["Produto", "Arquitetura", "Seguranca", "UX", "FinOps", "Operacao"].map((c) => (
                      <option key={c} value={c}>{c}</option>
                    ))}
                  </select>
                </div>
                <input
                  value={lessonWhat}
                  onChange={(e) => setLessonWhat(e.target.value)}
                  placeholder="O que aconteceu / dor observada..."
                  className="w-full rounded-lg bg-surface border border-surface-border px-3 py-1.5 text-xs text-paper"
                />
                <div className="flex gap-2">
                  <input
                    value={lessonRule}
                    onChange={(e) => setLessonRule(e.target.value)}
                    placeholder="Regra preventiva para novos projetos..."
                    className="flex-1 rounded-lg bg-surface border border-surface-border px-3 py-1.5 text-xs text-paper"
                  />
                  <button
                    onClick={handleAddLesson}
                    className="inline-flex items-center gap-1 px-3.5 py-1.5 rounded-lg bg-amber-600 hover:bg-amber-500 text-xs font-semibold text-paper-fixed"
                  >
                    <Plus className="w-3.5 h-3.5" /> Salvar Lição
                  </button>
                </div>
              </div>

              <div className="space-y-2">
                {lessons.map((l) => (
                  <div key={l.id} className="rounded-lg border border-surface-border bg-ink/50 p-3 text-xs flex justify-between gap-3">
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-amber-400">[{l.id}]</span>
                        <span className="font-semibold text-paper">{l.title}</span>
                        <span className="px-1.5 py-0.5 rounded bg-surface-elevated text-[10px] text-fg-secondary">{l.category}</span>
                      </div>
                      <p className="text-fg-muted mt-1">{l.what_happened}</p>
                      <p className="text-emerald-300 mt-0.5"><strong>Regra:</strong> {l.preventive_rule}</p>
                    </div>
                    <button
                      onClick={async () => {
                        await api.deleteLesson(l.id);
                        setLessons(await api.listLessons());
                      }}
                      className="p-1 text-fg-muted hover:text-rose-400 shrink-0"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
