# 10 — Roadmap de Evolução do Jarvis

Este documento define o **Roadmap Oficial de Produto e Engenharia do Jarvis** (*Time de Criação Híbrido, orquestrado por IA com validação humana*), partindo do baseline **v1.0 já entregue** até a evolução para **Beta em Time (v1.5)** e **Plataforma SaaS / Ecossistema Aberto (v2.0)**.

> **Planilha de Acompanhamento (Excel com fórmulas dinâmicas, Sprints e Dashboard):** [jarvis-roadmap-acompanhamento.xlsx](./jarvis-roadmap-acompanhamento.xlsx)

---

## Visão Geral dos Horizontes

```mermaid
flowchart LR
    V10["v1.0 · Entregue\nKernel Híbrido, 16 Papéis,\n14 Skills, Web/CLI/MCP,\nRebrand & Docs"] --> V11["v1.1 · Próximas 2–4 sem.\nUso Real com LLMs Vivos,\nGit/SMTP/Docker & Bridges\nReais (Ultron/Alexandria/Minerva)"]
    V11 --> V15["v1.5 · 1–2 meses\nBeta Fechado em Time,\nSSE ao Vivo, Postgres Real,\nGitHub/Linear Sync & PRs"]
    V15 --> V20["v2.0 · 3–6 meses\nSaaS Multi-tenant, Workers\nIsolados, Marketplace Público\n& Drift Spec-vs-Código"]
```

---

## 0. Baseline Atual — v1.0 (Concluído & Verificado)

| Bloco | Status | Entregas Concluídas |
|---|---|---|
| **Kernel & Squad Híbrida** | Concluído | 16 papéis especialistas (`agent`/`hybrid`/`human`/`off`), 5 Playbooks YAML, Motor Misto de 14 Skills (9 determinísticas 0-token + 5 de IA), Lições Aprendidas (`[LESSON-XX]`). |
| **Pipeline Modular (8 Etapas)** | Concluído | Discovery Radar (7 dimensões), Context Hub multimodal (`[SRC-XX]`), FinOps 12M (XLSX com fórmulas), Protótipos HTML (`iframe sandbox`), Backlog BDD, OpenAPI 3.1 + SQL/DDL + Mermaid + `.sd`, AppSec/Pentest/QA/LGPD, Revisão Cruzada paralela e Decision Gates. |
| **Governança & Dev Handoff** | Concluído | Edição inline, Refinamento de trecho, Diff visual, Grafo de Rastreabilidade (0 tokens), Análise de Impacto (BFS), Baselines (`v1.0`/`v1.1`), `09-handoff/` (`CLAUDE.md`, `AGENTS.md`, `specs/`, `tasks/` topológicas) e Coding Agent runner (`dry-run` / `--execute`). |
| **Colaboração, BYOK & Self-Hosted** | Concluído | Auth OTP 6 dígitos + RBAC, Comentários, Votos, Auditoria, Cofre BYOK criptografado, Marketplace `.jpack` (SHA-256) e `Dockerfile` / `docker-compose.yml`. |
| **Interfaces, Marca & Docs** | Concluído | Web UI (Rebrand **Hybrid Nexus** Dark & Light), CLI global (`jarvis` / `pf`, 25 comandos + banner ANSI), MCP Híbrido (`stdio` + `/api/mcp`, 18 tools + 4 resources) e documentação completa (`docs/01` a `docs/10`). |

---

## 1. Horizonte 1 — v1.1: Validação em Uso Real & Prontidão Operacional (2–4 semanas)

**Objetivo:** sair de "funcional e testado com `mock:demo`" para **uso diário confiável em projetos reais** (você + primeiros colegas) com zero atrito operacional.

| Prioridade | Iniciativa | Escopo Prático | Critério de Pronto (DoD) |
|---|---|---|---|
| **P0** | **Calibração com LLMs Vivos** | Executar 2 projetos reais completos usando `cli:claude`, `cli:gemini` e `api:gemini`; ajustar prompts, limites de saída JSON, retry/timeout e custo de tokens por etapa. | 2 projetos reais concluídos do Discovery ao `09-handoff/` com Quality Score ≥ 80 e 0 erros de parse JSON. |
| **P0** | **Versionamento Git & Higiene de Pacotes** | `git init`, `.gitignore` auditado, remoção de `workspaces/productforge-demo`, renomear `productforge.config.example.yaml` → `jarvis.config.example.yaml` e planejar migração limpa de `productforge_engine` → `jarvis_engine`. | Repositório limpo, versionado e sem referências residuais de protótipo para usuários finais. |
| **P0** | **Validação Docker & E-mail OTP Real** | Testar `docker compose up --build` ponta a ponta, adicionar adaptador SMTP / Resend para entrega real do código OTP de 6 dígitos e checklist de endurecimento (`JARVIS_EXPOSE_DEV_OTP=false`). | Subida em VPS limpa em < 3 min com login OTP real por e-mail funcionando. |
| **P1** | **Integrações Reais (Bridges)** | Validar conexão ao vivo (fora do modo fallback) com **Ultron** (memória/decisões), **Alexandria** (KBs corporativas) e **Minerva** (publicação `/p/{slug}` de docs + protótipos HTML). | 1 projeto sincronizado ponta a ponta com as 3 bridges ativas e fallback testado quando offline. |
| **P1** | **Testes E2E de Interface (Playwright)** | Automatizar fluxos críticos da Web UI (criação de projeto, Radar, aprovação de Gate, Dark/Light mode, visualização de planilhas/protótipos/Mermaid). | Pipeline de CI rodando `pytest` + `tsc` + `vite build` + smoke E2E. |

---

## 2. Horizonte 2 — v1.5: Beta Fechado em Time & Fluxo Contínuo com Código (1–2 meses)

**Objetivo:** transformar o Jarvis em uma ferramenta colaborativa robusta para pequenas equipes de produto/engenharia, conectada ao dia a dia de Git e gestão de tarefas.

| Prioridade | Iniciativa | Escopo Prático | Impacto |
|---|---|---|---|
| **P0** | **Persistência PostgreSQL + Redis Real** | Implementar repositório SQL (`SQLAlchemy` / `asyncpg`) opcional quando `DATABASE_URL` estiver definido, mantendo filesystem como modo zero-config local. | Elimina concorrência de escrita em JSON quando múltiplos colegas editam simultaneamente. |
| **P0** | **Streaming SSE em Tempo Real na Web UI** | Consumir `/api/projects/{id}/events` na interface mostrando cada especialista trabalhando, checagens determinísticas rodando e pareceres da Revisão Cruzada aparecendo ao vivo. | Transparência total em execuções de 30–90s com LLMs reais (reduz sensação de espera). |
| **P1** | **RBAC Granular por Projeto & Convites** | Permissões por projeto (`owner`/`editor`/`viewer`), link de convite por e-mail, menções `@usuario` em comentários e exigência opcional de quorum de votos para aprovar um Decision Gate. | Governança real para times híbridos com múltiplos stakeholders. |
| **P1** | **Sync Bidirecional com GitHub / Linear / Jira** | Exportar épicos e User Stories do Backlog direto para Issues (com labels de prioridade/sprint) e criar **Pull Requests automáticos** quando o Coding Agent concluir uma task do `09-handoff/`. | Fecha o ciclo do planejamento até o PR revisável sem copiar/colar. |
| **P1** | **Editor Visual de Skills & Playbooks na UI** | Criar/editar `SKILL.md`, testar Skills Determinísticas contra um JSON de exemplo (playground 0-token) e montar Playbooks customizados diretamente pela interface web. | Permite que PMs e Tech Leads personalizem o time sem editar YAML/Markdown manualmente. |
| **P2** | **Painel FinOps de Consumo do Próprio Jarvis** | Telemetria de tokens, tempo e custo estimado por projeto, etapa, especialista e provedor (com alertas reais de `token_budget_warning`). | Controle financeiro previsível ao escalar para vários projetos. |

---

## 3. Horizonte 3 — v2.0: Plataforma SaaS, Execução Isolada & Continuous Discovery (3–6 meses)

**Objetivo:** preparar o Jarvis para abertura ao público amplo (SaaS ou Enterprise Self-Hosted) com execução segura em escala e inteligência contínua sobre o ciclo de vida do produto.

| Prioridade | Iniciativa | Escopo Prático | Diferencial Estratégico |
|---|---|---|---|
| **P0** | **Multi-Tenancy, SSO & Billing/Quotas** | Organizações isoladas (`org_id`), login SSO (Google, GitHub, OIDC/SAML), planos com cotas gerenciadas ou modo BYOK empresarial. | Viabiliza monetização SaaS e adoção corporativa segura. |
| **P0** | **Fila Distribuída & Coding Agents em Sandbox** | Workers assíncronos (Redis/ARQ) para execuções longas e execução de Coding Agents dentro de containers efêmeros isolados (sem acesso ao host). | Segurança de nível enterprise para execução automatizada de código. |
| **P1** | **Continuous Product Discovery (Spec ↔ Código)** | Analisador que lê o repositório real do produto e compara com o **Grafo de Rastreabilidade** do Jarvis, sinalizando *drift* (endpoints fora do OpenAPI, User Stories sem testes, decisões arquiteturais violadas). | Mantém documentação, arquitetura e backlog vivos após o MVP — não só na criação inicial. |
| **P1** | **Marketplace Público/Privado de `.jpack`** | Registro versionado de pacotes `.jpack` (squads verticais: Fintech, Saúde/HIPAA, GovTech, Indústria) com assinatura criptográfica e curadoria de segurança. | Efeito de rede e reutilização de conhecimento especializado. |
| **P2** | **Suite de Evals Contínuos das Skills** | Benchmark automatizado comparando modelos (Claude, Gemini, GPT) nas 8 etapas usando métricas determinísticas + LLM-as-a-Judge para recomendar automaticamente o melhor modelo por papel. | Garantia mensurável de qualidade e otimização automática de custo × precisão. |

---

## 4. Matriz de Priorização (Resumo Executivo)

| Horizonte | Foco Principal | Risco Mitigado | Métrica Norte |
|---|---|---|---|
| **v1.1** (2–4 sem.) | Confiabilidade com LLMs reais + Docker + Bridges reais | Prompts falharem fora do `mock:demo` ou fricção no setup | 100% das 8 etapas concluídas em projetos reais sem intervenção manual em JSON |
| **v1.5** (1–2 meses) | Colaboração em time (Postgres, SSE ao vivo, PRs/Issues) | Concorrência em filesystem e desconexão com Git/Issues | ≥ 5 usuários simultâneos operando projetos com handoff direto em PRs |
| **v2.0** (3–6 meses) | Escala pública (Multi-tenant, Sandboxes, Drift Spec↔Código) | Isolamento de execução e obsolescência de docs pós-MVP | Retenção contínua pós-MVP e catálogo compartilhável de Squads `.jpack` |

---

## 5. Como Contribuir ou Repriorizar este Roadmap

- Decisões arquiteturais importantes devem ser registradas no **Decision Log** do projeto ou via ADR.
- Sempre que uma entrega de `v1.1` / `v1.5` / `v2.0` for concluída, atualize a tabela de **Baseline** e a documentação técnica correspondente em `docs/`.
