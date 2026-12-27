export type StageName =
  | "discovery"
  | "business"
  | "strategy"
  | "ux"
  | "backlog"
  | "architect"
  | "security_qa"
  | "export";

export type StageStatus =
  | "locked"
  | "pending"
  | "running"
  | "awaiting_clarification"
  | "awaiting_approval"
  | "approved"
  | "skipped"
  | "failed";

export type SeatMode = "agent" | "hybrid" | "human" | "off";
export type SkillKind = "ai" | "deterministic" | "hybrid";

export interface RoleDefinition {
  id: string;
  name: string;
  area: string;
  mission: string;
  default_mode: SeatMode;
  primary_stages: string[];
  review_stages: string[];
  default_skills: string[];
}

export interface SkillDefinition {
  id: string;
  name: string;
  kind: SkillKind;
  roles: string[];
  stages: string[];
  description: string;
  instructions: string;
  entrypoint?: string | null;
}

export interface SkillExecutionResult {
  skill_id: string;
  skill_name: string;
  kind: SkillKind;
  passed: boolean;
  score: number;
  errors: string[];
  warnings: string[];
  metrics: Record<string, unknown>;
}

export interface SquadSeat {
  role_id: string;
  name: string;
  area: string;
  mission: string;
  mode: SeatMode;
  human_owner?: string | null;
  provider_override?: string | null;
  skills: string[];
}

export interface SquadRoster {
  seats: SquadSeat[];
}

export interface RadarDimension {
  key: string;
  label: string;
  score: number;
  gap_summary: string;
}

export interface DiscoveryRadarOutput {
  round_number: number;
  overall_readiness: number;
  ready_to_close: boolean;
  summary: string;
  dimensions: RadarDimension[];
}

export interface CrossReviewFeedback {
  role_id: string;
  role_name: string;
  verdict: string;
  score: number;
  strengths: string[];
  critical_gaps: string[];
  risks: string[];
  recommendations: string[];
}

export interface SpecialistPerspective {
  role_id: string;
  role_name: string;
  analysis: string;
  key_recommendations: string[];
}

export interface WarRoomResponse {
  question: string;
  roles_summoned: string[];
  perspectives: SpecialistPerspective[];
  synthesis: string;
  recommended_decision_title: string;
  recommended_decision_summary: string;
}

export interface WarRoomHistoryItem {
  timestamp: string;
  provider: string;
  model: string;
  response: WarRoomResponse;
}

export interface ClarificationQA {
  id: string;
  question: string;
  why_it_matters: string;
  dimension?: string;
  round_number?: number;
  suggested_options: string[];
  answer?: string | null;
}

export interface DecisionLogEntry {
  id: string;
  title: string;
  context: string;
  decision: string;
  rationale: string;
  stage: string;
  source: string;
  created_at: string;
}

export interface StageRecord {
  stage: StageName;
  status: StageStatus;
  version: number;
  provider_used?: string | null;
  model_used?: string | null;
  clarification_round?: number;
  clarifications: ClarificationQA[];
  discovery_radar?: DiscoveryRadarOutput | null;
  draft_output?: Record<string, unknown> | null;
  approved_output?: Record<string, unknown> | null;
  cross_reviews?: CrossReviewFeedback[];
  deterministic_checks?: SkillExecutionResult[];
  quality_score?: number | null;
  artifacts: string[];
  last_feedback?: string | null;
  last_error?: string | null;
  updated_at: string;
}

export interface AdvisorOption {
  name: string;
  summary: string;
  pros: string[];
  cons: string[];
  effort: string;
}

export interface AdvisorOutput {
  question: string;
  direct_answer: string;
  options: AdvisorOption[];
  recommendation: string;
  suggested_decision_title: string;
  suggested_decision_summary: string;
  risks_to_watch: string[];
}

export interface AdvisorHistoryItem {
  timestamp: string;
  stage: string;
  provider: string;
  model: string;
  advice: AdvisorOutput;
}

export interface SourceDocument {
  id: string;
  filename: string;
  kind: string;
  size_bytes: number;
  extracted_text: string;
  summary: string;
  user_notes: string;
  stored_path: string;
  created_at: string;
}

export interface KnowledgeBaseInfo {
  id: string;
  title: string;
  source: "alexandria" | "local";
  summary: string;
  size_bytes: number;
}

export interface BridgeStatus {
  name: string;
  mode: string;
  available: boolean;
  detail: string;
}

export interface MinervaPublishResult {
  published: boolean;
  mode: string;
  portal_url?: string | null;
  published_files: string[];
  message: string;
}

export interface ProjectState {
  id: string;
  name: string;
  idea: string;
  language: string;
  created_at: string;
  updated_at: string;
  current_stage: StageName;
  squad: SquadRoster;
  stages: Record<StageName, StageRecord>;
  decision_log: DecisionLogEntry[];
  advisor_history: AdvisorHistoryItem[];
  war_room_history: WarRoomHistoryItem[];
  total_tokens_est: number;
}

export interface ProjectSummary {
  id: string;
  name: string;
  idea_preview: string;
  current_stage: StageName;
  stage_statuses: Record<string, StageStatus>;
  decisions_count: number;
  active_agents_count: number;
  updated_at: string;
}

export interface ProjectProviderConfig {
  default_provider: string;
  fallback_provider?: string | null;
  stage_providers: Record<string, string>;
  role_providers: Record<string, string>;
  models: Record<string, string>;
  enable_cross_review: boolean;
  token_budget_warning: number;
  alexandria_kbs: string[];
}

export interface ArtifactFileInfo {
  relative_path: string;
  name: string;
  stage: string;
  kind:
    | "markdown"
    | "pdf"
    | "docx"
    | "xlsx"
    | "csv"
    | "mermaid"
    | "sequencediagram"
    | "html"
    | "yaml"
    | "sql"
    | "json"
    | "zip"
    | "other";
  size_bytes: number;
  updated_at: string;
}

export interface RunHistoryRow {
  id: number;
  stage: string;
  task: string;
  provider: string;
  model: string;
  duration_ms: number;
  tokens_est: number;
  status: string;
  error?: string | null;
  created_at: string;
}

export interface CheckpointRow {
  id: number;
  stage: string;
  step_name: string;
  provider: string;
  model: string;
  status: string;
  created_at: string;
}

export interface ArtifactDiffResponse {
  relative_path: string;
  from_version?: number | null;
  to_version?: number | null;
  versions: Array<{ version: number; note: string; created_at: string }>;
  diff: string;
}

export interface ProjectDetail {
  state: ProjectState;
  config: ProjectProviderConfig;
  artifacts: ArtifactFileInfo[];
  sources: SourceDocument[];
  checkpoints: CheckpointRow[];
  run_history: RunHistoryRow[];
}

export interface ProviderStatus {
  provider_id: string;
  kind: "api" | "cli" | "mock";
  available: boolean;
  detail: string;
  default_model?: string | null;
}

export interface DoctorReport {
  product: string;
  python_version: string;
  workspaces_dir: string;
  skills_dir: string;
  enable_local_clis: boolean;
  default_provider: string;
  recommended_provider: string;
  roles_count: number;
  skills_count: number;
  playbooks_count?: number;
  lessons_count?: number;
  knowledge_bases_count: number;
  providers: ProviderStatus[];
  bridges: BridgeStatus[];
}

export interface PlaybookDefinition {
  id: string;
  name: string;
  description: string;
  recommended_skip_stages: string[];
  discovery_hints: string[];
  seat_modes: Record<string, SeatMode>;
}

export interface LessonLearned {
  id: string;
  title: string;
  category: string;
  what_happened: string;
  preventive_rule: string;
  tags: string[];
  source_project_id: string;
  created_at: string;
}

export interface TraceabilityNode {
  id: string;
  kind: string;
  stage: string;
  label: string;
  priority: string;
  artifact_path: string;
}

export interface TraceabilityEdge {
  source: string;
  target: string;
  relation: string;
}

export interface TraceabilityGraph {
  project_id: string;
  generated_at: string;
  nodes: TraceabilityNode[];
  edges: TraceabilityEdge[];
  metrics: Record<string, number>;
  orphan_node_ids: string[];
  mermaid: string;
}

export interface ImpactAnalysisResult {
  project_id: string;
  trigger_node_id?: string | null;
  change_description: string;
  upstream_nodes: TraceabilityNode[];
  downstream_nodes: TraceabilityNode[];
  affected_stages: string[];
  affected_artifacts: string[];
  recommended_actions: string[];
  ai_summary: string;
}

export interface BaselineSummary {
  label: string;
  note: string;
  created_at: string;
  nodes_count: number;
  decisions_count: number;
  stage_versions: Record<string, number>;
}

export interface BaselineComparison {
  from_label: string;
  to_label: string;
  added_nodes: TraceabilityNode[];
  removed_nodes: TraceabilityNode[];
  changed_stages: string[];
  new_decisions_count: number;
}

export interface HandoffTask {
  task_id: string;
  story_id: string;
  title: string;
  specialty: string;
  priority: string;
  story_points: number;
  dependencies: string[];
  filename: string;
  branch_name: string;
  status: string;
  last_provider?: string | null;
  diff_stat: string;
  test_exit_code?: number | null;
  output_preview: string;
  updated_at: string;
}

export interface HandoffManifest {
  project_id: string;
  project_name: string;
  generated_at: string;
  handoff_dir: string;
  exported_to_repo?: string | null;
  files: string[];
  tasks: HandoffTask[];
}

export interface CodingTaskExecutionResult {
  task_id: string;
  branch_name: string;
  provider: string;
  dry_run: boolean;
  status: string;
  command_preview: string;
  output_preview: string;
  diff_stat: string;
  test_exit_code?: number | null;
  message: string;
}

export interface AuthUser {
  email: string;
  name: string;
  role: "owner" | "editor" | "viewer" | string;
  created_at: string;
}

export interface OTPChallengeResult {
  email: string;
  expires_in_seconds: number;
  dev_otp_preview?: string | null;
  message: string;
}

export interface ArtifactComment {
  id: string;
  artifact_path: string;
  section_ref: string;
  author_name: string;
  author_email: string;
  body: string;
  resolved: boolean;
  created_at: string;
}

export interface DecisionVote {
  id: string;
  target_id: string;
  voter_name: string;
  voter_email: string;
  vote: "approve" | "concern" | "reject";
  note: string;
  created_at: string;
}

export interface AuditEvent {
  id: string;
  actor_name: string;
  actor_email: string;
  actor_role: string;
  action: string;
  target: string;
  detail: string;
  created_at: string;
}

export interface MaskedKeyInfo {
  provider_id: string;
  masked_key: string;
  owner_email: string;
  updated_at: string;
}

export interface JPackImportResult {
  pack_id: string;
  name: string;
  version: string;
  installed_skills: string[];
  installed_playbooks: string[];
  skipped_files: string[];
  message: string;
}

export interface SpreadsheetPreview {
  relative_path: string;
  sheets: Array<{
    name: string;
    rows: string[][];
  }>;
}

export const STAGE_LABELS: Record<StageName, string> = {
  discovery: "1. Discovery",
  business: "2. Negócio & FinOps",
  strategy: "3. Roadmap & MVP",
  ux: "4. UX & Protótipos",
  backlog: "5. Backlog & RACI",
  architect: "6. Tech & Contratos",
  security_qa: "7. AppSec, Pentest & QA",
  export: "8. Pacote & Minerva",
};

export const STAGE_SEQUENCE: StageName[] = [
  "discovery",
  "business",
  "strategy",
  "ux",
  "backlog",
  "architect",
  "security_qa",
  "export",
];

export const OPTIONAL_STAGES: StageName[] = ["business", "ux", "security_qa"];
