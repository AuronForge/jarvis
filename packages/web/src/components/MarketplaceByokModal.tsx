import { useEffect, useState } from "react";
import { Download, Key, Lock, Package, Trash2, Upload, X } from "lucide-react";
import type { JPackImportResult, MaskedKeyInfo } from "@productforge/shared";
import { api } from "../api";

interface Props {
  open: boolean;
  onClose: () => void;
  onRefresh: () => Promise<void>;
}

export function MarketplaceByokModal({ open, onClose, onRefresh }: Props) {
  const [tab, setTab] = useState<"byok" | "marketplace">("byok");
  const [keys, setKeys] = useState<MaskedKeyInfo[]>([]);
  const [providerId, setProviderId] = useState("api:gemini");
  const [apiKey, setApiKey] = useState("");
  const [packName, setPackName] = useState("auronforge-squad-pack");
  const [importFile, setImportFile] = useState<File | null>(null);
  const [allowCode, setAllowCode] = useState(false);
  const [importRes, setImportRes] = useState<JPackImportResult | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadKeys = async () => {
    setKeys(await api.listByokKeys());
  };

  useEffect(() => {
    if (!open) return;
    setMsg(null);
    setError(null);
    setImportRes(null);
    loadKeys().catch(console.error);
  }, [open]);

  if (!open) return null;

  const handleSaveKey = async () => {
    if (!apiKey.trim()) return;
    setError(null);
    try {
      const info = await api.setByokKey(providerId, apiKey.trim());
      setApiKey("");
      setMsg(`Chave BYOK salva criptografada: ${info.provider_id} (${info.masked_key})`);
      await loadKeys();
      await onRefresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  };

  const handleExportPack = async () => {
    setError(null);
    try {
      const blob = await api.exportJPackBlob(packName.trim() || "jarvis-pack");
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${packName.trim() || "jarvis-pack"}-1.0.0.jpack`;
      a.click();
      URL.revokeObjectURL(url);
      setMsg("Pacote .jpack gerado e baixado com sucesso!");
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  };

  const handleImportPack = async () => {
    if (!importFile) return;
    setError(null);
    try {
      const res = await api.importJPackFile(importFile, allowCode);
      setImportRes(res);
      setImportFile(null);
      await onRefresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4">
      <div className="w-full max-w-3xl rounded-2xl border border-surface-border bg-surface flex flex-col max-h-[90vh]">
        <div className="flex items-center justify-between px-6 py-4 border-b border-surface-border">
          <div className="flex items-center gap-2">
            <Lock className="w-5 h-5 text-amber-400" />
            <div>
              <h3 className="text-base font-semibold text-paper">BYOK Criptografado & Marketplace `.jpack`</h3>
              <p className="text-xs text-fg-muted">
                Gerencie suas chaves de API com criptografia em repouso e compartilhe pacotes de Skills & Playbooks
              </p>
            </div>
          </div>
          <button onClick={onClose} className="text-fg-muted hover:text-paper">
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="flex border-b border-surface-border px-6 pt-2 gap-5">
          <button
            onClick={() => setTab("byok")}
            className={`pb-2.5 text-sm font-medium border-b-2 ${
              tab === "byok" ? "border-amber-500 text-paper" : "border-transparent text-fg-muted"
            }`}
          >
            Cofre BYOK ({keys.length})
          </button>
          <button
            onClick={() => setTab("marketplace")}
            className={`pb-2.5 text-sm font-medium border-b-2 ${
              tab === "marketplace" ? "border-jarvis-500 text-paper" : "border-transparent text-fg-muted"
            }`}
          >
            Marketplace `.jpack`
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-6 space-y-5">
          {msg && <div className="p-3 rounded-lg bg-emerald-950/40 border border-emerald-700/60 text-xs text-emerald-300">{msg}</div>}
          {error && <div className="p-3 rounded-lg bg-rose-950/40 border border-rose-700/60 text-xs text-rose-300">{error}</div>}

          {tab === "byok" ? (
            <>
              <div className="rounded-xl border border-surface-border bg-ink/60 p-4 space-y-3">
                <div className="flex items-center gap-2 text-xs font-semibold text-amber-300">
                  <Key className="w-4 h-4" /> Adicionar / Atualizar Chave BYOK (Encrypt-then-MAC)
                </div>
                <div className="flex flex-wrap gap-2">
                  <select
                    value={providerId}
                    onChange={(e) => setProviderId(e.target.value)}
                    className="rounded-lg bg-surface border border-surface-border px-3 py-1.5 text-xs text-paper"
                  >
                    <option value="api:gemini">api:gemini (Google Gemini)</option>
                    <option value="api:openai">api:openai (OpenAI)</option>
                    <option value="api:anthropic">api:anthropic (Anthropic)</option>
                  </select>
                  <input
                    type="password"
                    value={apiKey}
                    onChange={(e) => setApiKey(e.target.value)}
                    placeholder="Cole sua API Key aqui..."
                    className="flex-1 rounded-lg bg-surface border border-surface-border px-3 py-1.5 text-xs text-paper"
                  />
                  <button
                    onClick={handleSaveKey}
                    className="px-4 py-1.5 rounded-lg bg-amber-600 hover:bg-amber-500 text-xs font-semibold text-paper-fixed"
                  >
                    Salvar no Cofre
                  </button>
                </div>
                <p className="text-[11px] text-fg-muted">
                  As chaves ficam fora da pasta dos projetos (nunca entram em Git nem em ZIPs exportados) e ativam o provedor imediatamente.
                </p>
              </div>

              <div className="space-y-2">
                {keys.length === 0 ? (
                  <p className="text-xs text-fg-muted">Nenhuma chave BYOK cadastrada no cofre ainda.</p>
                ) : (
                  keys.map((k) => (
                    <div key={k.provider_id} className="rounded-lg border border-surface-border bg-ink/50 p-3 text-xs flex justify-between items-center">
                      <div>
                        <span className="font-semibold text-paper">{k.provider_id}</span>
                        <span className="ml-2 font-mono text-emerald-300">{k.masked_key}</span>
                        <span className="ml-2 text-fg-muted">({k.owner_email})</span>
                      </div>
                      <button
                        onClick={async () => {
                          await api.deleteByokKey(k.provider_id);
                          await loadKeys();
                          await onRefresh();
                        }}
                        className="p-1 text-fg-muted hover:text-rose-400"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  ))
                )}
              </div>
            </>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="rounded-xl border border-surface-border bg-ink/60 p-4 space-y-3">
                <div className="flex items-center gap-2 text-xs font-semibold text-jarvis-300">
                  <Package className="w-4 h-4" /> Exportar Pacote `.jpack`
                </div>
                <p className="text-xs text-fg-muted">
                  Empacote todas as suas Skills (`SKILL.md` + `run.py`) e Playbooks (`.yaml`) com manifesto SHA-256 para compartilhar com colegas ou comunidade.
                </p>
                <input
                  value={packName}
                  onChange={(e) => setPackName(e.target.value)}
                  className="w-full rounded-lg bg-surface border border-surface-border px-3 py-1.5 text-xs text-paper"
                />
                <button
                  onClick={handleExportPack}
                  className="w-full inline-flex items-center justify-center gap-1.5 py-2 rounded-lg bg-petrol-700 hover:bg-jarvis-500 text-xs font-semibold text-paper-fixed"
                >
                  <Download className="w-3.5 h-3.5" /> Baixar Pacote .jpack
                </button>
              </div>

              <div className="rounded-xl border border-surface-border bg-ink/60 p-4 space-y-3">
                <div className="flex items-center gap-2 text-xs font-semibold text-emerald-300">
                  <Upload className="w-4 h-4" /> Importar Pacote `.jpack`
                </div>
                <input
                  type="file"
                  accept=".jpack,.zip"
                  onChange={(e) => setImportFile(e.target.files?.[0] ?? null)}
                  className="text-xs text-fg-secondary"
                />
                <label className="flex items-center gap-2 text-[11px] text-fg-secondary">
                  <input type="checkbox" checked={allowCode} onChange={(e) => setAllowCode(e.target.checked)} />
                  Permitir instalação de código Python determinístico (`run.py`) confiável
                </label>
                <button
                  onClick={handleImportPack}
                  disabled={!importFile}
                  className="w-full inline-flex items-center justify-center gap-1.5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 disabled:opacity-40 text-xs font-semibold text-paper-fixed-fixed"
                >
                  <Upload className="w-3.5 h-3.5" /> Validar & Instalar .jpack
                </button>
                {importRes && (
                  <div className="text-xs text-emerald-300 bg-emerald-950/30 border border-emerald-800/50 rounded p-2">
                    {importRes.message}
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
