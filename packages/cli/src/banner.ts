/**
 * JARVIS by AuronForge — Official CLI Banner & Status Helpers
 * Zero-dependency ANSI truecolor helpers aligned with jarvis-tokens.css
 * Ready to drop into packages/cli/src/banner.ts
 */

const RESET = "\x1b[0m";
const BOLD = "\x1b[1m";
const DIM = "\x1b[2m";

const rgb = (r: number, g: number, b: number) => `\x1b[38;2;${r};${g};${b}m`;

export const JARVIS_ANSI = {
  petrol: rgb(11, 58, 80),        // #0B3A50
  action: rgb(0, 107, 149),       // #006B95
  cyan: rgb(0, 166, 226),         // #00A6E2
  sky: rgb(113, 209, 246),        // #71D1F6
  ice: rgb(169, 228, 255),        // #A9E4FF
  gold: rgb(255, 196, 0),         // #FFC400 (AuronForge Decision Gate & endorsement)
  paper: rgb(245, 246, 248),      // #F5F6F8
  muted: rgb(139, 152, 168),      // #8B98A8
  border: rgb(52, 65, 82),        // #344152
  approved: rgb(16, 185, 129),    // #10B981
  caveats: rgb(245, 158, 11),     // #F59E0B
  revision: rgb(239, 68, 68),     // #EF4444
  pending: rgb(0, 166, 226),      // #00A6E2
  skipped: rgb(100, 114, 134),    // #647286
  human: rgb(52, 211, 153),       // #34D399
} as const;

export type SquadSeatMode = "agent" | "hybrid" | "human" | "off";
export type GateVerdict = "approved" | "approved_with_caveats" | "needs_revision" | "pending" | "skipped";
export type SkillRuntimeKind = "deterministic" | "ai" | "hybrid";

export interface JarvisBannerOptions {
  version?: string;
  rolesCount?: number;
  skillsCount?: number;
  provider?: string;
  project?: string;
  playbook?: string;
}

export function renderJarvisBanner(opts: JarvisBannerOptions = {}): string {
  const {
    version = "1.0.0",
    rolesCount = 16,
    skillsCount = 14,
    provider,
    project,
    playbook,
  } = opts;

  const { cyan, sky, gold, paper, muted, border } = JARVIS_ANSI;

  // Geometric Hybrid Nexus mark (Interlocking AI + Human loops around Gold Decision Gate)
  const markLines = [
    ` ${sky}╱╲${cyan}╱╲${RESET} `,
    `${sky}╱${cyan}╲${gold}◆${cyan}╱${sky}╲${RESET}`,
    ` ${cyan}╲╱${sky}╲╱${RESET} `,
  ];

  const metaParts = [
    provider ? `${muted}provider:${RESET} ${sky}${provider}${RESET}` : "",
    project ? `${muted}project:${RESET} ${paper}${project}${RESET}` : "",
    playbook ? `${muted}playbook:${RESET} ${gold}${playbook}${RESET}` : "",
  ].filter(Boolean);

  const metaTail = metaParts.length > 0 ? `  ${border}│${RESET}  ${metaParts.join(`  ${border}│${RESET}  `)}` : "";

  const textLines = [
    `${BOLD}${paper}JARVIS${RESET}  ${muted}v${version}${RESET}  ${border}│${RESET}  ${cyan}${rolesCount} papéis${RESET} ${border}·${RESET} ${sky}${skillsCount} skills${RESET}${metaTail}`,
    `${muted}by AuronForge${RESET} ${gold}·${RESET} ${DIM}${paper}Sua squad híbrida. Da ideia ao handoff dev-ready.${RESET}`,
    `${muted}engine:${RESET} ${sky}Web UI${RESET} ${border}·${RESET} ${sky}CLI${RESET} ${border}·${RESET} ${sky}MCP Híbrido${RESET}  ${border}│${RESET}  ${gold}Decision Gates ativos${RESET}`,
  ];

  const rows = markLines.map((mark, i) => `${mark}  ${textLines[i]}`);
  const rule = `${border}${"─".repeat(74)}${RESET}`;

  return ["", ...rows, rule, ""].join("\n");
}

export function formatSeatModeBadge(mode: SquadSeatMode): string {
  const { sky, gold, human, skipped } = JARVIS_ANSI;

  switch (mode) {
    case "agent":
      return `${sky}[agent]${RESET}`;
    case "hybrid":
      return `${BOLD}${gold}[hybrid]${RESET}`;
    case "human":
      return `${human}[human]${RESET}`;
    case "off":
      return `${DIM}${skipped}[off]${RESET}`;
  }
}

export function formatGateBadge(verdict: GateVerdict): string {
  const { approved, caveats, revision, pending, skipped } = JARVIS_ANSI;

  switch (verdict) {
    case "approved":
      return `${BOLD}${approved}◆ approved${RESET}`;
    case "approved_with_caveats":
      return `${BOLD}${caveats}▲ caveats${RESET}`;
    case "needs_revision":
      return `${BOLD}${revision}✕ revision${RESET}`;
    case "pending":
      return `${pending}○ pending${RESET}`;
    case "skipped":
      return `${DIM}${skipped}» skipped${RESET}`;
  }
}

export function formatSkillKindBadge(kind: SkillRuntimeKind): string {
  const { approved, sky, gold } = JARVIS_ANSI;

  switch (kind) {
    case "deterministic":
      return `${approved}[0-tok det]${RESET}`;
    case "ai":
      return `${sky}[ai]${RESET}`;
    case "hybrid":
      return `${gold}[hybrid]${RESET}`;
  }
}

export function formatQualityScore(score: number): string {
  const clamped = Math.max(0, Math.min(100, Math.round(score)));
  const { approved, caveats, revision } = JARVIS_ANSI;

  if (clamped >= 80) {
    return `${BOLD}${approved}✓ ${clamped}/100${RESET}`;
  }
  if (clamped >= 50) {
    return `${BOLD}${caveats}▲ ${clamped}/100${RESET}`;
  }
  return `${BOLD}${revision}✕ ${clamped}/100${RESET}`;
}

export function formatDoctorStatus(
  label: string,
  state: "ok" | "warn" | "off",
  detail?: string,
): string {
  const { approved, caveats, skipped, paper, muted } = JARVIS_ANSI;
  const icon =
    state === "ok"
      ? `${BOLD}${approved}✓${RESET}`
      : state === "warn"
        ? `${BOLD}${caveats}▲${RESET}`
        : `${DIM}${skipped}○${RESET}`;

  return `${icon} ${paper}${label}${RESET}${detail ? ` ${muted}— ${detail}${RESET}` : ""}`;
}
