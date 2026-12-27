import { useEffect, useId, useState } from "react";
import mermaid from "mermaid";

mermaid.initialize({
  startOnLoad: false,
  theme: "base",
  themeVariables: {
    darkMode: true,
    background: "#101419",
    primaryColor: "#0b3a50",
    primaryTextColor: "#f5f6f8",
    primaryBorderColor: "#00a6e2",
    lineColor: "#71d1f6",
    secondaryColor: "#171e26",
    tertiaryColor: "#202c3b",
    noteBkgColor: "#202c3b",
    noteTextColor: "#ffc400",
    noteBorderColor: "#ffc400",
    fontFamily: "Inter, system-ui, sans-serif",
  },
  securityLevel: "loose",
});

export function MermaidBlock({ code }: { code: string }) {
  const uniqueId = useId().replace(/:/g, "");
  const [svg, setSvg] = useState<string>("");
  const [error, setError] = useState<string | null>(null);
  const [showRaw, setShowRaw] = useState(false);

  useEffect(() => {
    let active = true;
    setError(null);
    mermaid
      .render(`mmd_${uniqueId}_${Date.now()}`, code)
      .then((res) => {
        if (active) setSvg(res.svg);
      })
      .catch((err) => {
        if (active) setError(err instanceof Error ? err.message : String(err));
      });
    return () => {
      active = false;
    };
  }, [code, uniqueId]);

  return (
    <div className="my-4 rounded-[10px] border border-surface-border bg-surface overflow-hidden">
      <div className="flex items-center justify-between px-3 py-2 border-b border-surface-border bg-surface-elevated/70">
        <span className="text-xs font-mono font-medium text-jarvis-300">Diagrama Mermaid</span>
        <button
          onClick={() => setShowRaw((v) => !v)}
          className="text-xs text-fg-muted hover:text-paper transition"
        >
          {showRaw ? "Ver diagrama" : "Ver código"}
        </button>
      </div>
      {showRaw || error ? (
        <div className="p-3">
          {error && <p className="text-xs text-forge-gold mb-2">Prévia indisponível ({error}). Código:</p>}
          <pre className="text-xs text-paper font-mono overflow-x-auto">{code}</pre>
        </div>
      ) : (
        <div
          className="p-4 overflow-x-auto flex justify-center bg-ink/80 jarvis-blueprint-grid"
          dangerouslySetInnerHTML={{ __html: svg }}
        />
      )}
    </div>
  );
}
