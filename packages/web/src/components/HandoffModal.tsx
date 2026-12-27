import { useEffect, useState } from "react";
import { Code2, GitBranch, Loader2, Play, Rocket, Terminal, X } from "lucide-react";
import type { CodingTaskExecutionResult, HandoffManifest, ProviderStatus } from "@productforge/shared";
import { api } from "../api";

interface Props {
  open: boolean;
  onClose: () => void;
  projectId: string;
  projectName: string;
  providers: ProviderStatus[];
  onRefresh: () => Promise<void>;
}

export function HandoffModal({ open, onClose, projectId, projectName, providers, onRefresh }: Props) {
  const [manifest, setManifest] = useState<HandoffManifest | null>(null);
  const [targetRepo, setTargetRepo] = useState("");
  const [testCmd, setTestCmd] = useState("");
  const [codingProvider, setCodingProvider] = useState("cli:claude");
  const [busy, setBusy] = useState(false);
  const [lastExec, setLastExec] = useState<CodingTaskExecutionResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    api
      .getHandoff(projectId)
      .then((res) => {
        if (res && res.tasks && res.tasks.length > 0) setManifest(res);
      })
      .catch(() => {});
  }, [open, projectId]);

  if (!open) return null;

  const handleGenerate = async () => {
    setBusy(true);
    setError(null);
    try {
      const m = await api.generateHandoff(projectId, targetRepo.trim() || undefined);
      setManifest(m);
      await onRefresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  };

  const handleRunTask = async (taskId: string, dryRun: boolean) => {
    setBusy(true);
    setError(null);
    try {
      const res = await api.executeCodingTask(projectId, {
        task_id: taskId,
        provider: codingProvider,
        target_repo_path: targetRepo.trim() || undefined,
        test_command: testCmd.trim() || undefined,
        dry_run: dryRun,
      });
      setLastExec(res);
      const updated = await api.getHandoff(projectId);
      if (updated && updated.tasks) setManifest(updated);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4">
      <div className="w-full max-w-4xl rounded-2xl border border-surface-border bg-surface flex flex-col max-h-[92vh]">
        <div className="flex items-center justify-between px-6 py-4 border-b border-surface-border">
          <div className="flex items-center gap-2">
            <Code2 className="w-5 h-5 text-jarvis-500" />
            <div>
              <h3 className="text-base font-semibold text-paper">Dev Handoff & Coding Agents — {projectName}</h3>
              <p className="text-xs text-fg-muted">
                Gera CLAUDE.md, AGENTS.md, specs/ e tasks/ em ordem topológica + executa tasks em branches isoladas
              </p>
            </div>
          </div>
          <button onClick={onClose} className="text-fg-muted hover:text-paper">
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-6 space-y-5">
          <div className="rounded-xl border border-surface-border bg-ink/60 p-4 space-y-3">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-2.5">
              <input
                value={targetRepo}
                onChange={(e) => setTargetRepo(e.target.value)}
                placeholder="Caminho opcional do repositório Git alvo..."
                className="md:col-span-2 rounded-lg bg-surface border border-surface-border px-3 py-1.5 text-xs text-paper"
              />
              <select
                value={codingProvider}
                onChange={(e) => setCodingProvider(e.target.value)}
                className="rounded-lg bg-surface border border-surface-border px-3 py-1.5 text-xs text-paper"
              >
                {providers.map((p) => (
                  <option key={p.provider_id} value={p.provider_id}>
                    {p.provider_id} {p.available ? "" : "(off)"}
                  </option>
                ))}
              </select>
            </div>
            <div className="flex flex-wrap gap-2 items-center justify-between">
              <input
                value={testCmd}
                onChange={(e) => setTestCmd(e.target.value)}
                placeholder="Comando de teste opcional pós-task (ex: pytest ou npm test)"
                className="flex-1 rounded-lg bg-surface border border-surface-border px-3 py-1.5 text-xs text-paper"
              />
              <button
                onClick={handleGenerate}
                disabled={busy}
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-petrol-700 hover:bg-jarvis-500 disabled:opacity-50 text-xs font-semibold text-paper-fixed"
              >
                {busy ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Rocket className="w-3.5 h-3.5" />}
                Gerar Pacote Dev-Ready (CLAUDE.md + AGENTS.md + Tasks)
              </button>
            </div>
            {error && <p className="text-xs text-rose-400">{error}</p>}
          </div>

          {lastExec && (
            <div className="rounded-xl border border-emerald-700/60 bg-emerald-950/20 p-4 text-xs space-y-2">
              <div className="flex items-center justify-between">
                <span className="font-semibold text-emerald-300">
                  [{lastExec.status.toUpperCase()}] {lastExec.task_id} · {lastExec.branch_name}
                </span>
                <span className="font-mono text-fg-muted">{lastExec.provider}</span>
              </div>
              <p className="text-paper">{lastExec.message}</p>
              <code className="block p-2 rounded bg-ink text-jarvis-300 font-mono overflow-x-auto">
                {lastExec.command_preview}
              </code>
            </div>
          )}

          {manifest && manifest.tasks.length > 0 ? (
            <div className="space-y-2.5">
              <div className="flex items-center justify-between text-xs text-fg-muted">
                <span>
                  Fila Topológica ({manifest.tasks.length} tasks • {manifest.files.length} arquivos em{" "}
                  <code>{manifest.handoff_dir}</code>)
                </span>
                {manifest.exported_to_repo && <span className="text-emerald-400">Exportado: {manifest.exported_to_repo}</span>}
              </div>

              {manifest.tasks.map((t) => (
                <div
                  key={t.task_id}
                  className="rounded-xl border border-surface-border bg-ink/60 p-3.5 flex flex-wrap items-center justify-between gap-3"
                >
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-mono font-bold text-jarvis-300">{t.task_id}</span>
                      <span className="px-1.5 py-0.5 rounded bg-surface-elevated text-[10px] text-jarvis-300">{t.specialty}</span>
                      <span className="text-xs font-semibold text-paper truncate">{t.title}</span>
                    </div>
                    <div className="flex items-center gap-3 text-[11px] text-fg-muted mt-1">
                      <span className="inline-flex items-center gap-1">
                        <GitBranch className="w-3 h-3" /> {t.branch_name}
                      </span>
                      <span>Story: {t.story_id}</span>
                      <span>Deps: {t.dependencies.join(", ") || "Nenhuma"}</span>
                      <span className="uppercase text-emerald-300">{t.status}</span>
                    </div>
                  </div>

                  <div className="flex items-center gap-1.5">
                    <button
                      onClick={() => handleRunTask(t.task_id, true)}
                      disabled={busy}
                      className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-surface-elevated hover:bg-surface-elevated text-xs text-paper"
                    >
                      <Terminal className="w-3.5 h-3.5" /> Dry-Run
                    </button>
                    <button
                      onClick={() => handleRunTask(t.task_id, false)}
                      disabled={busy || !targetRepo.trim()}
                      title={!targetRepo.trim() ? "Informe o caminho do repositório alvo acima" : "Executar na branch isolada"}
                      className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 disabled:opacity-40 text-xs font-semibold text-paper-fixed-fixed"
                    >
                      <Play className="w-3.5 h-3.5" /> Executar
                    </button>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-xs text-fg-muted">
              Clique em <strong>Gerar Pacote Dev-Ready</strong> para criar <code>CLAUDE.md</code>,{" "}
              <code>AGENTS.md</code>, <code>specs/</code> e as tasks ordenadas por dependência.
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
