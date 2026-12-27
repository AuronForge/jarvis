import { useEffect, useState } from "react";
import { CheckCircle2, KeyRound, MessageSquare, Shield, ThumbsDown, ThumbsUp, UserPlus, X } from "lucide-react";
import type {
  ArtifactComment,
  ArtifactFileInfo,
  AuditEvent,
  AuthUser,
  DecisionLogEntry,
  DecisionVote,
} from "@productforge/shared";
import { api } from "../api";

interface Props {
  open: boolean;
  onClose: () => void;
  projectId: string;
  projectName: string;
  artifacts: ArtifactFileInfo[];
  decisions: DecisionLogEntry[];
}

export function CollaborationModal({ open, onClose, projectId, projectName, artifacts, decisions }: Props) {
  const [tab, setTab] = useState<"comments" | "team" | "audit">("comments");
  const [me, setMe] = useState<{ auth_mode: string; user: AuthUser } | null>(null);
  const [members, setMembers] = useState<AuthUser[]>([]);
  const [comments, setComments] = useState<ArtifactComment[]>([]);
  const [votes, setVotes] = useState<DecisionVote[]>([]);
  const [audit, setAudit] = useState<AuditEvent[]>([]);

  // Comment & Vote form
  const [artifactPath, setArtifactPath] = useState("");
  const [commentBody, setCommentBody] = useState("");
  const [voteTarget, setVoteTarget] = useState("gate:discovery");
  const [voteNote, setVoteNote] = useState("");

  // OTP Login & Invite Member
  const [otpEmail, setOtpEmail] = useState("");
  const [otpCode, setOtpCode] = useState("");
  const [otpInfo, setOtpInfo] = useState<string | null>(null);
  const [inviteEmail, setInviteEmail] = useState("");
  const [inviteName, setInviteName] = useState("");
  const [inviteRole, setInviteRole] = useState("editor");

  const loadAll = async () => {
    const [m, t, c, v, a] = await Promise.all([
      api.authMe(),
      api.listTeam(),
      api.listComments(projectId),
      api.listVotes(projectId),
      api.listAudit(projectId),
    ]);
    setMe(m);
    setMembers(t);
    setComments(c);
    setVotes(v);
    setAudit(a);
  };

  useEffect(() => {
    if (!open) return;
    setArtifactPath(artifacts[0]?.relative_path ?? "00-briefing.md");
    loadAll().catch(console.error);
  }, [open, projectId]);

  if (!open) return null;

  const handleAddComment = async () => {
    if (!commentBody.trim()) return;
    await api.addComment(projectId, artifactPath || "00-briefing.md", commentBody.trim());
    setCommentBody("");
    await loadAll();
  };

  const handleVote = async (vote: "approve" | "concern" | "reject") => {
    await api.castVote(projectId, voteTarget, vote, voteNote.trim());
    setVoteNote("");
    await loadAll();
  };

  const handleRequestOtp = async () => {
    if (!otpEmail.trim()) return;
    const res = await api.requestOtp(otpEmail.trim());
    setOtpInfo(res.message);
    if (res.dev_otp_preview) setOtpCode(res.dev_otp_preview);
  };

  const handleVerifyOtp = async () => {
    if (!otpEmail.trim() || !otpCode.trim()) return;
    const res = await api.verifyOtp(otpEmail.trim(), otpCode.trim());
    localStorage.setItem("jarvis_token", res.token);
    setOtpInfo(`Autenticado como ${res.user.name} (${res.user.role}).`);
    await loadAll();
  };

  const handleInvite = async () => {
    if (!inviteEmail.trim() || !inviteName.trim()) return;
    await api.upsertMember(inviteEmail.trim(), inviteName.trim(), inviteRole);
    setInviteEmail("");
    setInviteName("");
    await loadAll();
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4">
      <div className="w-full max-w-4xl rounded-2xl border border-surface-border bg-surface flex flex-col max-h-[92vh]">
        <div className="flex items-center justify-between px-6 py-4 border-b border-surface-border">
          <div className="flex items-center gap-2">
            <MessageSquare className="w-5 h-5 text-jarvis-500" />
            <div>
              <h3 className="text-base font-semibold text-paper">Colaboração Beta & Auditoria — {projectName}</h3>
              <p className="text-xs text-fg-muted">
                Atuando como: <strong className="text-paper">{me?.user.name ?? "Owner"}</strong> ({me?.user.role ?? "owner"}) · Modo:{" "}
                <span className="uppercase text-jarvis-300">{me?.auth_mode ?? "local"}</span>
              </p>
            </div>
          </div>
          <button onClick={onClose} className="text-fg-muted hover:text-paper">
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="flex border-b border-surface-border px-6 pt-2 gap-5">
          <button
            onClick={() => setTab("comments")}
            className={`pb-2.5 text-sm font-medium border-b-2 ${
              tab === "comments" ? "border-sky-500 text-paper" : "border-transparent text-fg-muted"
            }`}
          >
            Comentários ({comments.length}) & Votos ({votes.length})
          </button>
          <button
            onClick={() => setTab("team")}
            className={`pb-2.5 text-sm font-medium border-b-2 ${
              tab === "team" ? "border-jarvis-500 text-paper" : "border-transparent text-fg-muted"
            }`}
          >
            Equipe ({members.length}) & Login OTP
          </button>
          <button
            onClick={() => setTab("audit")}
            className={`pb-2.5 text-sm font-medium border-b-2 ${
              tab === "audit" ? "border-emerald-500 text-paper" : "border-transparent text-fg-muted"
            }`}
          >
            Trilha de Auditoria ({audit.length})
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-6 space-y-5">
          {tab === "comments" && (
            <>
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                {/* Inline Comments */}
                <div className="rounded-xl border border-surface-border bg-ink/60 p-4 space-y-3">
                  <h4 className="text-xs font-semibold uppercase tracking-wider text-jarvis-300">
                    Comentar em Artefato
                  </h4>
                  <select
                    value={artifactPath}
                    onChange={(e) => setArtifactPath(e.target.value)}
                    className="w-full rounded-lg bg-surface border border-surface-border px-2.5 py-1.5 text-xs text-paper"
                  >
                    {artifacts.map((a) => (
                      <option key={a.relative_path} value={a.relative_path}>
                        {a.relative_path}
                      </option>
                    ))}
                  </select>
                  <div className="flex gap-2">
                    <input
                      value={commentBody}
                      onChange={(e) => setCommentBody(e.target.value)}
                      placeholder="Escreva uma observação para a squad..."
                      className="flex-1 rounded-lg bg-surface border border-surface-border px-3 py-1.5 text-xs text-paper"
                    />
                    <button
                      onClick={handleAddComment}
                      className="px-3 py-1.5 rounded-lg bg-petrol-700 hover:bg-jarvis-500 text-xs font-semibold text-paper-fixed"
                    >
                      Enviar
                    </button>
                  </div>
                  <div className="space-y-2 max-h-60 overflow-y-auto">
                    {comments.map((c) => (
                      <div
                        key={c.id}
                        className={`rounded-lg border p-2.5 text-xs ${
                          c.resolved ? "border-surface-border bg-surface/40 opacity-60" : "border-surface-border bg-surface/80"
                        }`}
                      >
                        <div className="flex items-center justify-between">
                          <span className="font-semibold text-paper">{c.author_name}</span>
                          <button
                            onClick={async () => {
                              await api.resolveComment(projectId, c.id);
                              await loadAll();
                            }}
                            className="inline-flex items-center gap-1 text-[11px] text-emerald-400 hover:underline"
                          >
                            <CheckCircle2 className="w-3 h-3" /> {c.resolved ? "Reabrir" : "Resolver"}
                          </button>
                        </div>
                        <p className="text-[10px] font-mono text-jarvis-500">{c.artifact_path}</p>
                        <p className="text-paper mt-1">{c.body}</p>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Decision Voting */}
                <div className="rounded-xl border border-surface-border bg-ink/60 p-4 space-y-3">
                  <h4 className="text-xs font-semibold uppercase tracking-wider text-amber-300">
                    Votação em Gates & Decisões
                  </h4>
                  <select
                    value={voteTarget}
                    onChange={(e) => setVoteTarget(e.target.value)}
                    className="w-full rounded-lg bg-surface border border-surface-border px-2.5 py-1.5 text-xs text-paper"
                  >
                    <option value="gate:discovery">Gate: Discovery</option>
                    <option value="gate:business">Gate: Negócio & FinOps</option>
                    <option value="gate:ux">Gate: UX & Protótipos</option>
                    <option value="gate:architect">Gate: Tech & Contratos</option>
                    <option value="gate:security_qa">Gate: AppSec & QA</option>
                    {decisions.map((d) => (
                      <option key={d.id} value={d.id}>
                        {d.id}: {d.title}
                      </option>
                    ))}
                  </select>
                  <input
                    value={voteNote}
                    onChange={(e) => setVoteNote(e.target.value)}
                    placeholder="Justificativa do voto (opcional)"
                    className="w-full rounded-lg bg-surface border border-surface-border px-3 py-1.5 text-xs text-paper"
                  />
                  <div className="flex gap-2">
                    <button
                      onClick={() => handleVote("approve")}
                      className="flex-1 inline-flex items-center justify-center gap-1 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-semibold text-paper-fixed-fixed"
                    >
                      <ThumbsUp className="w-3.5 h-3.5" /> Aprovar
                    </button>
                    <button
                      onClick={() => handleVote("concern")}
                      className="flex-1 py-1.5 rounded-lg bg-amber-600 hover:bg-amber-500 text-xs font-semibold text-paper-fixed"
                    >
                      Ressalva
                    </button>
                    <button
                      onClick={() => handleVote("reject")}
                      className="flex-1 inline-flex items-center justify-center gap-1 py-1.5 rounded-lg bg-rose-600 hover:bg-rose-500 text-xs font-semibold text-white"
                    >
                      <ThumbsDown className="w-3.5 h-3.5" /> Rejeitar
                    </button>
                  </div>
                  <div className="space-y-1.5 max-h-60 overflow-y-auto">
                    {votes.map((v) => (
                      <div key={v.id} className="rounded-lg border border-surface-border bg-surface/70 p-2.5 text-xs flex justify-between">
                        <div>
                          <span className="font-semibold text-paper">{v.voter_name}</span>{" "}
                          <span className="font-mono text-jarvis-300">{v.target_id}</span>
                          {v.note && <p className="text-fg-muted mt-0.5">{v.note}</p>}
                        </div>
                        <span className="uppercase font-bold text-emerald-300">{v.vote}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </>
          )}

          {tab === "team" && (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              {/* OTP Login */}
              <div className="rounded-xl border border-surface-border bg-ink/60 p-4 space-y-3">
                <div className="flex items-center gap-2 text-xs font-semibold text-jarvis-300">
                  <KeyRound className="w-4 h-4" /> Login Sem Senha (OTP 6 Dígitos)
                </div>
                <div className="flex gap-2">
                  <input
                    value={otpEmail}
                    onChange={(e) => setOtpEmail(e.target.value)}
                    placeholder="colega@empresa.com"
                    className="flex-1 rounded-lg bg-surface border border-surface-border px-3 py-1.5 text-xs text-paper"
                  />
                  <button
                    onClick={handleRequestOtp}
                    className="px-3 py-1.5 rounded-lg bg-petrol-700 hover:bg-jarvis-500 text-xs font-semibold text-paper-fixed"
                  >
                    Gerar OTP
                  </button>
                </div>
                {otpInfo && <p className="text-xs text-amber-300">{otpInfo}</p>}
                <div className="flex gap-2">
                  <input
                    value={otpCode}
                    onChange={(e) => setOtpCode(e.target.value)}
                    placeholder="Código 6 dígitos"
                    className="flex-1 rounded-lg bg-surface border border-surface-border px-3 py-1.5 text-xs text-paper font-mono"
                  />
                  <button
                    onClick={handleVerifyOtp}
                    className="px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-semibold text-paper-fixed-fixed"
                  >
                    Entrar
                  </button>
                </div>
              </div>

              {/* Team Directory */}
              <div className="rounded-xl border border-surface-border bg-ink/60 p-4 space-y-3">
                <div className="flex items-center gap-2 text-xs font-semibold text-emerald-300">
                  <UserPlus className="w-4 h-4" /> Convidar / Gerenciar Equipe Beta
                </div>
                <div className="grid grid-cols-3 gap-2">
                  <input
                    value={inviteName}
                    onChange={(e) => setInviteName(e.target.value)}
                    placeholder="Nome"
                    className="rounded-lg bg-surface border border-surface-border px-2.5 py-1.5 text-xs text-paper"
                  />
                  <input
                    value={inviteEmail}
                    onChange={(e) => setInviteEmail(e.target.value)}
                    placeholder="E-mail"
                    className="rounded-lg bg-surface border border-surface-border px-2.5 py-1.5 text-xs text-paper"
                  />
                  <select
                    value={inviteRole}
                    onChange={(e) => setInviteRole(e.target.value)}
                    className="rounded-lg bg-surface border border-surface-border px-2 py-1.5 text-xs text-paper"
                  >
                    <option value="owner">Owner</option>
                    <option value="editor">Editor</option>
                    <option value="viewer">Viewer</option>
                  </select>
                </div>
                <button
                  onClick={handleInvite}
                  className="px-3.5 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-semibold text-paper-fixed-fixed"
                >
                  Adicionar Membro
                </button>
                <div className="space-y-1.5 pt-1">
                  {members.map((m) => (
                    <div key={m.email} className="flex items-center justify-between text-xs p-2 rounded bg-surface border border-surface-border">
                      <span>
                        <strong className="text-paper">{m.name}</strong> <span className="text-fg-muted">({m.email})</span>
                      </span>
                      <span className="uppercase text-[10px] px-2 py-0.5 rounded bg-petrol-950 text-jarvis-300">{m.role}</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {tab === "audit" && (
            <div className="space-y-2">
              {audit.length === 0 ? (
                <p className="text-xs text-fg-muted">Nenhum evento de auditoria registrado ainda neste projeto.</p>
              ) : (
                audit.map((ev) => (
                  <div key={ev.id} className="rounded-lg border border-surface-border bg-ink/60 p-3 text-xs flex justify-between gap-2">
                    <div>
                      <span className="font-mono text-emerald-400 mr-2">{ev.id}</span>
                      <strong className="text-paper">{ev.actor_name}</strong> ({ev.actor_role}) executou{" "}
                      <code className="text-jarvis-300">{ev.action}</code> em <strong>{ev.target}</strong>
                      {ev.detail && <p className="text-fg-muted mt-0.5">{ev.detail}</p>}
                    </div>
                    <span className="text-[11px] text-fg-muted shrink-0">{ev.created_at.slice(0, 19)}</span>
                  </div>
                ))
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
