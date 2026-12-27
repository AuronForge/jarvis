import type {
  AdvisorOutput,
  ArtifactComment,
  ArtifactDiffResponse,
  AuditEvent,
  AuthUser,
  BaselineComparison,
  BaselineSummary,
  CodingTaskExecutionResult,
  DecisionLogEntry,
  DecisionVote,
  DoctorReport,
  HandoffManifest,
  ImpactAnalysisResult,
  JPackImportResult,
  KnowledgeBaseInfo,
  LessonLearned,
  MaskedKeyInfo,
  MinervaPublishResult,
  OTPChallengeResult,
  PlaybookDefinition,
  ProjectDetail,
  ProjectProviderConfig,
  ProjectState,
  ProjectSummary,
  SkillDefinition,
  SourceDocument,
  SpreadsheetPreview,
  SquadRoster,
  StageName,
  TraceabilityGraph,
  WarRoomResponse,
} from "@productforge/shared";

function authHeaders(): Record<string, string> {
  const token = typeof window !== "undefined" ? localStorage.getItem("jarvis_token") : null;
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function apiFetch<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...authHeaders(),
      ...(init?.headers ?? {}),
    },
  });
  if (!res.ok) {
    let msg = `HTTP ${res.status}`;
    try {
      const data = (await res.json()) as { detail?: string };
      if (data.detail) msg = data.detail;
    } catch {
      // ignore
    }
    throw new Error(msg);
  }
  return (await res.json()) as T;
}

export const api = {
  doctor: () => apiFetch<DoctorReport>("/api/doctor"),
  listSkills: () => apiFetch<SkillDefinition[]>("/api/skills"),
  listKnowledgeBases: () => apiFetch<KnowledgeBaseInfo[]>("/api/knowledge-bases"),
  listPlaybooks: () => apiFetch<PlaybookDefinition[]>("/api/playbooks"),
  listLessons: () => apiFetch<LessonLearned[]>("/api/lessons"),
  addLesson: (payload: {
    title: string;
    category: string;
    what_happened: string;
    preventive_rule: string;
    tags?: string[];
    source_project_id?: string;
  }) => apiFetch<LessonLearned>("/api/lessons", { method: "POST", body: JSON.stringify(payload) }),
  deleteLesson: (id: string) =>
    apiFetch<{ deleted: string }>(`/api/lessons/${encodeURIComponent(id)}`, { method: "DELETE" }),
  listProjects: () => apiFetch<ProjectSummary[]>("/api/projects"),
  createProject: (payload: {
    name: string;
    idea: string;
    default_provider?: string;
    alexandria_kbs?: string[];
    playbook_id?: string;
  }) => apiFetch<ProjectState>("/api/projects", { method: "POST", body: JSON.stringify(payload) }),
  getProject: (id: string) => apiFetch<ProjectDetail>(`/api/projects/${encodeURIComponent(id)}`),
  updateSquad: (id: string, roster: SquadRoster) =>
    apiFetch<SquadRoster>(`/api/projects/${encodeURIComponent(id)}/squad`, {
      method: "PUT",
      body: JSON.stringify(roster),
    }),
  updateConfig: (id: string, cfg: ProjectProviderConfig) =>
    apiFetch<ProjectProviderConfig>(`/api/projects/${encodeURIComponent(id)}/config`, {
      method: "PUT",
      body: JSON.stringify(cfg),
    }),
  uploadSource: async (id: string, file: File, notes = ""): Promise<SourceDocument> => {
    const form = new FormData();
    form.append("file", file);
    form.append("notes", notes);
    const res = await fetch(`/api/projects/${encodeURIComponent(id)}/sources`, {
      method: "POST",
      body: form,
    });
    if (!res.ok) throw new Error(`Falha no upload: HTTP ${res.status}`);
    return (await res.json()) as SourceDocument;
  },
  deleteSource: (id: string, sourceId: string) =>
    apiFetch<{ deleted: string }>(`/api/projects/${encodeURIComponent(id)}/sources/${encodeURIComponent(sourceId)}`, {
      method: "DELETE",
    }),
  clarifyStage: (id: string, stage: StageName, answers?: Record<string, string>, provider?: string) =>
    apiFetch<ProjectState>(`/api/projects/${encodeURIComponent(id)}/stages/${stage}/clarify`, {
      method: "POST",
      body: JSON.stringify({ answers: answers || null, provider: provider || null }),
    }),
  runStage: (
    id: string,
    stage: StageName,
    answers?: Record<string, string>,
    provider?: string,
    resume = false
  ) =>
    apiFetch<ProjectState>(`/api/projects/${encodeURIComponent(id)}/stages/${stage}/run`, {
      method: "POST",
      body: JSON.stringify({
        answers: answers || null,
        provider: provider || null,
        resume_from_checkpoint: resume,
      }),
    }),
  refineStage: (id: string, stage: StageName, feedback: string, provider?: string) =>
    apiFetch<ProjectState>(`/api/projects/${encodeURIComponent(id)}/stages/${stage}/refine`, {
      method: "POST",
      body: JSON.stringify({ feedback, provider: provider || null }),
    }),
  approveStage: (id: string, stage: StageName, note?: string) =>
    apiFetch<ProjectState>(`/api/projects/${encodeURIComponent(id)}/stages/${stage}/approve`, {
      method: "POST",
      body: JSON.stringify({ note: note || null }),
    }),
  skipStage: (id: string, stage: StageName, reason?: string) =>
    apiFetch<ProjectState>(`/api/projects/${encodeURIComponent(id)}/stages/${stage}/skip`, {
      method: "POST",
      body: JSON.stringify({ reason: reason || null }),
    }),
  summonWarRoom: (id: string, question: string, roleIds?: string[]) =>
    apiFetch<WarRoomResponse>(`/api/projects/${encodeURIComponent(id)}/war-room`, {
      method: "POST",
      body: JSON.stringify({ question, role_ids: roleIds && roleIds.length ? roleIds : null }),
    }),
  askAdvisor: (id: string, question: string, stage?: string) =>
    apiFetch<AdvisorOutput>(`/api/projects/${encodeURIComponent(id)}/advisor`, {
      method: "POST",
      body: JSON.stringify({ question, stage: stage || null }),
    }),
  recordDecision: (
    id: string,
    payload: { title: string; context: string; decision: string; rationale: string; stage: string; source: string }
  ) =>
    apiFetch<DecisionLogEntry>(`/api/projects/${encodeURIComponent(id)}/decisions`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  exportAll: (id: string) =>
    apiFetch<{ state: ProjectState }>(`/api/projects/${encodeURIComponent(id)}/export`, { method: "POST" }),
  publishMinerva: (id: string) =>
    apiFetch<MinervaPublishResult>(`/api/projects/${encodeURIComponent(id)}/publish/minerva`, {
      method: "POST",
      body: JSON.stringify({}),
    }),
  getTraceability: (id: string) =>
    apiFetch<TraceabilityGraph>(`/api/projects/${encodeURIComponent(id)}/traceability`),
  analyzeImpact: (id: string, node_id?: string, change_description = "") =>
    apiFetch<ImpactAnalysisResult>(`/api/projects/${encodeURIComponent(id)}/impact`, {
      method: "POST",
      body: JSON.stringify({ node_id: node_id || null, change_description }),
    }),
  listBaselines: (id: string) =>
    apiFetch<BaselineSummary[]>(`/api/projects/${encodeURIComponent(id)}/baselines`),
  saveBaseline: (id: string, label: string, note = "") =>
    apiFetch<BaselineSummary>(`/api/projects/${encodeURIComponent(id)}/baselines`, {
      method: "POST",
      body: JSON.stringify({ label, note }),
    }),
  compareBaselines: (id: string, fromLabel: string, toLabel: string) =>
    apiFetch<BaselineComparison>(
      `/api/projects/${encodeURIComponent(id)}/baselines/compare?from_label=${encodeURIComponent(fromLabel)}&to_label=${encodeURIComponent(toLabel)}`
    ),
  getHandoff: (id: string) =>
    apiFetch<HandoffManifest & { generated?: boolean }>(`/api/projects/${encodeURIComponent(id)}/handoff`),
  generateHandoff: (id: string, target_repo_path?: string) =>
    apiFetch<HandoffManifest>(`/api/projects/${encodeURIComponent(id)}/handoff/generate`, {
      method: "POST",
      body: JSON.stringify({ target_repo_path: target_repo_path || null }),
    }),
  executeCodingTask: (
    id: string,
    payload: { task_id: string; provider: string; target_repo_path?: string; test_command?: string; dry_run: boolean }
  ) =>
    apiFetch<CodingTaskExecutionResult>(`/api/projects/${encodeURIComponent(id)}/handoff/execute-task`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  authMe: () => apiFetch<{ auth_mode: string; user: AuthUser }>("/api/auth/me"),
  requestOtp: (email: string) =>
    apiFetch<OTPChallengeResult>("/api/auth/request-otp", { method: "POST", body: JSON.stringify({ email }) }),
  verifyOtp: (email: string, code: string) =>
    apiFetch<{ token: string; user: AuthUser }>("/api/auth/verify-otp", {
      method: "POST",
      body: JSON.stringify({ email, code }),
    }),
  listTeam: () => apiFetch<AuthUser[]>("/api/team/members"),
  upsertMember: (email: string, name: string, role: string) =>
    apiFetch<AuthUser>("/api/team/members", { method: "POST", body: JSON.stringify({ email, name, role }) }),
  listComments: (id: string) =>
    apiFetch<ArtifactComment[]>(`/api/projects/${encodeURIComponent(id)}/comments`),
  addComment: (id: string, artifact_path: string, body: string, section_ref = "") =>
    apiFetch<ArtifactComment>(`/api/projects/${encodeURIComponent(id)}/comments`, {
      method: "POST",
      body: JSON.stringify({ artifact_path, body, section_ref }),
    }),
  resolveComment: (id: string, commentId: string) =>
    apiFetch<ArtifactComment>(`/api/projects/${encodeURIComponent(id)}/comments/${encodeURIComponent(commentId)}/resolve`, {
      method: "POST",
    }),
  listVotes: (id: string) =>
    apiFetch<DecisionVote[]>(`/api/projects/${encodeURIComponent(id)}/votes`),
  castVote: (id: string, target_id: string, vote: "approve" | "concern" | "reject", note = "") =>
    apiFetch<DecisionVote>(`/api/projects/${encodeURIComponent(id)}/votes`, {
      method: "POST",
      body: JSON.stringify({ target_id, vote, note }),
    }),
  listAudit: (id: string) =>
    apiFetch<AuditEvent[]>(`/api/projects/${encodeURIComponent(id)}/audit`),
  listByokKeys: () => apiFetch<MaskedKeyInfo[]>("/api/byok/keys"),
  setByokKey: (provider_id: string, api_key: string) =>
    apiFetch<MaskedKeyInfo>("/api/byok/keys", { method: "PUT", body: JSON.stringify({ provider_id, api_key }) }),
  deleteByokKey: (provider_id: string) =>
    apiFetch<{ deleted: string }>(`/api/byok/keys/${encodeURIComponent(provider_id)}`, { method: "DELETE" }),
  exportJPackBlob: async (name: string, version = "1.0.0", author = "AuronForge"): Promise<Blob> => {
    const res = await fetch("/api/marketplace/export", {
      method: "POST",
      headers: { "Content-Type": "application/json", ...authHeaders() },
      body: JSON.stringify({ name, version, author }),
    });
    if (!res.ok) throw new Error(`Erro ao exportar .jpack: HTTP ${res.status}`);
    return res.blob();
  },
  importJPackFile: async (file: File, allowCode = false): Promise<JPackImportResult> => {
    const form = new FormData();
    form.append("file", file);
    form.append("allow_deterministic_code", allowCode ? "true" : "false");
    const res = await fetch("/api/marketplace/import", {
      method: "POST",
      headers: authHeaders(),
      body: form,
    });
    if (!res.ok) throw new Error(`Erro ao importar .jpack: HTTP ${res.status}`);
    return (await res.json()) as JPackImportResult;
  },
  readArtifactText: (id: string, relPath: string) =>
    apiFetch<{ relative_path: string; content: string; snapshots: Array<{ version: number; note: string; created_at: string }> }>(
      `/api/projects/${encodeURIComponent(id)}/artifacts/content?path=${encodeURIComponent(relPath)}`
    ),
  saveArtifactText: (id: string, path: string, content: string, note = "Edição inline") =>
    apiFetch<{ relative_path: string; version: number }>(`/api/projects/${encodeURIComponent(id)}/artifacts/content`, {
      method: "PUT",
      body: JSON.stringify({ path, content, note }),
    }),
  refineArtifactSection: (id: string, path: string, selected_text: string, instruction: string) =>
    apiFetch<{ content: string; change_summary: string; version: number }>(
      `/api/projects/${encodeURIComponent(id)}/artifacts/refine-section`,
      {
        method: "POST",
        body: JSON.stringify({ path, selected_text, instruction }),
      }
    ),
  diffArtifact: (id: string, relPath: string) =>
    apiFetch<ArtifactDiffResponse>(
      `/api/projects/${encodeURIComponent(id)}/artifacts/diff?path=${encodeURIComponent(relPath)}`
    ),
  readArtifactTable: (id: string, relPath: string) =>
    apiFetch<SpreadsheetPreview>(
      `/api/projects/${encodeURIComponent(id)}/artifacts/table?path=${encodeURIComponent(relPath)}`
    ),
  downloadUrl: (id: string, relPath: string) =>
    `/api/projects/${encodeURIComponent(id)}/artifacts/download?path=${encodeURIComponent(relPath)}`,
};
