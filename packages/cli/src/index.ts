#!/usr/bin/env node
import fs from "node:fs";
import path from "node:path";
import readline from "node:readline/promises";
import { stdin as input, stdout as output } from "node:process";
import { fileURLToPath } from "node:url";
import { Command } from "commander";
import { STAGE_LABELS, STAGE_SEQUENCE, type SeatMode, type StageName } from "@productforge/shared";
import { EngineClient } from "./client.js";
import { ensureEngineRunning, openInBrowser } from "./engine-manager.js";
import {
  formatDoctorStatus,
  formatSeatModeBadge,
  formatSkillKindBadge,
  renderJarvisBanner,
  type SkillRuntimeKind,
  type SquadSeatMode,
} from "./banner.js";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const program = new Command();

program
  .name("jarvis")
  .description("Jarvis CLI — Time de criação híbrido, orquestrado por IA com validação humana")
  .version("1.0.0");

async function withEngine<T>(fn: (client: EngineClient, baseUrl: string) => Promise<T>): Promise<T> {
  const managed = await ensureEngineRunning();
  try {
    const client = new EngineClient(managed.baseUrl);
    return await fn(client, managed.baseUrl);
  } finally {
    if (managed.spawnedByCli) {
      managed.stop();
    }
  }
}

program
  .command("doctor")
  .description("Diagnostica Python, Papéis/Skills, Provedores de IA e Bridges (Ultron, Alexandria, Minerva)")
  .action(async () => {
    await withEngine(async (client) => {
      const r = await client.doctor();
      console.log(
        renderJarvisBanner({
          version: "1.0.0",
          rolesCount: r.roles_count,
          skillsCount: r.skills_count,
          provider: r.recommended_provider,
        }),
      );
      console.log(`Python:            ${r.python_version}`);
      console.log(`Workspaces:        ${r.workspaces_dir}`);
      console.log(`Papéis / Skills:   ${r.roles_count} papéis | ${r.skills_count} skills | ${r.knowledge_bases_count} KBs`);
      console.log(`Recomendado agora: ${r.recommended_provider}\n`);
      console.log("Provedores de IA:");
      for (const p of r.providers) {
        console.log(
          `  ${formatDoctorStatus(`${p.provider_id.padEnd(15)} (${p.kind.padEnd(4)})`, p.available ? "ok" : "off", p.detail)}`,
        );
      }
      console.log("\nIntegrações Opcionais (Bridges):");
      for (const b of r.bridges) {
        console.log(`  [${b.mode.toUpperCase().padEnd(9)}] ${b.name.padEnd(11)} - ${b.detail}`);
      }
      console.log("");
    });
  });

program
  .command("roles")
  .description("Lista o catálogo dos 16 papéis especialistas da Squad Híbrida")
  .action(async () => {
    await withEngine(async (client) => {
      const roles = await client.listRoles();
      console.log(`\n=== Catálogo de Papéis (${roles.length}) ===`);
      for (const r of roles) {
        console.log(
          `  - ${r.id.padEnd(16)} | ${r.name.padEnd(32)} | ${formatSeatModeBadge(r.default_mode as SquadSeatMode)} | ${r.area}`,
        );
      }
      console.log("");
    });
  });

program
  .command("skills")
  .description("Lista todas as Skills versionáveis (AI, Determinísticas e Híbridas)")
  .action(async () => {
    await withEngine(async (client) => {
      const skills = await client.listSkills();
      console.log(`\n=== Catálogo de Skills (${skills.length}) ===`);
      for (const s of skills) {
        console.log(
          `  - ${formatSkillKindBadge(s.kind as SkillRuntimeKind)} ${s.id.padEnd(26)} | ${s.name}`,
        );
      }
      console.log("");
    });
  });

program
  .command("playbooks")
  .description("Lista os Playbooks prontos de Squad (SaaS B2B, Mobile, API, IA/RAG, E-commerce)")
  .action(async () => {
    await withEngine(async (client) => {
      const list = await client.listPlaybooks();
      console.log(`\n=== Playbooks de Squad (${list.length}) ===`);
      for (const pb of list) {
        console.log(`  - ${pb.id.padEnd(18)} | ${pb.name} — ${pb.description}`);
      }
      console.log("");
    });
  });

program
  .command("lessons")
  .description("Lista a Memória de Lições Aprendidas Cross-Project")
  .action(async () => {
    await withEngine(async (client) => {
      const list = await client.listLessons();
      console.log(`\n=== Lições Aprendidas (${list.length}) ===`);
      for (const l of list) {
        console.log(`  - [${l.id}] (${l.category}) ${l.title} -> ${l.preventive_rule}`);
      }
      console.log("");
    });
  });

program
  .command("init <name>")
  .description("Inicializa um novo projeto com Squad Híbrida")
  .option("-i, --idea <text>", "Descrição inicial da ideia do produto")
  .option("-f, --idea-file <path>", "Arquivo .md/.txt com a ideia")
  .option("-p, --provider <provider>", "Provedor padrão (ex: cli:claude, cli:gemini, api:gemini, mock:demo)")
  .option("--playbook <id>", "Playbook de squad (saas-b2b, app-mobile, api-microservice, produto-ia-rag, ecommerce)")
  .option("-l, --language <lang>", "Idioma", "pt-BR")
  .action(
    async (
      name: string,
      opts: { idea?: string; ideaFile?: string; provider?: string; playbook?: string; language: string }
    ) => {
      let idea = opts.idea || "";
      if (!idea && opts.ideaFile) idea = fs.readFileSync(opts.ideaFile, "utf-8");
      if (!idea) {
        const rl = readline.createInterface({ input, output });
        try {
          idea = await rl.question("Descreva a ideia do produto: ");
        } finally {
          rl.close();
        }
      }
      await withEngine(async (client) => {
        const state = await client.createProject({
          name,
          idea,
          language: opts.language,
          default_provider: opts.provider,
          playbook_id: opts.playbook,
        });
        console.log(`\nProjeto Jarvis criado!`);
        console.log(`  ID:      ${state.id}`);
        console.log(`  Nome:    ${state.name}`);
        console.log(
          `  Squad:   ${state.squad.seats.filter((s) => s.mode === "agent" || s.mode === "hybrid").length} especialistas ativos`
        );
        console.log(`\nPróximos passos: jarvis attach ${state.id} <doc.pdf> | jarvis run ${state.id} | jarvis ui\n`);
      });
    }
  );

program
  .command("list")
  .description("Lista todos os projetos no workspace")
  .action(async () => {
    await withEngine(async (client) => {
      const projects = await client.listProjects();
      if (!projects.length) {
        console.log('\nNenhum projeto encontrado. Crie um com: jarvis init "Meu Produto" --idea "..."\n');
        return;
      }
      console.log("\nProjetos Jarvis:");
      for (const p of projects) {
        console.log(
          `  - ${p.id.padEnd(24)} | ${p.name.padEnd(24)} | Etapa: ${p.current_stage.padEnd(10)} | Agentes: ${p.active_agents_count} | Decisões: ${p.decisions_count}`
        );
      }
      console.log("");
    });
  });

program
  .command("squad <projectId>")
  .description("Visualiza ou ajusta a Squad Híbrida do projeto")
  .option("-s, --set <pair...>", "Define cadeira papel=modo (ex: pm=agent architect=human mobile=off)")
  .action(async (projectId: string, opts: { set?: string[] }) => {
    await withEngine(async (client) => {
      const detail = await client.getProject(projectId);
      const roster = detail.state.squad;
      if (opts.set && opts.set.length > 0) {
        for (const pair of opts.set) {
          const [roleId, mode] = pair.split("=");
          const seat = roster.seats.find((s) => s.role_id === roleId);
          if (seat && ["agent", "hybrid", "human", "off"].includes(mode)) {
            seat.mode = mode as SeatMode;
          }
        }
        await client.updateSquad(projectId, roster);
        console.log("\nSquad Híbrida atualizada!");
      }
      console.log(`\n=== Squad Híbrida — ${detail.state.name} ===`);
      for (const s of roster.seats) {
        console.log(`  [${s.mode.toUpperCase().padEnd(6)}] ${s.role_id.padEnd(16)} - ${s.name}`);
      }
      console.log("");
    });
  });

program
  .command("attach <projectId> <filePath>")
  .description("Anexa documento (PDF, DOCX, TXT/MD, print ou áudio) ao Context Hub do projeto")
  .option("-n, --notes <text>", "Notas adicionais sobre este anexo", "")
  .action(async (projectId: string, filePath: string, opts: { notes: string }) => {
    await withEngine(async (client) => {
      const doc = await client.attachSource(projectId, filePath, opts.notes);
      console.log(`\nAnexo ingerido no Context Hub como [${doc.id}]: ${doc.filename} (${doc.kind}, ${doc.size_bytes} bytes)`);
      console.log(`Resumo: ${doc.summary}\n`);
    });
  });

program
  .command("status <projectId>")
  .description("Exibe status detalhado das etapas, score, artefatos, anexos e decisões")
  .action(async (projectId: string) => {
    await withEngine(async (client) => {
      const d = await client.getProject(projectId);
      console.log(`\n=== ${d.state.name} (${d.state.id}) ===`);
      console.log(`Provedor padrão: ${d.config.default_provider} | Tokens estimados: ${d.state.total_tokens_est}`);
      console.log(`Context Hub:     ${d.sources.length} anexo(s) | Checkpoints: ${d.checkpoints.length}`);
      console.log("\nPipeline:");
      for (const st of STAGE_SEQUENCE) {
        const rec = d.state.stages[st];
        const q = rec.quality_score != null ? `Score ${rec.quality_score}/100` : "-";
        console.log(`  ${STAGE_LABELS[st].padEnd(22)} | ${rec.status.padEnd(22)} | v${rec.version} | ${q}`);
      }
      console.log(`\nArtefatos (${d.artifacts.length}):`);
      for (const a of d.artifacts) {
        console.log(`  - ${a.relative_path} (${a.kind}, ${a.size_bytes} bytes)`);
      }
      console.log(`\nDecision Log: ${d.state.decision_log.length} decisão(ões)\n`);
    });
  });

program
  .command("run <projectId> [stage]")
  .description("Executa a etapa com Discovery Radar multi-rodada, Revisão Cruzada e Skills Determinísticas")
  .option("--skip-clarify", "Pula perguntas de clarificação e gera direto")
  .option("--resume", "Retoma do último checkpoint salvo")
  .option("-p, --provider <provider>", "Sobrescreve o provedor")
  .action(
    async (
      projectId: string,
      stageArg: string | undefined,
      opts: { skipClarify?: boolean; resume?: boolean; provider?: string }
    ) => {
      await withEngine(async (client) => {
        const detail = await client.getProject(projectId);
        const stage = (stageArg as StageName | undefined) || detail.state.current_stage;

        if (stage === "export") {
          const exported = await client.exportProject(projectId);
          console.log(`\nPacote final exportado (${exported.artifacts.length} arquivos).\n`);
          return;
        }

        const answers: Record<string, string> = {};
        if (!opts.skipClarify && !opts.resume) {
          console.log(`\n[1/2] Executando rodada de clarificação / Radar para '${stage}'...`);
          const clarified = await client.clarifyStage(projectId, stage, undefined, opts.provider);
          const rec = clarified.stages[stage];
          if (rec.discovery_radar) {
            console.log(`\nDiscovery Radar — Prontidão geral: ${rec.discovery_radar.overall_readiness}%`);
            for (const dim of rec.discovery_radar.dimensions) {
              console.log(`  - ${dim.label.padEnd(24)}: ${String(dim.score).padStart(3)}% (${dim.gap_summary})`);
            }
          }
          const unanswered = rec.clarifications.filter((q) => !q.answer);
          if (unanswered.length > 0) {
            const rl = readline.createInterface({ input, output });
            try {
              console.log("\nResponda para direcionar a squad (Enter para pular):");
              for (const q of unanswered) {
                console.log(`\n${q.id}: ${q.question}`);
                if (q.suggested_options.length) console.log(`  Opções: ${q.suggested_options.join(" | ")}`);
                const ans = (await rl.question("  Sua resposta: ")).trim();
                if (ans) answers[q.id] = ans;
              }
            } finally {
              rl.close();
            }
          }
        }

        console.log(`\n[2/2] Executando Squad + Revisão Cruzada + Skills Determinísticas para '${stage}'...`);
        const updated = await client.runStage(projectId, stage, answers, opts.provider, Boolean(opts.resume));
        const rec = updated.stages[stage];
        console.log(`\nEtapa '${stage}' concluída (v${rec.version}) | Quality Score: ${rec.quality_score ?? "-"}/100`);
        if (rec.deterministic_checks?.length) {
          console.log("Skills Determinísticas (0 tokens):");
          for (const ck of rec.deterministic_checks) {
            console.log(`  - [${ck.passed ? "PASS" : "WARN"}] ${ck.skill_name}: ${ck.score}/100`);
          }
        }
        if (rec.cross_reviews?.length) {
          console.log(`Revisão Cruzada na Sala de Guerra (${rec.cross_reviews.length} pareceres):`);
          for (const rv of rec.cross_reviews) {
            console.log(`  - ${rv.role_name}: ${rv.verdict} (${rv.score}/100)`);
          }
        }
        console.log("Artefatos gerados:");
        for (const f of rec.artifacts) console.log(`  - ${f}`);
        console.log(`\nPróximo passo: jarvis approve ${projectId} ${stage}\n`);
      });
    }
  );

program
  .command("refine <projectId> <stage>")
  .description("Solicita refinamento direcionado antes de aprovar o Gate")
  .requiredOption("-f, --feedback <text>", "Feedback de ajuste")
  .option("-p, --provider <provider>", "Sobrescreve provedor")
  .action(async (projectId: string, stage: StageName, opts: { feedback: string; provider?: string }) => {
    await withEngine(async (client) => {
      const updated = await client.refineStage(projectId, stage, opts.feedback, opts.provider);
      console.log(`\nNova versão v${updated.stages[stage].version} gerada! Use 'jarvis diff' para comparar.\n`);
    });
  });

program
  .command("approve <projectId> <stage>")
  .description("Aprova o Decision Gate e libera a próxima etapa")
  .option("-n, --note <text>", "Nota para o Decision Log")
  .action(async (projectId: string, stage: StageName, opts: { note?: string }) => {
    await withEngine(async (client) => {
      const updated = await client.approveStage(projectId, stage, opts.note);
      console.log(`\nGate '${stage}' aprovado! Próxima etapa: ${STAGE_LABELS[updated.current_stage]}\n`);
    });
  });

program
  .command("skip <projectId> <stage>")
  .description("Pula uma etapa modular opcional (business, ux, security_qa) e libera a próxima")
  .option("-r, --reason <text>", "Motivo para registrar no Decision Log")
  .action(async (projectId: string, stage: StageName, opts: { reason?: string }) => {
    await withEngine(async (client) => {
      const updated = await client.skipStage(projectId, stage, opts.reason);
      console.log(`\nEtapa '${stage}' pulada. Próxima etapa: ${STAGE_LABELS[updated.current_stage]}\n`);
    });
  });

program
  .command("war-room <projectId> <question>")
  .description("Convoca especialistas da Squad Híbrida para debater e destravar uma decisão")
  .option("-r, --roles <csv>", "Lista de papéis separados por vírgula (ex: pm,architect,appsec)")
  .option("--save", "Salvar consenso automaticamente no Decision Log")
  .action(async (projectId: string, question: string, opts: { roles?: string; save?: boolean }) => {
    await withEngine(async (client) => {
      const roleIds = opts.roles ? opts.roles.split(",").map((s) => s.trim()).filter(Boolean) : undefined;
      const res = await client.summonWarRoom(projectId, question, roleIds);
      console.log(`\n=== Sala de Guerra (${res.roles_summoned.join(", ")}) ===`);
      for (const p of res.perspectives) {
        console.log(`\n[${p.role_name}] ${p.analysis}`);
        for (const rec of p.key_recommendations) console.log(`  • ${rec}`);
      }
      console.log(`\nSíntese: ${res.synthesis}\n`);
      if (opts.save) {
        const entry = await client.recordDecision(projectId, {
          title: res.recommended_decision_title,
          context: question,
          decision: res.recommended_decision_summary,
          rationale: res.synthesis,
          stage: "war_room",
          source: "war_room",
        });
        console.log(`Consenso registrado no Decision Log como ${entry.id}.\n`);
      }
    });
  });

program
  .command("advise <projectId> <question>")
  .description("Consulta o Decision Advisor com todo o contexto do projeto")
  .option("-s, --stage <stage>", "Etapa em foco")
  .option("-p, --provider <provider>", "Provedor")
  .option("--save", "Gravar recomendação no Decision Log")
  .action(async (projectId: string, question: string, opts: { stage?: string; provider?: string; save?: boolean }) => {
    await withEngine(async (client) => {
      const advice = await client.askAdvisor(projectId, question, opts.stage, opts.provider);
      console.log(`\n${advice.direct_answer}\nRecomendação: ${advice.recommendation}\n`);
      if (opts.save) {
        const entry = await client.recordDecision(projectId, {
          title: advice.suggested_decision_title,
          context: question,
          decision: advice.suggested_decision_summary,
          rationale: advice.recommendation,
          stage: opts.stage || "general",
          source: "advisor",
        });
        console.log(`Registrado no Decision Log como ${entry.id}.\n`);
      }
    });
  });

program
  .command("diff <projectId> <artifactPath>")
  .description("Mostra o Diff unificado entre versões de um artefato")
  .action(async (projectId: string, artifactPath: string) => {
    await withEngine(async (client) => {
      const d = await client.diffArtifact(projectId, artifactPath);
      if (!d.diff) {
        console.log(`\nNenhuma diferença encontrada (${d.versions.length} versão(ões) registrada(s)).\n`);
        return;
      }
      console.log(`\n=== Diff ${d.relative_path} (v${d.from_version} -> v${d.to_version}) ===\n${d.diff}\n`);
    });
  });

program
  .command("export <projectId>")
  .description("Exporta todos os artefatos (MD, PDF, DOCX, XLSX/Gantt/RACI, CSV, Mermaid, .sd e ZIP)")
  .action(async (projectId: string) => {
    await withEngine(async (client) => {
      const result = await client.exportProject(projectId);
      console.log(`\nExportação concluída (${result.artifacts.length} arquivos):`);
      for (const a of result.artifacts) console.log(`  - ${a.relative_path}`);
      console.log("");
    });
  });

program
  .command("publish <projectId>")
  .description("Publica documentos e artefatos HTML do projeto na Minerva como Rascunho")
  .action(async (projectId: string) => {
    await withEngine(async (client) => {
      const res = await client.publishMinerva(projectId);
      console.log(`\n[${res.mode.toUpperCase()}] ${res.message}`);
      if (res.portal_url) console.log(`Portal Minerva: ${res.portal_url}`);
      console.log("");
    });
  });

program
  .command("trace <projectId>")
  .description("Exibe o Grafo de Rastreabilidade determinístico e cobertura QA (0 tokens)")
  .action(async (projectId: string) => {
    await withEngine(async (client) => {
      const g = await client.getTraceability(projectId);
      console.log(`\n=== Grafo de Rastreabilidade — ${projectId} ===`);
      console.log(`Nós: ${g.metrics.total_nodes} | Arestas: ${g.metrics.total_edges} | Cobertura QA: ${g.metrics.qa_coverage_pct}% | Órfãos: ${g.metrics.orphan_count}\n`);
      for (const n of g.nodes) {
        console.log(`  [${n.kind.padEnd(6)}] ${n.id.padEnd(12)} (${n.stage.padEnd(11)}) - ${n.label}`);
      }
      console.log("");
    });
  });

program
  .command("impact <projectId>")
  .description("Executa Análise de Impacto determinística sobre um nó ou mudança proposta")
  .option("-n, --node <id>", "ID do nó no grafo (ex: US-01, F01, THR-01)")
  .option("-c, --change <text>", "Descrição da mudança proposta", "")
  .action(async (projectId: string, opts: { node?: string; change: string }) => {
    await withEngine(async (client) => {
      const res = await client.analyzeImpact(projectId, opts.node, opts.change);
      console.log(`\n=== Análise de Impacto (${res.trigger_node_id ?? "texto"}) ===`);
      console.log(res.ai_summary);
      console.log(`Etapas afetadas: ${res.affected_stages.join(", ") || "nenhuma"}`);
      for (const act of res.recommended_actions) console.log(`  • ${act}`);
      console.log("");
    });
  });

program
  .command("baseline <projectId> <label>")
  .description("Cria uma Baseline versionada do projeto (ex: v1.0, v1.1)")
  .option("-n, --note <text>", "Nota da baseline", "")
  .action(async (projectId: string, label: string, opts: { note: string }) => {
    await withEngine(async (client) => {
      const b = await client.saveBaseline(projectId, label, opts.note);
      console.log(`\nBaseline '${b.label}' salva (${b.nodes_count} nós, ${b.decisions_count} decisões).\n`);
    });
  });

program
  .command("handoff <projectId>")
  .description("Gera o Pacote Dev-Ready (CLAUDE.md, AGENTS.md, specs/ e tasks/ ordenadas topologicamente)")
  .option("-t, --target-repo <path>", "Opcional: copia pacote direto para a raiz do repositório alvo")
  .action(async (projectId: string, opts: { targetRepo?: string }) => {
    await withEngine(async (client) => {
      const m = await client.generateHandoff(projectId, opts.targetRepo);
      console.log(`\nPacote Dev-Ready gerado (${m.files.length} arquivos, ${m.tasks.length} tasks ordenadas):`);
      for (const t of m.tasks) {
        console.log(`  - ${t.task_id} [${t.specialty.padEnd(9)}] (${t.story_id}) ${t.title} -> branch ${t.branch_name}`);
      }
      if (m.exported_to_repo) console.log(`\nCopiado para repositório: ${m.exported_to_repo}`);
      console.log("");
    });
  });

program
  .command("code-task <projectId> <taskId>")
  .description("Executa ou simula (dry-run) uma task aprovada com Coding Agent em branch isolada")
  .option("-p, --provider <id>", "Provedor coding agent", "cli:claude")
  .option("-t, --target-repo <path>", "Repositório alvo (necessário com --execute)")
  .option("--test-cmd <cmd>", "Comando de teste pós-execução")
  .option("--execute", "Executa de verdade (por padrão roda em modo seguro dry-run)")
  .action(
    async (
      projectId: string,
      taskId: string,
      opts: { provider: string; targetRepo?: string; testCmd?: string; execute?: boolean }
    ) => {
      await withEngine(async (client) => {
        const res = await client.executeCodingTask(projectId, {
          task_id: taskId,
          provider: opts.provider,
          target_repo_path: opts.targetRepo,
          test_command: opts.testCmd,
          dry_run: !opts.execute,
        });
        console.log(`\n[${res.status.toUpperCase()}] ${res.message}`);
        console.log(`Comando: ${res.command_preview}\n`);
      });
    }
  );

program
  .command("byok-set <providerId> <apiKey>")
  .description("Armazena chave de API criptografada no cofre BYOK (api:gemini, api:openai, api:anthropic)")
  .action(async (providerId: string, apiKey: string) => {
    await withEngine(async (client) => {
      const info = await client.setByokKey(providerId, apiKey);
      console.log(`\nChave BYOK salva com criptografia: ${info.provider_id} (${info.masked_key})\n`);
    });
  });

program
  .command("pack-export <name>")
  .description("Empacota Skills e Playbooks em um arquivo .jpack compartilhável")
  .option("-o, --out <path>", "Caminho do arquivo .jpack de saída", "jarvis-pack.jpack")
  .action(async (name: string, opts: { out: string }) => {
    await withEngine(async (client) => {
      const saved = await client.exportJPack(name, opts.out);
      console.log(`\nPacote .jpack exportado com sucesso em: ${saved}\n`);
    });
  });

program
  .command("pack-import <filePath>")
  .description("Importa e valida um pacote .jpack de Skills e Playbooks")
  .option("--allow-code", "Permite instalar executores determinísticos .py confiáveis", false)
  .action(async (filePath: string, opts: { allowCode: boolean }) => {
    await withEngine(async (client) => {
      const res = await client.importJPack(filePath, Boolean(opts.allowCode));
      console.log(`\n${res.message}`);
      if (res.skipped_files.length) console.log(`Ignorados por segurança: ${res.skipped_files.join(", ")}`);
      console.log("");
    });
  });

program
  .command("comment <projectId> <artifactPath> <text>")
  .description("Adiciona comentário colaborativo em um artefato do projeto")
  .action(async (projectId: string, artifactPath: string, text: string) => {
    await withEngine(async (client) => {
      const c = await client.addComment(projectId, artifactPath, text);
      console.log(`\nComentário ${c.id} registrado por ${c.author_name} em ${c.artifact_path}.\n`);
    });
  });

program
  .command("audit <projectId>")
  .description("Exibe a trilha de auditoria do projeto")
  .action(async (projectId: string) => {
    await withEngine(async (client) => {
      const events = await client.listAudit(projectId);
      console.log(`\n=== Trilha de Auditoria — ${projectId} (${events.length}) ===`);
      for (const e of events) {
        console.log(`  [${e.id}] ${e.created_at.slice(0, 19)} | ${e.actor_name} (${e.actor_role}) | ${e.action} -> ${e.target}`);
      }
      console.log("");
    });
  });

program
  .command("mcp-config")
  .description("Exibe os snippets prontos de configuração do Jarvis MCP (Local stdio e Remoto /api/mcp)")
  .option("-u, --url <url>", "URL base do Jarvis Remoto/Self-Hosted", "http://127.0.0.1:8765")
  .option("--json", "Imprime apenas o bloco JSON do mcpServers (stdio)")
  .action((opts: { url: string; json?: boolean }) => {
    const repoRoot = path.resolve(__dirname, "..", "..", "..");
    const mcpLocalEntry = path.join(repoRoot, "packages", "mcp-local", "dist", "index.js");
    const remoteEndpoint = `${opts.url.replace(/\/+$/, "")}/api/mcp`;

    const stdioSnippet = {
      mcpServers: {
        jarvis: {
          command: "node",
          args: [mcpLocalEntry],
        },
      },
    };

    const remoteSnippet = {
      mcpServers: {
        "jarvis-remote": {
          url: remoteEndpoint,
        },
      },
    };

    if (opts.json) {
      console.log(JSON.stringify(stdioSnippet, null, 2));
      return;
    }

    console.log("\n=== Jarvis Hybrid MCP Server — Configuração Pronta ===");
    console.log("Expondo 18 tools (Squad, Radar, Sala de Guerra, Traceability, Impacto, Handoff, Minerva) + 4 resources.\n");
    console.log("1) Modo Local (stdio — inicia/conecta o Core Engine automaticamente):");
    console.log("   Compatível com Antigravity, Claude Code, Gemini CLI, Codex e Cursor:\n");
    console.log(JSON.stringify(stdioSnippet, null, 2));
    console.log("\n2) Modo Remoto / Self-Hosted (Streamable HTTP JSON-RPC 2.0):");
    console.log(`   Endpoint: ${remoteEndpoint}\n`);
    console.log(JSON.stringify(remoteSnippet, null, 2));
    console.log("\nDica: Para conectar o stdio local a um Jarvis remoto/VPS com OTP Auth, defina:");
    console.log('      env: { "JARVIS_ENGINE_URL": "https://jarvis.suaempresa.com", "JARVIS_API_TOKEN": "<token>" }\n');
  });

program
  .command("ui")
  .description("Inicia o Jarvis Core Engine e abre a Web UI local")
  .option("-p, --port <port>", "Porta local", "8765")
  .option("--no-open", "Não abrir automaticamente o navegador")
  .action(async (opts: { port: string; open: boolean }) => {
    const managed = await ensureEngineRunning(Number(opts.port));
    console.log(renderJarvisBanner({ version: "1.0.0" }));
    console.log(`Jarvis rodando em: ${managed.baseUrl}`);
    console.log("Pressione Ctrl+C para encerrar.\n");
    if (opts.open) openInBrowser(managed.baseUrl);
    const shutdown = () => {
      if (managed.spawnedByCli) managed.stop();
      process.exit(0);
    };
    process.on("SIGINT", shutdown);
    process.on("SIGTERM", shutdown);
    await new Promise(() => {});
  });

program.parseAsync(process.argv).catch((err: unknown) => {
  console.error(`\nErro: ${err instanceof Error ? err.message : String(err)}\n`);
  process.exit(1);
});
