# Changelog — Jarvis

Todas as mudanças notáveis do **Jarvis** (*Time de Criação Híbrido, orquestrado por IA com validação humana*) são documentadas neste arquivo.

## [1.0.0] - 2026-12-27

### Lançamento Inicial Completo (v1.0.0 — Ondas 1 a 4 + MCP Híbrido + Rebrand Hybrid Nexus)

- **Time de Criação Híbrido (16 Papéis, 4 Modos):** suporte a cadeiras `agent`, `hybrid`, `human` e `off`, configuráveis por projeto na Web UI, CLI (`jarvis squad`) e MCP (`jarvis_update_squad`).
- **Motor Misto de Skills (14 Oficiais):** 9 skills determinísticas (0 tokens: `rice-calculator`, `finops-calculator`, `backlog-integrity-audit`, `diagram-linter`, `openapi-linter`, `sql-ddl-linter`, `stage-consistency-audit`, `security-qa-audit`, `traceability-audit`) e 5 skills de IA (`SKILL.md`).
- **5 Playbooks Prontos:** `saas-b2b`, `app-mobile`, `api-microservice`, `produto-ia-rag` e `ecommerce` + Memória de Lições Aprendidas Cross-Project (`[LESSON-XX]`).
- **Pipeline Modular de 8 Etapas + Decision Gates:**
  - Discovery Multi-Rodada com Radar de 7 dimensões;
  - Business & FinOps 12M (`viabilidade-custos.xlsx` com fórmulas dinâmicas);
  - Estratégia, Roadmap & MVP (`roadmap.xlsx` RICE + Gantt);
  - UX & Protótipos HTML interativos em `<iframe sandbox>` (`data-minerva-section`);
  - Backlog BDD/Gherkin (`.md`, `.xlsx`, `.csv`);
  - Tech Spec, ADRs, `openapi.yaml` (3.1), `schema.sql`, `tracking-plan.xlsx`, Mermaid e `sequencediagram.org` (`.sd`);
  - AppSec (STRIDE/OWASP + Pentest), QA e LGPD;
  - Exportação completa (`DOCX`, `PDF`, `XLSX` RACI/Gantt/Riscos e `.zip`).
- **Context Hub Multimodal (`[SRC-XX]`):** ingestão de PDF, DOCX, Markdown/texto, imagens/prints (Vision via Gemini/OpenAI) e áudio (Speech-to-Text automático via Gemini Audio/OpenAI Whisper) com leitura ao vivo do Cofre BYOK.
- **Stream ao Vivo (SSE) & Sala de Guerra:** transmissão em tempo real (`EventSource`) na Web UI dos passos da Squad, pareceres individuais da Revisão Cruzada paralela e auditorias 0-token.
- **Governança & Dev-Ready Handoff:** Edição inline, refinamento cirúrgico de trecho, Diff visual, Grafo de Rastreabilidade (0 tokens), Análise de Impacto (BFS), Baselines (`v1.0`/`v1.1`), geração `09-handoff/` (`CLAUDE.md`, `AGENTS.md`, `specs/`, `tasks/` ordenadas topologicamente) e Orquestrador de Coding Agents (`dry-run` / `--execute`).
- **Colaboração Beta, Segurança BYOK & Self-Hosted:** Auth OTP 6 dígitos + tokens HMAC/RBAC, Comentários, Votos, Auditoria, Cofre BYOK criptografado (Encrypt-then-MAC), Marketplace `.jpack` (SHA-256) e stack Docker Compose 1-comando (+ profile `postgres` / `redis`).
- **3 Interfaces Unificadas:** Web UI (Rebrand **Hybrid Nexus** Dark & Light Mode), CLI global (`jarvis` / `pf` com 25 comandos e banner ANSI) e Servidor MCP Híbrido (`stdio` local + `/api/mcp` remoto com 18 tools e 4 resources).
- **Documentação & Roadmap:** [README.md](./README.md), 10 guias em `docs/` e planilha executiva [jarvis-roadmap-acompanhamento.xlsx](./docs/jarvis-roadmap-acompanhamento.xlsx).
