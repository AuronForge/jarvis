# 02 — Arquitetura e Integrações

O **Jarvis** é um **time de criação híbrido, orquestrado por IA com validação humana**, desenhado como uma plataforma local-first e escalável para self-hosted/cloud, unificando **CLI**, **Web UI** e **MCP Híbrido** sobre um único **Core Engine Python (FastAPI)**.

---

## 1. Operação Standalone e Integrações Opcionais

O **Jarvis** funciona de forma 100% independente em modo **standalone** (com memória, bases de conhecimento locais e exportação completas). Quando utilizado junto com outras peças do ecossistema **AuronForge** (um hub composto por diversas ferramentas especializadas), o Jarvis oferece pontes nativas opcionais — todas com fallback local automático:

```mermaid
flowchart LR
    U["Humano (Validação & Decisões)"] <-->|"Gates, War Room & Edição"| J["Jarvis (Time de Criação Híbrido)"]
    J -.->|"Bridge opcional: memória & roteamento"| UL["Ultron"]
    J -.->|"Bridge opcional: Knowledge Bases"| AL["Alexandria"]
    J -.->|"Bridge opcional: publicação /p/slug"| MI["Minerva"]
    J -->|"Pacote Dev-Ready (CLAUDE.md, specs/, tasks/)"| CA["Coding Agents (Claude, Gemini, Codex)"]
```

| Integração (Bridge) | Modo Padrão | Quando Conectado | Fallback Standalone (Automático) |
|---|---|---|---|
| **Ultron** | `auto` (`JARVIS_ULTRON_MODE`) | Sincroniza `Decision Log` e contexto operacional com `ULTRON_API_URL`. | Grava decisões e memória localmente no projeto (`project.json`). |
| **Alexandria** | `auto` (`JARVIS_ALEXANDRIA_MODE`) | Busca Knowledge Bases via `ALEXANDRIA_API_URL` + `ALEXANDRIA_API_KEY`. | Lê arquivos `.md`/`.txt` locais em `knowledge/` (ex: `auronforge-padroes.md`). |
| **Minerva** | `auto` (`JARVIS_MINERVA_MODE`) | Publica Markdown e protótipos HTML com `data-minerva-section` como rascunho em `MINERVA_URL`. | Gera manifesto de publicação local pronto para importação posterior. |

---

## 2. Estrutura do Monorepo

```text
jarvis/
├── engine/                           # Core Engine Python (FastAPI + Pydantic v2)
│   ├── src/productforge_engine/
│   │   ├── api/app.py                # 60+ endpoints REST + SSE + /api/mcp + SPA
│   │   ├── orchestrator/             # Pipeline de 8 etapas, Radar, Revisão Cruzada, Checkpoints
│   │   ├── squad/                    # Catálogo 16 papéis, Skill Runtime (AI/Det), Playbooks
│   │   ├── providers/                # Adaptadores CLI (claude/gemini/codex), APIs e mock:demo
│   │   ├── context_hub/              # Ingestão multimodal (PDF, DOCX, TXT/MD, imagens, áudio)
│   │   ├── exporters/                # DOCX, XLSX (fórmulas), CSV, Mermaid, .sd, HTML, ZIP
│   │   ├── governance/               # Grafo de Rastreabilidade, Impacto BFS, Baselines
│   │   ├── handoff/                  # Gerador Dev-Ready (CLAUDE.md/AGENTS.md/tasks/) + Coding Agent Runner
│   │   ├── collaboration/            # Auth OTP 6 dígitos, HMAC tokens, Comentários, Votos, Auditoria
│   │   ├── security/                 # Cofre BYOK criptografado (Encrypt-then-MAC)
│   │   ├── marketplace/              # Export/Import de pacotes .jpack com validação SHA-256
│   │   ├── integrations/             # Bridges Ultron, Alexandria e Minerva
│   │   ├── mcp/server.py             # Servidor MCP JSON-RPC 2.0 (18 tools + 4 resources)
│   │   └── storage/                  # Repositório em filesystem, snapshots e Diff unificado
│   └── tests/                        # Suíte pytest (9 testes ponta a ponta)
├── packages/
│   ├── shared/                       # Tipos TypeScript compartilhados (@productforge/shared)
│   ├── cli/                          # CLI global `jarvis` / `pf` (@productforge/cli)
│   ├── mcp-local/                    # Ponte MCP Local stdio `jarvis-mcp` (@productforge/mcp-local)
│   └── web/                          # Web UI React + Vite + Tailwind + Mermaid + Preview HTML
├── skills/                           # 16 papéis (roles.yaml) + 14 skills versionáveis (SKILL.md + run.py)
├── playbooks/                        # 5 Playbooks YAML prontos por tipo de produto
├── knowledge/                        # Knowledge Bases locais (fallback da Alexandria)
├── docs/                             # Documentação completa da plataforma
├── Dockerfile                        # Build multi-stage (Frontend + Core Engine)
└── docker-compose.yml                # Self-Hosted 1-comando (+ profile postgres/redis)
```

---

## 3. Pipeline Modular de 8 Etapas + Decision Gates

O fluxo do Jarvis é **estruturado mas não engessado**: cada etapa passa por **Clarificação/Radar → Execução da Squad → Skills Determinísticas (0 tokens) → Revisão Cruzada Paralela → Decision Gate humano**. Etapas opcionais podem ser puladas com `skip`.

```mermaid
flowchart TD
    S0["Ideia + Context Hub [SRC-XX] + Playbook + Lições [LESSON-XX]"] --> S1
    S1["1. Discovery (Radar 7 Dimensões)"] -->|Gate| S2
    S2["2. Business & FinOps (Opcional: skip)"] -->|Gate / Skip| S3
    S3["3. Estratégia, Roadmap & MVP (RICE/MoSCoW)"] -->|Gate| S4
    S4["4. UX & Protótipos HTML Interativos (Opcional: skip)"] -->|Gate / Skip| S5
    S5["5. Backlog BDD/Gherkin & Sprints"] -->|Gate| S6
    S6["6. Tech Spec, OpenAPI 3.1, SQL/DDL & Diagramas (.mmd/.sd)"] -->|Gate| S7
    S7["7. AppSec STRIDE/OWASP, Pentest, QA & LGPD (Opcional: skip)"] -->|Gate / Skip| S8
    S8["8. Exportação Completa (ZIP/DOCX/XLSX) + Handoff Dev-Ready (09-handoff/)"]
```

### Etapas e Principais Entregáveis

| # | ID da Etapa | Opcional (`skip`)? | Papéis Líderes | Principais Artefatos Gerados |
|---|---|---|---|---|
| 1 | `discovery` | Não | PM, Designer | `01-discovery/discovery.md`, `discovery.docx`, Radar 7 dimensões |
| 2 | `business` | **Sim** | Business/FinOps, PMM | `02-business/lean-canvas-finops.md/.docx`, `viabilidade-custos.xlsx` (projeção 12M com fórmulas) |
| 3 | `strategy` | Não | PM, PO, PMO | `03-roadmap-mvp/roadmap-mvp.md`, `roadmap.xlsx` (ranking RICE + Gantt) |
| 4 | `ux` | **Sim** | Designer, Frontend, Mobile | `04-ux/ux-jornadas.md`, `mapa-telas.mmd`, `prototypes/*.html` (com `data-minerva-section`) |
| 5 | `backlog` | Não | PO, PMO | `05-backlog/backlog.md`, `backlog.xlsx`, `backlog.csv` |
| 6 | `architect` | Não | Architect, Backend, Frontend, DevOps, Data/AI | `06-tech-spec/tech-spec.md/.docx`, `openapi.yaml`, `schema.sql`, `tracking-plan.xlsx`, `diagrams/*.sd` |
| 7 | `security_qa` | **Sim** | AppSec, QA, Legal/DPO | `07-security-qa/security-pentest-qa.md/.docx`, `pentest-checklist.xlsx`, `qa-test-cases.xlsx`, `mapa-dados-lgpd.xlsx` |
| 8 | `export` | Não | PMO, Tech Writer | `08-export/gestao-completa.xlsx` (RACI/Gantt/Riscos), `<id>-pacote-completo.zip` |

---

## 4. Mecanismos Transversais do Core Engine

### Context Hub Multimodal (`[SRC-XX]`)
Anexe PDFs, DOCXs, arquivos Markdown/texto, prints/imagens ou áudios em qualquer momento (`jarvis attach` ou aba Context Hub na Web UI). O engine extrai o conteúdo, gera resumo e indexa cada anexo com um identificador citável (`[SRC-01]`, `[SRC-02]`...) injetado automaticamente nos prompts das etapas.

### Discovery Radar (7 Dimensões)
Antes de consolidar o Discovery, o Jarvis conduz rodadas iterativas avaliando **7 dimensões de prontidão (0–100%)**: Problema & Dor, Personas & Usuários, Proposta de Valor, Escopo & Restrições, Viabilidade & Negócio, Riscos & Dependências e Critérios de Sucesso.

### Revisão Cruzada Paralela & Quality Score
Ao final de cada etapa, até **3 especialistas revisores ativos** na squad (priorizando Architect, QA e AppSec) auditam os artefatos em paralelo, emitindo veredito (`approved`, `approved_with_caveats`, `needs_revision`), riscos e recomendações. O **Quality Score (0–100)** combina as auditorias determinísticas (0 tokens) com os pareceres da revisão cruzada.

### Checkpoints e Retomada (`--resume`)
Cada execução grava checkpoints intermediários. Se uma chamada de IA falhar por rede ou limite de cota, basta reexecutar com `--resume` (ou botão *Retomar Checkpoint* na UI) sem perder progresso.

### Roteamento Granular de Provedores (`config.yaml`)
Em cada projeto, você pode escolher provedores diferentes por **etapa** (`stage_providers`) ou por **função** (`role_providers`: `author`, `reviewer`, `vision`, `advisor`), com `fallback_provider` automático e alerta de orçamento de tokens (`token_budget_warning`).
