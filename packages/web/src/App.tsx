import { useCallback, useEffect, useState } from "react";
import {
  Code2,
  Compass,
  FileUp,
  GitFork,
  Lock,
  MessageSquare,
  Moon,
  Plus,
  Settings,
  Stethoscope,
  Sun,
  Users,
  X,
} from "lucide-react";
import type {
  DoctorReport,
  KnowledgeBaseInfo,
  PlaybookDefinition,
  ProjectDetail,
  ProjectProviderConfig,
  ProjectSummary,
  SkillDefinition,
  StageName,
} from "@productforge/shared";
import { api } from "./api";
import { AdvisorDrawer } from "./components/AdvisorDrawer";
import { CollaborationModal } from "./components/CollaborationModal";
import { ContextHubModal } from "./components/ContextHubModal";
import { GovernanceModal } from "./components/GovernanceModal";
import { HandoffModal } from "./components/HandoffModal";
import { MarketplaceByokModal } from "./components/MarketplaceByokModal";
import { PipelineBar } from "./components/PipelineBar";
import { SquadModal } from "./components/SquadModal";
import { StageWorkspace } from "./components/StageWorkspace";

export default function App() {
  const [projects, setProjects] = useState<ProjectSummary[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [detail, setDetail] = useState<ProjectDetail | null>(null);
  const [selectedStage, setSelectedStage] = useState<StageName>("discovery");
  const [doctor, setDoctor] = useState<DoctorReport | null>(null);
  const [skills, setSkills] = useState<SkillDefinition[]>([]);
  const [knowledgeBases, setKnowledgeBases] = useState<KnowledgeBaseInfo[]>([]);
  const [playbooks, setPlaybooks] = useState<PlaybookDefinition[]>([]);

  const [showNewModal, setShowNewModal] = useState(false);
  const [showSettingsModal, setShowSettingsModal] = useState(false);
  const [showSquadModal, setShowSquadModal] = useState(false);
  const [showContextModal, setShowContextModal] = useState(false);
  const [showGovernanceModal, setShowGovernanceModal] = useState(false);
  const [showHandoffModal, setShowHandoffModal] = useState(false);
  const [showCollabModal, setShowCollabModal] = useState(false);
  const [showMarketByokModal, setShowMarketByokModal] = useState(false);
  const [showAdvisor, setShowAdvisor] = useState(false);

  const [newName, setNewName] = useState("");
  const [newIdea, setNewIdea] = useState("");
  const [newProvider, setNewProvider] = useState("");
  const [newPlaybook, setNewPlaybook] = useState("");
  const [creating, setCreating] = useState(false);

  const [editConfig, setEditConfig] = useState<ProjectProviderConfig | null>(null);
  const [savingConfig, setSavingConfig] = useState(false);
  const [theme, setTheme] = useState<"dark" | "light">(() => {
    if (typeof window !== "undefined") {
      return window.localStorage.getItem("jarvis_theme") === "light" ? "light" : "dark";
    }
    return "dark";
  });

  useEffect(() => {
    const root = document.documentElement;
    root.setAttribute("data-theme", theme);
    if (theme === "dark") root.classList.add("dark");
    else root.classList.remove("dark");
    window.localStorage.setItem("jarvis_theme", theme);
  }, [theme]);

  const loadList = useCallback(async () => {
    const [list, doc, sk, kbs, pbs] = await Promise.all([
      api.listProjects(),
      api.doctor(),
      api.listSkills(),
      api.listKnowledgeBases(),
      api.listPlaybooks(),
    ]);
    setProjects(list);
    setDoctor(doc);
    setSkills(sk);
    setKnowledgeBases(kbs);
    setPlaybooks(pbs);
    setNewProvider((prev) => prev || doc.recommended_provider);
    setSelectedId((prev) => prev ?? list[0]?.id ?? null);
  }, []);

  const loadDetail = useCallback(async (id: string) => {
    const d = await api.getProject(id);
    setDetail(d);
    setEditConfig(d.config);
  }, []);

  useEffect(() => {
    loadList().catch(console.error);
  }, [loadList]);

  useEffect(() => {
    if (selectedId) loadDetail(selectedId).catch(console.error);
    else setDetail(null);
  }, [selectedId, loadDetail]);

  const handleRefresh = useCallback(async () => {
    await loadList();
    if (selectedId) {
      const d = await api.getProject(selectedId);
      setDetail(d);
      setEditConfig(d.config);
    }
  }, [loadList, selectedId]);

  const handleCreateProject = async () => {
    if (!newName.trim() || newIdea.trim().length < 10) return;
    setCreating(true);
    try {
      const created = await api.createProject({
        name: newName.trim(),
        idea: newIdea.trim(),
        default_provider: newProvider || undefined,
        playbook_id: newPlaybook || undefined,
      });
      setNewName("");
      setNewIdea("");
      setNewPlaybook("");
      setShowNewModal(false);
      await loadList();
      setSelectedId(created.id);
      setSelectedStage("discovery");
    } finally {
      setCreating(false);
    }
  };

  const handleSaveConfig = async () => {
    if (!detail || !editConfig) return;
    setSavingConfig(true);
    try {
      await api.updateConfig(detail.state.id, editConfig);
      await handleRefresh();
      setShowSettingsModal(false);
    } finally {
      setSavingConfig(false);
    }
  };

  const activeAgents = detail
    ? detail.state.squad.seats.filter((s) => s.mode === "agent" || s.mode === "hybrid").length
    : 0;

  return (
    <div className="min-h-screen flex bg-ink text-paper">
      {/* Sidebar */}
      <aside className="w-72 border-r border-surface-border bg-surface/90 flex flex-col shrink-0">
        <div className="p-4 border-b border-surface-border flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <img
              src={theme === "dark" ? "/brand/jarvis-mark-dark.svg" : "/brand/jarvis-mark-light.svg"}
              alt="Jarvis Hybrid Nexus"
              className="w-9 h-9 shrink-0"
            />
            <div>
              <h1 className="text-sm font-bold text-paper tracking-tight leading-tight">Jarvis</h1>
              <p className="text-[11px] text-fg-muted flex items-center gap-1">
                <span>Time Híbrido</span>
                <span className="inline-block w-1.5 h-1.5 rounded-full bg-forge-gold" />
              </p>
            </div>
          </div>
          <div className="flex items-center gap-1">
            <button
              onClick={() => setTheme((t) => (t === "dark" ? "light" : "dark"))}
              title={theme === "dark" ? "Alternar para tema claro" : "Alternar para tema escuro"}
              className="p-1.5 rounded-lg text-fg-muted hover:text-jarvis-300 hover:bg-surface-elevated transition"
            >
              {theme === "dark" ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
            </button>
            <button
              onClick={() => setShowMarketByokModal(true)}
              title="Cofre BYOK & Marketplace .jpack"
              className="p-1.5 rounded-lg text-forge-gold hover:text-forge-gold-hover hover:bg-surface-elevated transition"
            >
              <Lock className="w-4 h-4" />
            </button>
            <button
              onClick={() => setShowSettingsModal(true)}
              title="Doctor, Provedores & Bridges"
              className="p-1.5 rounded-lg text-fg-muted hover:text-jarvis-300 hover:bg-surface-elevated transition"
            >
              <Stethoscope className="w-4 h-4" />
            </button>
          </div>
        </div>

        <div className="p-3">
          <button
            onClick={() => setShowNewModal(true)}
            className="w-full inline-flex items-center justify-center gap-2 px-3 py-2 rounded-[10px] bg-petrol-700 hover:bg-jarvis-500 text-sm font-semibold text-paper-fixed transition shadow-sm"
          >
            <Plus className="w-4 h-4" /> Novo Projeto
          </button>
        </div>

        <div className="flex-1 overflow-y-auto px-3 pb-4 space-y-1.5">
          {projects.length === 0 ? (
            <p className="text-xs text-fg-muted px-2 py-4">
              Nenhum projeto ainda. Crie um produto para montar sua Squad Híbrida.
            </p>
          ) : (
            projects.map((p) => {
              const active = p.id === selectedId;
              return (
                <button
                  key={p.id}
                  onClick={() => {
                    setSelectedId(p.id);
                    setSelectedStage(p.current_stage);
                  }}
                  className={`w-full text-left p-3 rounded-[10px] border transition ${
                    active
                      ? "bg-petrol-900/60 border-jarvis-300/70"
                      : "bg-ink/50 border-surface-border/80 hover:border-petrol-700"
                  }`}
                >
                  <div className="text-sm font-semibold text-paper truncate">{p.name}</div>
                  <div className="text-[11px] text-fg-muted truncate mt-0.5">{p.idea_preview}</div>
                  <div className="flex items-center justify-between text-[10px] text-fg-muted mt-2 font-mono">
                    <span className="uppercase tracking-wider text-jarvis-300">{p.current_stage}</span>
                    <span>{p.active_agents_count} agentes • {p.decisions_count} dec.</span>
                  </div>
                </button>
              );
            })
          )}
        </div>
      </aside>

      {/* Main Workspace */}
      <main className="flex-1 flex flex-col min-w-0">
        {detail ? (
          <>
            <header className="px-6 py-4 border-b border-surface-border flex flex-wrap items-center justify-between gap-3 bg-surface/70">
              <div>
                <h2 className="text-xl font-bold text-paper tracking-tight">{detail.state.name}</h2>
                <p className="text-xs text-fg-secondary mt-0.5 max-w-3xl">{detail.state.idea}</p>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <button
                  onClick={() => setShowSquadModal(true)}
                  className="inline-flex items-center gap-1.5 px-3 py-2 rounded-[10px] border border-petrol-700/80 bg-petrol-950/70 hover:bg-petrol-900 text-xs font-medium text-jarvis-200 transition"
                >
                  <Users className="w-4 h-4" /> Squad ({activeAgents}/16)
                </button>
                <button
                  onClick={() => setShowContextModal(true)}
                  className="inline-flex items-center gap-1.5 px-3 py-2 rounded-[10px] border border-jarvis-500/50 bg-petrol-950/50 hover:bg-petrol-900/70 text-xs font-medium text-jarvis-300 transition"
                >
                  <FileUp className="w-4 h-4" /> Contexto ({detail.sources.length} + {detail.config.alexandria_kbs.length} KB)
                </button>
                <button
                  onClick={() => setShowGovernanceModal(true)}
                  className="inline-flex items-center gap-1.5 px-3 py-2 rounded-[10px] border border-emerald-600/60 bg-emerald-950/40 hover:bg-emerald-900/50 text-xs font-medium text-emerald-300 transition"
                >
                  <GitFork className="w-4 h-4" /> Rastreabilidade & Impacto
                </button>
                <button
                  onClick={() => setShowHandoffModal(true)}
                  className="inline-flex items-center gap-1.5 px-3 py-2 rounded-[10px] border border-forge-gold/50 bg-forge-gold/10 hover:bg-forge-gold/20 text-xs font-medium text-forge-gold transition"
                >
                  <Code2 className="w-4 h-4" /> Dev Handoff
                </button>
                <button
                  onClick={() => setShowCollabModal(true)}
                  className="inline-flex items-center gap-1.5 px-3 py-2 rounded-[10px] border border-surface-border bg-surface-elevated/60 hover:border-jarvis-300/60 text-xs font-medium text-fg-secondary transition"
                >
                  <MessageSquare className="w-4 h-4" /> Equipe & Auditoria
                </button>
                <button
                  onClick={() => setShowSettingsModal(true)}
                  className="inline-flex items-center gap-1.5 px-3 py-2 rounded-[10px] border border-surface-border hover:border-jarvis-300/60 text-xs font-mono text-fg-secondary transition"
                >
                  <Settings className="w-4 h-4" /> {detail.config.default_provider}
                </button>
                <button
                  onClick={() => setShowAdvisor(true)}
                  className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-[10px] bg-forge-gold hover:bg-forge-gold-hover text-xs font-semibold text-ink-fixed transition shadow-sm"
                >
                  <Compass className="w-4 h-4" /> Sala de Guerra ({detail.state.decision_log.length})
                </button>
              </div>
            </header>

            <div className="flex-1 overflow-y-auto p-6 space-y-6">
              <PipelineBar state={detail.state} selectedStage={selectedStage} onSelect={setSelectedStage} />
              <StageWorkspace detail={detail} stage={selectedStage} onRefresh={handleRefresh} />
            </div>
          </>
        ) : (
          <div className="flex-1 flex flex-col items-center justify-center p-8 text-center jarvis-blueprint-grid">
            <img
              src={theme === "dark" ? "/brand/jarvis-horizontal-dark.svg" : "/brand/jarvis-horizontal-light.svg"}
              alt="Jarvis"
              className="h-20 mb-5"
            />
            <h2 className="text-xl font-bold text-paper tracking-tight mb-2">
              Sua squad híbrida. Da ideia ao handoff dev-ready.
            </h2>
            <p className="text-sm text-fg-secondary max-w-md mb-6">
              Monte times combinando humanos e até 16 papéis especialistas com skills determinísticas + IA,
              Decision Gates e pontes opcionais com Ultron, Alexandria e Minerva.
            </p>
            <button
              onClick={() => setShowNewModal(true)}
              className="px-5 py-2.5 rounded-[10px] bg-forge-gold hover:bg-forge-gold-hover text-sm font-semibold text-ink-fixed transition shadow-sm"
            >
              Criar Primeiro Projeto
            </button>
          </div>
        )}
      </main>

      {/* New Project Modal */}
      {showNewModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
          <div className="w-full max-w-lg rounded-2xl border border-surface-border bg-surface p-6 space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-semibold text-paper">Novo Projeto Jarvis</h3>
              <button onClick={() => setShowNewModal(false)} className="text-fg-muted hover:text-paper">
                <X className="w-5 h-5" />
              </button>
            </div>
            <div className="space-y-3">
              <div>
                <label className="block text-xs font-medium text-fg-secondary mb-1">Nome do Produto</label>
                <input
                  value={newName}
                  onChange={(e) => setNewName(e.target.value)}
                  placeholder="Ex: FinTrack SaaS"
                  className="w-full rounded-lg bg-ink border border-surface-border px-3 py-2 text-sm text-paper"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-fg-secondary mb-1">Ideia / Descrição Inicial</label>
                <textarea
                  rows={4}
                  value={newIdea}
                  onChange={(e) => setNewIdea(e.target.value)}
                  placeholder="Descreva o problema, o público e o que você pretende construir..."
                  className="w-full rounded-lg bg-ink border border-surface-border px-3 py-2 text-sm text-paper"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-fg-secondary mb-1">Playbook de Squad (Opcional)</label>
                <select
                  value={newPlaybook}
                  onChange={(e) => setNewPlaybook(e.target.value)}
                  className="w-full rounded-lg bg-ink border border-surface-border px-3 py-2 text-sm text-paper"
                >
                  <option value="">Padrão Jarvis (11 especialistas ativos)</option>
                  {playbooks.map((pb) => (
                    <option key={pb.id} value={pb.id}>
                      {pb.name} — {pb.description.slice(0, 58)}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium text-fg-secondary mb-1">Provedor Padrão de IA</label>
                <select
                  value={newProvider}
                  onChange={(e) => setNewProvider(e.target.value)}
                  className="w-full rounded-lg bg-ink border border-surface-border px-3 py-2 text-sm text-paper"
                >
                  {(doctor?.providers ?? []).map((p) => (
                    <option key={p.provider_id} value={p.provider_id} disabled={!p.available}>
                      {p.provider_id} — {p.available ? "OK" : "Indisponível"}
                    </option>
                  ))}
                </select>
              </div>
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button onClick={() => setShowNewModal(false)} className="px-4 py-2 rounded-lg text-sm text-fg-secondary">
                Cancelar
              </button>
              <button
                onClick={handleCreateProject}
                disabled={creating || !newName.trim() || newIdea.trim().length < 10}
                className="px-4 py-2 rounded-lg bg-petrol-700 hover:bg-jarvis-500 disabled:opacity-50 text-sm font-semibold text-paper-fixed"
              >
                {creating ? "Criando..." : "Criar Projeto"}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Doctor, Bridges & Provider Settings Modal */}
      {showSettingsModal && doctor && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
          <div className="w-full max-w-2xl rounded-2xl border border-surface-border bg-surface p-6 space-y-5 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-semibold text-paper">Jarvis Doctor · Provedores & Integrações</h3>
              <button onClick={() => setShowSettingsModal(false)} className="text-fg-muted hover:text-paper">
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="space-y-2">
              <p className="text-xs text-fg-muted">
                Python {doctor.python_version} • {doctor.roles_count} papéis • {doctor.skills_count} skills •{" "}
                {doctor.knowledge_bases_count} Knowledge Bases
              </p>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                {doctor.bridges.map((b) => (
                  <div
                    key={b.name}
                    className={`p-3 rounded-lg border text-xs ${
                      b.mode === "connected"
                        ? "border-emerald-700 bg-emerald-950/25"
                        : "border-surface-border bg-ink/60"
                    }`}
                  >
                    <div className="flex items-center justify-between font-semibold text-paper capitalize">
                      <span>{b.name}</span>
                      <span className="text-[10px] uppercase text-jarvis-300">{b.mode}</span>
                    </div>
                    <p className="text-[11px] text-fg-muted mt-1">{b.detail}</p>
                  </div>
                ))}
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 pt-2">
                {doctor.providers.map((p) => (
                  <div
                    key={p.provider_id}
                    className={`p-3 rounded-lg border text-xs ${
                      p.available ? "border-emerald-800/70 bg-emerald-950/20" : "border-surface-border bg-ink/60 opacity-70"
                    }`}
                  >
                    <div className="flex items-center justify-between font-semibold text-paper">
                      <span>{p.provider_id}</span>
                      <span className={p.available ? "text-emerald-400" : "text-fg-muted"}>
                        {p.available ? "PRONTO" : "OFF"}
                      </span>
                    </div>
                    <p className="text-fg-muted mt-1 break-all">{p.detail}</p>
                  </div>
                ))}
              </div>
            </div>

            {detail && editConfig && (
              <div className="border-t border-surface-border pt-4 space-y-3">
                <div className="flex items-center justify-between">
                  <h4 className="text-sm font-semibold text-paper">Roteamento & Opções — {detail.state.name}</h4>
                  <label className="inline-flex items-center gap-2 text-xs text-fg-secondary">
                    <input
                      type="checkbox"
                      checked={editConfig.enable_cross_review}
                      onChange={(e) => setEditConfig({ ...editConfig, enable_cross_review: e.target.checked })}
                    />
                    Revisão Cruzada Paralela ativa
                  </label>
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs text-fg-muted mb-1">Provedor Padrão</label>
                    <select
                      value={editConfig.default_provider}
                      onChange={(e) => setEditConfig({ ...editConfig, default_provider: e.target.value })}
                      className="w-full rounded-lg bg-ink border border-surface-border px-3 py-1.5 text-xs text-paper"
                    >
                      {doctor.providers.map((p) => (
                        <option key={p.provider_id} value={p.provider_id}>
                          {p.provider_id}
                        </option>
                      ))}
                    </select>
                  </div>
                  {(["author", "reviewer", "advisor"] as const).map((roleKey) => (
                    <div key={roleKey}>
                      <label className="block text-xs text-fg-muted mb-1">Papel: {roleKey}</label>
                      <select
                        value={editConfig.role_providers?.[roleKey] || ""}
                        onChange={(e) => {
                          const next = { ...(editConfig.role_providers || {}) };
                          if (e.target.value) next[roleKey] = e.target.value;
                          else delete next[roleKey];
                          setEditConfig({ ...editConfig, role_providers: next });
                        }}
                        className="w-full rounded-lg bg-ink border border-surface-border px-3 py-1.5 text-xs text-paper"
                      >
                        <option value="">(Usar padrão: {editConfig.default_provider})</option>
                        {doctor.providers.map((p) => (
                          <option key={p.provider_id} value={p.provider_id}>
                            {p.provider_id}
                          </option>
                        ))}
                      </select>
                    </div>
                  ))}
                </div>
                <div className="flex justify-end pt-2">
                  <button
                    onClick={handleSaveConfig}
                    disabled={savingConfig}
                    className="px-4 py-2 rounded-lg bg-petrol-700 hover:bg-jarvis-500 text-xs font-semibold text-paper-fixed"
                  >
                    {savingConfig ? "Salvando..." : "Salvar Configurações"}
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Squad Builder Modal */}
      {detail && (
        <SquadModal
          open={showSquadModal}
          onClose={() => setShowSquadModal(false)}
          projectId={detail.state.id}
          projectName={detail.state.name}
          roster={detail.state.squad}
          allSkills={skills}
          onRefresh={handleRefresh}
        />
      )}

      {/* Context Hub & Alexandria Modal */}
      {detail && (
        <ContextHubModal
          open={showContextModal}
          onClose={() => setShowContextModal(false)}
          projectId={detail.state.id}
          sources={detail.sources}
          config={detail.config}
          knowledgeBases={knowledgeBases}
          onRefresh={handleRefresh}
        />
      )}

      {/* Governance, Traceability, Baselines & Lessons Modal */}
      {detail && (
        <GovernanceModal
          open={showGovernanceModal}
          onClose={() => setShowGovernanceModal(false)}
          projectId={detail.state.id}
          projectName={detail.state.name}
        />
      )}

      {/* Dev Handoff & Coding Agents Modal */}
      {detail && (
        <HandoffModal
          open={showHandoffModal}
          onClose={() => setShowHandoffModal(false)}
          projectId={detail.state.id}
          projectName={detail.state.name}
          providers={doctor?.providers ?? []}
          onRefresh={handleRefresh}
        />
      )}

      {/* Collaboration, OTP Auth, Votes & Audit Modal */}
      {detail && (
        <CollaborationModal
          open={showCollabModal}
          onClose={() => setShowCollabModal(false)}
          projectId={detail.state.id}
          projectName={detail.state.name}
          artifacts={detail.artifacts}
          decisions={detail.state.decision_log}
        />
      )}

      {/* BYOK Encrypted Vault & .jpack Marketplace Modal */}
      <MarketplaceByokModal
        open={showMarketByokModal}
        onClose={() => setShowMarketByokModal(false)}
        onRefresh={handleRefresh}
      />

      {/* War Room, Advisor & Decision Log Drawer */}
      {detail && (
        <AdvisorDrawer
          open={showAdvisor}
          onClose={() => setShowAdvisor(false)}
          state={detail.state}
          currentStage={selectedStage}
          onRefresh={handleRefresh}
        />
      )}
    </div>
  );
}
