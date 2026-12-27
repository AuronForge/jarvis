import fs from "node:fs";
import path from "node:path";
import type {
  AdvisorOutput,
  ArtifactComment,
  ArtifactDiffResponse,
  AuditEvent,
  BaselineSummary,
  CodingTaskExecutionResult,
  DecisionLogEntry,
  DoctorReport,
  HandoffManifest,
  ImpactAnalysisResult,
  JPackImportResult,
  KnowledgeBaseInfo,
  LessonLearned,
  MaskedKeyInfo,
  MinervaPublishResult,
  PlaybookDefinition,
  ProjectDetail,
  ProjectProviderConfig,
  ProjectState,
  ProjectSummary,
  RoleDefinition,
  SkillDefinition,
  SourceDocument,
  SquadRoster,
  StageName,
  TraceabilityGraph,
  WarRoomResponse,
} from "@productforge/shared";

export class EngineClient {
  constructor(private readonly baseUrl: string) {}

  private async request<T>(apiPath: string, init?: RequestInit): Promise<T> {
    const res = await fetch(`${this.baseUrl}${apiPath}`, {
      ...init,
      headers: {
        "Content-Type": "application/json",
        ...(init?.headers ?? {}),
      },
    });
    if (!res.ok) {
      let detail = `${res.status} ${res.statusText}`;
      try {
        const body = (await res.json()) as { detail?: string };
        if (body.detail) detail = body.detail;
      } catch {
        // ignore
      }
      throw new Error(detail);
    }
    return (await res.json()) as T;
  }

  doctor(): Promise<DoctorReport> {
    return this.request("/api/doctor");
  }

  listRoles(): Promise<RoleDefinition[]> {
    return this.request("/api/roles");
  }

  listSkills(): Promise<SkillDefinition[]> {
    return this.request("/api/skills");
  }

  listKnowledgeBases(): Promise<KnowledgeBaseInfo[]> {
    return this.request("/api/knowledge-bases");
  }

  listPlaybooks(): Promise<PlaybookDefinition[]> {
    return this.request("/api/playbooks");
  }

  listLessons(): Promise<LessonLearned[]> {
    return this.request("/api/lessons");
  }

  createProject(payload: {
    name: string;
    idea: string;
    language?: string;
    default_provider?: string;
    playbook_id?: string;
  }): Promise<ProjectState> {
    return this.request("/api/projects", { method: "POST", body: JSON.stringify(payload) });
  }

  getProject(projectId: string): Promise<ProjectDetail> {
    return this.request(`/api/projects/${encodeURIComponent(projectId)}`);
  }

  updateSquad(projectId: string, roster: SquadRoster): Promise<SquadRoster> {
    return this.request(`/api/projects/${encodeURIComponent(projectId)}/squad`, {
      method: "PUT",
      body: JSON.stringify(roster),
    });
  }

  async attachSource(projectId: string, filePath: string, notes = ""): Promise<SourceDocument> {
    const bytes = fs.readFileSync(filePath);
    const form = new FormData();
    form.append("file", new Blob([bytes]), path.basename(filePath));
    form.append("notes", notes);
    const res = await fetch(`${this.baseUrl}/api/projects/${encodeURIComponent(projectId)}/sources`, {
      method: "POST",
      body: form,
    });
    if (!res.ok) {
      throw new Error(`Falha no upload: HTTP ${res.status} ${await res.text()}`);
    }
    return (await res.json()) as SourceDocument;
  }

  updateConfig(projectId: string, cfg: ProjectProviderConfig): Promise<ProjectProviderConfig> {
    return this.request(`/api/projects/${encodeURIComponent(projectId)}/config`, {
      method: "PUT",
      body: JSON.stringify(cfg),
    });
  }

  clarifyStage(
    projectId: string,
    stage: StageName,
    answers?: Record<string, string>,
    provider?: string
  ): Promise<ProjectState> {
    return this.request(`/api/projects/${encodeURIComponent(projectId)}/stages/${stage}/clarify`, {
      method: "POST",
      body: JSON.stringify({ answers: answers ?? null, provider: provider ?? null }),
    });
  }

  runStage(
    projectId: string,
    stage: StageName,
    answers?: Record<string, string>,
    provider?: string,
    resume = false
  ): Promise<ProjectState> {
    return this.request(`/api/projects/${encodeURIComponent(projectId)}/stages/${stage}/run`, {
      method: "POST",
      body: JSON.stringify({
        answers: answers ?? null,
        provider: provider ?? null,
        resume_from_checkpoint: resume,
      }),
    });
  }

  refineStage(projectId: string, stage: StageName, feedback: string, provider?: string): Promise<ProjectState> {
    return this.request(`/api/projects/${encodeURIComponent(projectId)}/stages/${stage}/refine`, {
      method: "POST",
      body: JSON.stringify({ feedback, provider: provider ?? null }),
    });
  }

  approveStage(projectId: string, stage: StageName, note?: string): Promise<ProjectState> {
    return this.request(`/api/projects/${encodeURIComponent(projectId)}/stages/${stage}/approve`, {
      method: "POST",
      body: JSON.stringify({ note: note ?? null }),
    });
  }

  skipStage(projectId: string, stage: StageName, reason?: string): Promise<ProjectState> {
    return this.request(`/api/projects/${encodeURIComponent(projectId)}/stages/${stage}/skip`, {
      method: "POST",
      body: JSON.stringify({ reason: reason ?? null }),
    });
  }

  summonWarRoom(
    projectId: string,
    question: string,
    roleIds?: string[],
    provider?: string
  ): Promise<WarRoomResponse> {
    return this.request(`/api/projects/${encodeURIComponent(projectId)}/war-room`, {
      method: "POST",
      body: JSON.stringify({ question, role_ids: roleIds ?? null, provider: provider ?? null }),
    });
  }

  askAdvisor(projectId: string, question: string, stage?: string, provider?: string): Promise<AdvisorOutput> {
    return this.request(`/api/projects/${encodeURIComponent(projectId)}/advisor`, {
      method: "POST",
      body: JSON.stringify({ question, stage: stage ?? null, provider: provider ?? null }),
    });
  }

  recordDecision(
    projectId: string,
    payload: { title: string; context: string; decision: string; rationale: string; stage: string; source: string }
  ): Promise<DecisionLogEntry> {
    return this.request(`/api/projects/${encodeURIComponent(projectId)}/decisions`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  diffArtifact(projectId: string, relPath: string): Promise<ArtifactDiffResponse> {
    return this.request(
      `/api/projects/${encodeURIComponent(projectId)}/artifacts/diff?path=${encodeURIComponent(relPath)}`
    );
  }

  exportProject(projectId: string): Promise<{ state: ProjectState; artifacts: Array<{ relative_path: string }> }> {
    return this.request(`/api/projects/${encodeURIComponent(projectId)}/export`, { method: "POST" });
  }

  publishMinerva(projectId: string, paths?: string[]): Promise<MinervaPublishResult> {
    return this.request(`/api/projects/${encodeURIComponent(projectId)}/publish/minerva`, {
      method: "POST",
      body: JSON.stringify({ paths: paths ?? null }),
    });
  }

  listProjects(): Promise<ProjectSummary[]> {
    return this.request("/api/projects");
  }

  getTraceability(projectId: string): Promise<TraceabilityGraph> {
    return this.request(`/api/projects/${encodeURIComponent(projectId)}/traceability`);
  }

  analyzeImpact(projectId: string, nodeId?: string, changeDescription = ""): Promise<ImpactAnalysisResult> {
    return this.request(`/api/projects/${encodeURIComponent(projectId)}/impact`, {
      method: "POST",
      body: JSON.stringify({ node_id: nodeId ?? null, change_description: changeDescription }),
    });
  }

  saveBaseline(projectId: string, label: string, note = ""): Promise<BaselineSummary> {
    return this.request(`/api/projects/${encodeURIComponent(projectId)}/baselines`, {
      method: "POST",
      body: JSON.stringify({ label, note }),
    });
  }

  generateHandoff(projectId: string, targetRepoPath?: string): Promise<HandoffManifest> {
    return this.request(`/api/projects/${encodeURIComponent(projectId)}/handoff/generate`, {
      method: "POST",
      body: JSON.stringify({ target_repo_path: targetRepoPath ?? null }),
    });
  }

  executeCodingTask(
    projectId: string,
    payload: { task_id: string; provider?: string; target_repo_path?: string; test_command?: string; dry_run?: boolean }
  ): Promise<CodingTaskExecutionResult> {
    return this.request(`/api/projects/${encodeURIComponent(projectId)}/handoff/execute-task`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  setByokKey(providerId: string, apiKey: string): Promise<MaskedKeyInfo> {
    return this.request("/api/byok/keys", {
      method: "PUT",
      body: JSON.stringify({ provider_id: providerId, api_key: apiKey }),
    });
  }

  addComment(projectId: string, artifactPath: string, body: string): Promise<ArtifactComment> {
    return this.request(`/api/projects/${encodeURIComponent(projectId)}/comments`, {
      method: "POST",
      body: JSON.stringify({ artifact_path: artifactPath, body }),
    });
  }

  listAudit(projectId: string): Promise<AuditEvent[]> {
    return this.request(`/api/projects/${encodeURIComponent(projectId)}/audit`);
  }

  async exportJPack(name: string, outPath: string): Promise<string> {
    const res = await fetch(`${this.baseUrl}/api/marketplace/export`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name }),
    });
    if (!res.ok) throw new Error(`Falha ao exportar .jpack: HTTP ${res.status}`);
    const bytes = Buffer.from(await res.arrayBuffer());
    fs.writeFileSync(outPath, bytes);
    return outPath;
  }

  async importJPack(filePath: string, allowCode = false): Promise<JPackImportResult> {
    const bytes = fs.readFileSync(filePath);
    const form = new FormData();
    form.append("file", new Blob([bytes]), path.basename(filePath));
    form.append("allow_deterministic_code", allowCode ? "true" : "false");
    const res = await fetch(`${this.baseUrl}/api/marketplace/import`, { method: "POST", body: form });
    if (!res.ok) throw new Error(`Falha ao importar .jpack: HTTP ${res.status} ${await res.text()}`);
    return (await res.json()) as JPackImportResult;
  }
}
