import { useEffect, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import {
  Check,
  Copy,
  Download,
  Edit3,
  ExternalLink,
  FileSpreadsheet,
  FileText,
  GitBranch,
  GitCompare,
  Package,
  Save,
  Sparkles,
} from "lucide-react";
import type { ArtifactDiffResponse, ArtifactFileInfo, SpreadsheetPreview } from "@productforge/shared";
import { api } from "../api";
import { MermaidBlock } from "./MermaidBlock";

interface Props {
  projectId: string;
  artifact: ArtifactFileInfo;
}

export function ArtifactViewer({ projectId, artifact }: Props) {
  const [textContent, setTextContent] = useState<string>("");
  const [editDraft, setEditDraft] = useState<string>("");
  const [mode, setMode] = useState<"preview" | "edit" | "diff">("preview");
  const [diffData, setDiffData] = useState<ArtifactDiffResponse | null>(null);
  const [tableData, setTableData] = useState<SpreadsheetPreview | null>(null);
  const [activeSheet, setActiveSheet] = useState(0);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  // Surgical section chat state
  const [showSectionChat, setShowSectionChat] = useState(false);
  const [selectedSnippet, setSelectedSnippet] = useState("");
  const [sectionInstruction, setSectionInstruction] = useState("");
  const [refiningSection, setRefiningSection] = useState(false);

  const isTextEditable =
    artifact.kind === "markdown" ||
    artifact.kind === "mermaid" ||
    artifact.kind === "sequencediagram" ||
    artifact.kind === "html" ||
    artifact.kind === "yaml" ||
    artifact.kind === "sql" ||
    artifact.kind === "json";

  useEffect(() => {
    let active = true;
    setError(null);
    setStatusMsg(null);
    setMode("preview");
    setTextContent("");
    setEditDraft("");
    setTableData(null);
    setDiffData(null);
    setActiveSheet(0);

    if (isTextEditable) {
      setLoading(true);
      api
        .readArtifactText(projectId, artifact.relative_path)
        .then((res) => {
          if (active) {
            setTextContent(res.content);
            setEditDraft(res.content);
          }
        })
        .catch((err) => {
          if (active) setError(err instanceof Error ? err.message : String(err));
        })
        .finally(() => {
          if (active) setLoading(false);
        });
    } else if (artifact.kind === "xlsx" || artifact.kind === "csv") {
      setLoading(true);
      api
        .readArtifactTable(projectId, artifact.relative_path)
        .then((res) => {
          if (active) setTableData(res);
        })
        .catch((err) => {
          if (active) setError(err instanceof Error ? err.message : String(err));
        })
        .finally(() => {
          if (active) setLoading(false);
        });
    }

    return () => {
      active = false;
    };
  }, [projectId, artifact.relative_path, artifact.kind, isTextEditable]);

  const handleSaveInline = async () => {
    setSaving(true);
    setError(null);
    try {
      const res = await api.saveArtifactText(projectId, artifact.relative_path, editDraft, "Edição inline na Web UI");
      setTextContent(editDraft);
      setMode("preview");
      setStatusMsg(`Salvo como versão v${res.version} (snapshot gravado para Diff).`);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setSaving(false);
    }
  };

  const handleOpenDiff = async () => {
    setMode("diff");
    setError(null);
    try {
      const d = await api.diffArtifact(projectId, artifact.relative_path);
      setDiffData(d);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  };

  const handleRefineSection = async () => {
    if (!selectedSnippet.trim() || !sectionInstruction.trim()) return;
    setRefiningSection(true);
    setError(null);
    try {
      const res = await api.refineArtifactSection(
        projectId,
        artifact.relative_path,
        selectedSnippet,
        sectionInstruction
      );
      setTextContent(res.content);
      setEditDraft(res.content);
      setStatusMsg(`Trecho atualizado (v${res.version}): ${res.change_summary}`);
      setSelectedSnippet("");
      setSectionInstruction("");
      setShowSectionChat(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setRefiningSection(false);
    }
  };

  const handleCopy = async () => {
    await navigator.clipboard.writeText(textContent);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const downloadHref = api.downloadUrl(projectId, artifact.relative_path);

  return (
    <div className="rounded-xl border border-surface-border bg-surface/60 overflow-hidden">
      <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-3 border-b border-surface-border bg-surface">
        <div className="flex items-center gap-2 min-w-0">
          {artifact.kind === "xlsx" || artifact.kind === "csv" ? (
            <FileSpreadsheet className="w-4 h-4 text-emerald-400 shrink-0" />
          ) : artifact.kind === "mermaid" || artifact.kind === "sequencediagram" ? (
            <GitBranch className="w-4 h-4 text-jarvis-500 shrink-0" />
          ) : artifact.kind === "zip" ? (
            <Package className="w-4 h-4 text-amber-400 shrink-0" />
          ) : (
            <FileText className="w-4 h-4 text-jarvis-500 shrink-0" />
          )}
          <span className="text-sm font-medium text-paper truncate">{artifact.relative_path}</span>
          <span className="text-xs text-fg-muted">({(artifact.size_bytes / 1024).toFixed(1)} KB)</span>
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          {isTextEditable && (
            <>
              <button
                onClick={() => setMode(mode === "edit" ? "preview" : "edit")}
                className={`inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-medium transition ${
                  mode === "edit" ? "bg-petrol-700 text-paper-fixed" : "bg-surface-elevated text-paper hover:bg-surface-elevated"
                }`}
              >
                <Edit3 className="w-3.5 h-3.5" /> {mode === "edit" ? "Visualizar" : "Editar inline"}
              </button>
              <button
                onClick={() => setShowSectionChat((v) => !v)}
                className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-surface-elevated hover:bg-surface-elevated text-xs font-medium text-jarvis-200 transition"
              >
                <Sparkles className="w-3.5 h-3.5" /> Ajustar trecho
              </button>
              <button
                onClick={handleOpenDiff}
                className={`inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-medium transition ${
                  mode === "diff" ? "bg-amber-600 text-paper-fixed" : "bg-surface-elevated text-paper hover:bg-surface-elevated"
                }`}
              >
                <GitCompare className="w-3.5 h-3.5" /> Diff
              </button>
            </>
          )}
          {artifact.kind === "sequencediagram" && (
            <>
              <button
                onClick={handleCopy}
                className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-petrol-700 hover:bg-jarvis-500 text-xs font-medium text-paper-fixed transition"
              >
                {copied ? <Check className="w-3.5 h-3.5" /> : <Copy className="w-3.5 h-3.5" />}
                {copied ? "Copiado!" : "Copiar p/ sequencediagram.org"}
              </button>
              <a
                href="https://sequencediagram.org/"
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border border-surface-border hover:border-jarvis-500/60 text-xs text-paper transition"
              >
                Abrir site <ExternalLink className="w-3.5 h-3.5" />
              </a>
            </>
          )}
          <a
            href={downloadHref}
            download={artifact.name}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-surface-elevated hover:bg-surface-elevated text-xs font-medium text-paper transition"
          >
            <Download className="w-3.5 h-3.5" /> Baixar
          </a>
        </div>
      </div>

      {showSectionChat && isTextEditable && (
        <div className="px-4 py-3 border-b border-surface-border bg-petrol-950/30 space-y-2">
          <p className="text-xs font-semibold text-jarvis-300">
            Chat Contextual por Trecho — cole uma frase/parágrafo exato do artefato para refinamento cirúrgico:
          </p>
          <textarea
            rows={2}
            value={selectedSnippet}
            onChange={(e) => setSelectedSnippet(e.target.value)}
            placeholder="Cole aqui o trecho exato que deseja alterar..."
            className="w-full rounded-lg bg-ink border border-surface-border px-3 py-1.5 text-xs text-paper"
          />
          <div className="flex gap-2">
            <input
              type="text"
              value={sectionInstruction}
              onChange={(e) => setSectionInstruction(e.target.value)}
              placeholder="Instrução (ex: tornar mais objetivo e adicionar meta numérica)"
              className="flex-1 rounded-lg bg-ink border border-surface-border px-3 py-1.5 text-xs text-paper"
            />
            <button
              onClick={handleRefineSection}
              disabled={refiningSection || !selectedSnippet.trim() || !sectionInstruction.trim()}
              className="px-3.5 py-1.5 rounded-lg bg-petrol-700 hover:bg-jarvis-500 disabled:opacity-50 text-xs font-semibold text-paper-fixed"
            >
              {refiningSection ? "Refinando..." : "Aplicar ajuste"}
            </button>
          </div>
        </div>
      )}

      <div className="p-4">
        {statusMsg && (
          <div className="mb-3 px-3 py-2 rounded-lg bg-emerald-950/40 border border-emerald-800/60 text-xs text-emerald-300">
            {statusMsg}
          </div>
        )}
        {loading && <p className="text-sm text-fg-muted">Carregando prévia...</p>}
        {error && <p className="text-sm text-rose-400">Erro: {error}</p>}

        {!loading && !error && isTextEditable && mode === "edit" && (
          <div className="space-y-3">
            <textarea
              rows={20}
              value={editDraft}
              onChange={(e) => setEditDraft(e.target.value)}
              className="w-full rounded-lg bg-ink border border-surface-border p-3 text-xs font-mono text-paper focus:outline-none focus:border-jarvis-500"
            />
            <div className="flex justify-end gap-2">
              <button
                onClick={() => {
                  setEditDraft(textContent);
                  setMode("preview");
                }}
                className="px-3 py-1.5 rounded-lg text-xs text-fg-secondary hover:bg-surface-elevated"
              >
                Cancelar
              </button>
              <button
                onClick={handleSaveInline}
                disabled={saving}
                className="inline-flex items-center gap-1.5 px-4 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-semibold text-paper-fixed-fixed"
              >
                <Save className="w-3.5 h-3.5" /> {saving ? "Salvando..." : "Salvar Nova Versão"}
              </button>
            </div>
          </div>
        )}

        {!loading && !error && isTextEditable && mode === "diff" && (
          <div className="space-y-2">
            {diffData?.diff ? (
              <>
                <p className="text-xs text-fg-muted">
                  Comparando <strong>v{diffData.from_version}</strong> → <strong>v{diffData.to_version}</strong> (
                  {diffData.versions.length} snapshot(s) salvo(s)):
                </p>
                <pre className="p-3 rounded-lg bg-ink border border-surface-border text-xs font-mono overflow-x-auto">
                  {diffData.diff.split("\n").map((ln, idx) => (
                    <div
                      key={idx}
                      className={
                        ln.startsWith("+") && !ln.startsWith("+++")
                          ? "text-emerald-300 bg-emerald-950/40"
                          : ln.startsWith("-") && !ln.startsWith("---")
                            ? "text-rose-300 bg-rose-950/40"
                            : "text-fg-muted"
                      }
                    >
                      {ln}
                    </div>
                  ))}
                </pre>
              </>
            ) : (
              <p className="text-xs text-fg-muted">
                Ainda há menos de 2 versões registradas para gerar Diff. Edite inline ou refine a etapa para comparar.
              </p>
            )}
          </div>
        )}

        {!loading && !error && mode === "preview" && artifact.kind === "markdown" && (
          <div className="markdown-body">
            <ReactMarkdown
              remarkPlugins={[remarkGfm]}
              components={{
                code({ className, children, ...props }) {
                  const match = /language-(\w+)/.exec(className || "");
                  const raw = String(children).replace(/\n$/, "");
                  if (match && match[1] === "mermaid") return <MermaidBlock code={raw} />;
                  return (
                    <code className={className} {...props}>
                      {children}
                    </code>
                  );
                },
              }}
            >
              {textContent}
            </ReactMarkdown>
          </div>
        )}

        {!loading && !error && mode === "preview" && artifact.kind === "mermaid" && textContent && (
          <MermaidBlock code={textContent} />
        )}

        {!loading && !error && mode === "preview" && artifact.kind === "sequencediagram" && (
          <div>
            <p className="text-xs text-fg-muted mb-2">
              Sintaxe textual compatível diretamente com <strong>sequencediagram.org</strong>:
            </p>
            <pre className="p-4 rounded-lg bg-ink border border-surface-border text-xs text-emerald-200 font-mono overflow-x-auto whitespace-pre">
              {textContent}
            </pre>
          </div>
        )}

        {!loading && !error && mode === "preview" && artifact.kind === "html" && (
          <div className="space-y-2">
            <div className="flex items-center justify-between text-xs text-fg-muted">
              <span>
                Protótipo Interativo em <strong>iframe sandbox isolado</strong> (compatível com Modo Apresentação na Minerva):
              </span>
              <button
                onClick={handleCopy}
                className="inline-flex items-center gap-1 px-2 py-1 rounded bg-surface-elevated hover:bg-surface-elevated text-paper"
              >
                {copied ? <Check className="w-3 h-3" /> : <Copy className="w-3 h-3" />} {copied ? "HTML Copiado" : "Copiar HTML"}
              </button>
            </div>
            <iframe
              title={artifact.name}
              sandbox="allow-scripts"
              srcDoc={textContent}
              className="w-full h-[560px] rounded-xl border border-surface-border bg-ink"
            />
          </div>
        )}

        {!loading &&
          !error &&
          mode === "preview" &&
          (artifact.kind === "yaml" || artifact.kind === "sql" || artifact.kind === "json") && (
            <div className="space-y-2">
              <div className="flex items-center justify-between text-xs text-fg-muted">
                <span>Contrato executável ({artifact.kind.toUpperCase()}):</span>
                <button
                  onClick={handleCopy}
                  className="inline-flex items-center gap-1 px-2 py-1 rounded bg-surface-elevated hover:bg-surface-elevated text-paper"
                >
                  {copied ? <Check className="w-3 h-3" /> : <Copy className="w-3 h-3" />} {copied ? "Copiado!" : "Copiar código"}
                </button>
              </div>
              <pre className="p-4 rounded-lg bg-ink border border-surface-border text-xs text-jarvis-200 font-mono overflow-x-auto whitespace-pre">
                {textContent}
              </pre>
            </div>
          )}

        {!loading && !error && tableData && (
          <div>
            {tableData.sheets.length > 1 && (
              <div className="flex flex-wrap gap-1.5 mb-3">
                {tableData.sheets.map((sh, idx) => (
                  <button
                    key={sh.name}
                    onClick={() => setActiveSheet(idx)}
                    className={`px-3 py-1 rounded-lg text-xs font-medium transition ${
                      idx === activeSheet
                        ? "bg-emerald-600 text-paper-fixed-fixed"
                        : "bg-surface-elevated text-fg-secondary hover:bg-surface-elevated"
                    }`}
                  >
                    {sh.name}
                  </button>
                ))}
              </div>
            )}
            <div className="overflow-x-auto rounded-lg border border-surface-border">
              <table className="w-full text-xs text-left border-collapse">
                <tbody>
                  {(tableData.sheets[activeSheet]?.rows ?? []).map((row, rIdx) => (
                    <tr
                      key={rIdx}
                      className={
                        rIdx === 0
                          ? "bg-surface-elevated text-paper font-semibold"
                          : rIdx % 2 === 1
                            ? "bg-ink/50 text-fg-secondary"
                            : "bg-surface/40 text-fg-secondary"
                      }
                    >
                      {row.map((cell, cIdx) => (
                        <td
                          key={cIdx}
                          className="px-3 py-2 border border-surface-border whitespace-pre-wrap align-top max-w-xs"
                        >
                          {cell}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {!loading &&
          !error &&
          (artifact.kind === "pdf" || artifact.kind === "docx" || artifact.kind === "zip" || artifact.kind === "other") && (
            <div className="flex flex-col items-center justify-center py-8 text-center">
              <p className="text-sm text-fg-secondary mb-3">
                Arquivo pronto para download ({artifact.name} · {artifact.kind.toUpperCase()}).
              </p>
              <a
                href={downloadHref}
                download={artifact.name}
                className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-petrol-700 hover:bg-jarvis-500 text-sm font-medium text-paper-fixed transition"
              >
                <Download className="w-4 h-4" /> Baixar {artifact.name}
              </a>
            </div>
          )}
      </div>
    </div>
  );
}
