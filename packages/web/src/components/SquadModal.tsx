import { useState } from "react";
import { Bot, Cpu, User, UserCheck, Users, X } from "lucide-react";
import type { SeatMode, SkillDefinition, SquadRoster } from "@productforge/shared";
import { api } from "../api";

interface Props {
  open: boolean;
  onClose: () => void;
  projectId: string;
  projectName: string;
  roster: SquadRoster;
  allSkills: SkillDefinition[];
  onRefresh: () => Promise<void>;
}

const MODES: Array<{ value: SeatMode; label: string; cls: string }> = [
  { value: "agent", label: "[agent]", cls: "bg-petrol-700 text-paper-fixed border-jarvis-300" },
  { value: "hybrid", label: "[hybrid]", cls: "bg-forge-gold text-ink-fixed border-forge-gold-hover font-semibold" },
  { value: "human", label: "[human]", cls: "bg-emerald-600 text-paper-fixed border-emerald-400" },
  { value: "off", label: "[off]", cls: "bg-surface-elevated text-fg-muted border-surface-border" },
];

export function SquadModal({ open, onClose, projectId, projectName, roster, allSkills, onRefresh }: Props) {
  const [draft, setDraft] = useState<SquadRoster>(roster);
  const [saving, setSaving] = useState(false);

  if (!open) return null;

  const areas = Array.from(new Set(draft.seats.map((s) => s.area)));

  const setSeatMode = (roleId: string, mode: SeatMode) => {
    setDraft({
      seats: draft.seats.map((s) => (s.role_id === roleId ? { ...s, mode } : s)),
    });
  };

  const setHumanOwner = (roleId: string, owner: string) => {
    setDraft({
      seats: draft.seats.map((s) => (s.role_id === roleId ? { ...s, human_owner: owner } : s)),
    });
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      await api.updateSquad(projectId, draft);
      await onRefresh();
      onClose();
    } finally {
      setSaving(false);
    }
  };

  const activeCount = draft.seats.filter((s) => s.mode === "agent" || s.mode === "hybrid").length;
  const humanCount = draft.seats.filter((s) => s.mode === "human").length;
  const skillById = new Map(allSkills.map((sk) => [sk.id, sk]));

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 backdrop-blur-sm p-4">
      <div className="w-full max-w-4xl rounded-[14px] border border-surface-border bg-surface flex flex-col max-h-[90vh] shadow-2xl">
        <div className="flex items-center justify-between px-6 py-4 border-b border-surface-border">
          <div className="flex items-center gap-2.5">
            <Users className="w-5 h-5 text-jarvis-300" />
            <div>
              <h3 className="text-base font-semibold text-paper">Time Híbrido — {projectName}</h3>
              <p className="text-xs text-fg-muted font-mono">
                {activeCount} IA/híbrida(s) • {humanCount} humana(s) • {draft.seats.length} especialidades
              </p>
            </div>
          </div>
          <button onClick={onClose} className="text-fg-muted hover:text-paper transition">
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          {areas.map((area) => (
            <div key={area} className="space-y-2.5">
              <h4 className="text-[11px] font-semibold uppercase tracking-[0.08em] text-jarvis-300 font-mono">
                {area}
              </h4>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {draft.seats
                  .filter((s) => s.area === area)
                  .map((seat) => (
                    <div
                      key={seat.role_id}
                      className={`rounded-[10px] border p-3.5 space-y-2.5 transition ${
                        seat.mode === "off"
                          ? "border-surface-border/60 bg-ink/50 opacity-65"
                          : seat.mode === "hybrid"
                            ? "border-forge-gold/45 bg-ink/80"
                            : "border-surface-border bg-ink/80"
                      }`}
                    >
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <div className="flex items-center gap-1.5 text-sm font-semibold text-paper">
                            {seat.mode === "agent" ? (
                              <Bot className="w-3.5 h-3.5 text-jarvis-300" />
                            ) : seat.mode === "hybrid" ? (
                              <Cpu className="w-3.5 h-3.5 text-forge-gold" />
                            ) : seat.mode === "human" ? (
                              <UserCheck className="w-3.5 h-3.5 text-emerald-400" />
                            ) : (
                              <User className="w-3.5 h-3.5 text-[#647286]" />
                            )}
                            {seat.name}
                          </div>
                          <p className="text-[11px] text-fg-muted mt-0.5">{seat.mission}</p>
                        </div>
                      </div>

                      <div className="flex flex-wrap gap-1">
                        {MODES.map((m) => (
                          <button
                            key={m.value}
                            onClick={() => setSeatMode(seat.role_id, m.value)}
                            className={`px-2 py-1 rounded-[6px] text-[11px] font-mono border transition ${
                              seat.mode === m.value
                                ? m.cls
                                : "bg-surface border-surface-border text-fg-muted hover:text-paper"
                            }`}
                          >
                            {m.label}
                          </button>
                        ))}
                      </div>

                      {(seat.mode === "human" || seat.mode === "hybrid") && (
                        <input
                          type="text"
                          value={seat.human_owner || ""}
                          onChange={(e) => setHumanOwner(seat.role_id, e.target.value)}
                          placeholder="Responsável humano (ex: Eduardo)"
                          className="w-full rounded-[6px] bg-surface border border-surface-border px-2.5 py-1 text-xs text-paper focus:outline-none focus:border-jarvis-300"
                        />
                      )}

                      {seat.skills.length > 0 && (
                        <div className="flex flex-wrap gap-1 pt-1">
                          {seat.skills.map((sid) => {
                            const sk = skillById.get(sid);
                            const isDet = sk?.kind === "deterministic";
                            return (
                              <span
                                key={sid}
                                className={`px-2 py-0.5 rounded-[6px] text-[10px] font-mono ${
                                  isDet
                                    ? "bg-emerald-500/15 text-emerald-300 border border-emerald-500/40"
                                    : "bg-jarvis-500/15 text-jarvis-200 border border-jarvis-500/40"
                                }`}
                              >
                                {sid} {isDet ? "(0 tok)" : "(IA)"}
                              </span>
                            );
                          })}
                        </div>
                      )}
                    </div>
                  ))}
              </div>
            </div>
          ))}
        </div>

        <div className="flex justify-end gap-2 px-6 py-4 border-t border-surface-border">
          <button
            onClick={onClose}
            className="px-4 py-2 rounded-[10px] text-sm text-fg-secondary hover:bg-surface-elevated transition"
          >
            Cancelar
          </button>
          <button
            onClick={handleSave}
            disabled={saving}
            className="px-5 py-2 rounded-[10px] bg-forge-gold hover:bg-forge-gold-hover text-sm font-semibold text-ink-fixed transition"
          >
            {saving ? "Salvando..." : "Salvar Time Híbrido"}
          </button>
        </div>
      </div>
    </div>
  );
}
