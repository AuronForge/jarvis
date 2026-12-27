import { STAGE_LABELS, STAGE_SEQUENCE, type ProjectState, type StageName, type StageStatus } from "@productforge/shared";
import { AlertCircle, CheckCircle2, Clock, Diamond, FastForward, HelpCircle, Loader2, Lock } from "lucide-react";

interface Props {
  state: ProjectState;
  selectedStage: StageName;
  onSelect: (stage: StageName) => void;
}

function statusBadge(status: StageStatus) {
  switch (status) {
    case "approved":
      return {
        icon: <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0" />,
        text: "◆ Aprovado",
        cls: "border-emerald-500/45 bg-emerald-500/10",
      };
    case "skipped":
      return {
        icon: <FastForward className="w-3.5 h-3.5 text-fg-muted shrink-0" />,
        text: "» Pulada",
        cls: "border-surface-border bg-surface/60 opacity-75",
      };
    case "awaiting_approval":
      return {
        icon: <Diamond className="w-3.5 h-3.5 text-forge-gold fill-forge-gold shrink-0" />,
        text: "◆ Gate pronto",
        cls: "border-forge-gold/60 bg-forge-gold/10",
      };
    case "awaiting_clarification":
      return {
        icon: <HelpCircle className="w-3.5 h-3.5 text-jarvis-300 shrink-0" />,
        text: "○ Perguntas",
        cls: "border-jarvis-500/50 bg-jarvis-500/10",
      };
    case "running":
      return {
        icon: <Loader2 className="w-3.5 h-3.5 text-jarvis-300 animate-spin shrink-0" />,
        text: "Executando",
        cls: "border-jarvis-500/70 bg-petrol-900/50",
      };
    case "failed":
      return {
        icon: <AlertCircle className="w-3.5 h-3.5 text-red-400 shrink-0" />,
        text: "✕ Revisão",
        cls: "border-red-500/55 bg-red-500/10",
      };
    case "pending":
      return {
        icon: <Clock className="w-3.5 h-3.5 text-jarvis-300 shrink-0" />,
        text: "○ Pronto",
        cls: "border-surface-border bg-surface",
      };
    default:
      return {
        icon: <Lock className="w-3.5 h-3.5 text-[#647286] shrink-0" />,
        text: "Bloqueado",
        cls: "border-surface-border/60 bg-ink/70 opacity-60",
      };
  }
}

export function PipelineBar({ state, selectedStage, onSelect }: Props) {
  return (
    <div className="grid grid-cols-2 sm:grid-cols-4 xl:grid-cols-8 gap-2">
      {STAGE_SEQUENCE.map((stage) => {
        const rec = state.stages[stage];
        if (!rec) return null;
        const badge = statusBadge(rec.status);
        const active = selectedStage === stage;
        const scoreColor =
          rec.quality_score == null
            ? ""
            : rec.quality_score >= 80
              ? "text-emerald-400"
              : rec.quality_score >= 50
                ? "text-amber-400"
                : "text-red-400";
        return (
          <button
            key={stage}
            onClick={() => onSelect(stage)}
            className={`text-left p-2.5 rounded-[10px] border transition ${badge.cls} ${
              active ? "ring-2 ring-jarvis-300 border-jarvis-300" : "hover:border-jarvis-500/70"
            }`}
          >
            <div className="flex items-center justify-between gap-1.5 mb-1">
              <span className="text-[11px] font-semibold text-paper truncate">{STAGE_LABELS[stage]}</span>
              {badge.icon}
            </div>
            <div className="flex items-center justify-between text-[10px] text-fg-muted font-mono">
              <span>{badge.text}</span>
              {rec.quality_score != null ? (
                <span className={`${scoreColor} font-semibold`}>{rec.quality_score}</span>
              ) : rec.version > 0 ? (
                <span>v{rec.version}</span>
              ) : null}
            </div>
          </button>
        );
      })}
    </div>
  );
}
