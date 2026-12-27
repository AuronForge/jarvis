import { useState } from "react";
import { BookOpen, FileUp, Trash2, Upload, X } from "lucide-react";
import type { KnowledgeBaseInfo, ProjectProviderConfig, SourceDocument } from "@productforge/shared";
import { api } from "../api";

interface Props {
  open: boolean;
  onClose: () => void;
  projectId: string;
  sources: SourceDocument[];
  config: ProjectProviderConfig;
  knowledgeBases: KnowledgeBaseInfo[];
  onRefresh: () => Promise<void>;
}

export function ContextHubModal({
  open,
  onClose,
  projectId,
  sources,
  config,
  knowledgeBases,
  onRefresh,
}: Props) {
  const [file, setFile] = useState<File | null>(null);
  const [notes, setNotes] = useState("");
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!open) return null;

  const handleUpload = async () => {
    if (!file) return;
    setUploading(true);
    setError(null);
    try {
      await api.uploadSource(projectId, file, notes);
      setFile(null);
      setNotes("");
      await onRefresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setUploading(false);
    }
  };

  const toggleKB = async (kbId: string) => {
    const active = config.alexandria_kbs.includes(kbId);
    const nextKbs = active
      ? config.alexandria_kbs.filter((k) => k !== kbId)
      : [...config.alexandria_kbs, kbId];
    await api.updateConfig(projectId, { ...config, alexandria_kbs: nextKbs });
    await onRefresh();
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4">
      <div className="w-full max-w-3xl rounded-2xl border border-surface-border bg-surface flex flex-col max-h-[90vh]">
        <div className="flex items-center justify-between px-6 py-4 border-b border-surface-border">
          <div className="flex items-center gap-2">
            <FileUp className="w-5 h-5 text-jarvis-500" />
            <div>
              <h3 className="text-base font-semibold text-paper">Context Hub & Alexandria (Knowledge Bases)</h3>
              <p className="text-xs text-fg-muted">
                Anexe PDFs, DOCX, RFPs, transcrições/áudios e prints — citados automaticamente como [SRC-XX] e [KB-XX]
              </p>
            </div>
          </div>
          <button onClick={onClose} className="text-fg-muted hover:text-paper">
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          {/* Upload box */}
          <div className="rounded-xl border border-surface-border bg-ink/60 p-4 space-y-3">
            <h4 className="text-xs font-semibold uppercase tracking-wider text-jarvis-300">
              Anexar Insumo Multimodal ao Projeto
            </h4>
            <div className="flex flex-wrap gap-2 items-center">
              <input
                type="file"
                accept=".pdf,.docx,.md,.txt,.csv,.json,.png,.jpg,.jpeg,.webp,.mp3,.wav,.m4a"
                onChange={(e) => setFile(e.target.files?.[0] ?? null)}
                className="text-xs text-fg-secondary file:mr-3 file:px-3 file:py-1.5 file:rounded-lg file:border-0 file:bg-surface-elevated file:text-paper hover:file:bg-petrol-700"
              />
            </div>
            <input
              type="text"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Notas opcionais (ex: RFP enviada pelo cliente, print do fluxo de login atual...)"
              className="w-full rounded-lg bg-surface border border-surface-border px-3 py-1.5 text-xs text-paper"
            />
            {error && <p className="text-xs text-rose-400">{error}</p>}
            <button
              onClick={handleUpload}
              disabled={!file || uploading}
              className="inline-flex items-center gap-1.5 px-4 py-1.5 rounded-lg bg-petrol-700 hover:bg-jarvis-500 disabled:opacity-50 text-xs font-semibold text-paper-fixed"
            >
              <Upload className="w-3.5 h-3.5" /> {uploading ? "Processando..." : "Ingerir no Context Hub"}
            </button>
          </div>

          {/* Sources list */}
          <div className="space-y-2">
            <h4 className="text-xs font-semibold uppercase tracking-wider text-fg-muted">
              Insumos Ingeridos ({sources.length})
            </h4>
            {sources.length === 0 ? (
              <p className="text-xs text-fg-muted">Nenhum anexo ainda.</p>
            ) : (
              sources.map((s) => (
                <div
                  key={s.id}
                  className="rounded-lg border border-surface-border bg-ink/50 p-3 flex items-start justify-between gap-3"
                >
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-mono text-jarvis-500">[{s.id}]</span>
                      <span className="text-xs font-semibold text-paper truncate">{s.filename}</span>
                      <span className="px-1.5 py-0.5 rounded bg-surface-elevated text-[10px] text-fg-secondary uppercase">
                        {s.kind}
                      </span>
                    </div>
                    <p className="text-[11px] text-fg-muted mt-1">{s.summary}</p>
                  </div>
                  <button
                    onClick={async () => {
                      await api.deleteSource(projectId, s.id);
                      await onRefresh();
                    }}
                    className="p-1.5 text-fg-muted hover:text-rose-400"
                    title="Remover anexo"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              ))
            )}
          </div>

          {/* Alexandria Knowledge Bases */}
          <div className="space-y-2 border-t border-surface-border pt-4">
            <div className="flex items-center gap-2">
              <BookOpen className="w-4 h-4 text-amber-400" />
              <h4 className="text-xs font-semibold uppercase tracking-wider text-amber-300">
                Alexandria · Knowledge Bases Conectadas ({config.alexandria_kbs.length})
              </h4>
            </div>
            {knowledgeBases.length === 0 ? (
              <p className="text-xs text-fg-muted">
                Adicione arquivos <code>.md</code> na pasta <code>knowledge/</code> ou configure <code>ALEXANDRIA_API_URL</code>.
              </p>
            ) : (
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                {knowledgeBases.map((kb) => {
                  const selected = config.alexandria_kbs.includes(kb.id);
                  return (
                    <button
                      key={kb.id}
                      onClick={() => toggleKB(kb.id)}
                      className={`text-left p-3 rounded-lg border transition ${
                        selected
                          ? "border-amber-500/70 bg-amber-950/30"
                          : "border-surface-border bg-ink/50 hover:border-surface-border"
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-xs font-semibold text-paper truncate">{kb.title}</span>
                        <span className="text-[10px] uppercase px-1.5 py-0.5 rounded bg-surface-elevated text-fg-secondary">
                          {kb.source}
                        </span>
                      </div>
                      <p className="text-[11px] text-fg-muted mt-1 line-clamp-2">{kb.summary}</p>
                    </button>
                  );
                })}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
