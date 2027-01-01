# Jarvis — Contexto Executivo & Técnico do que já foi Construído (v1.0.0)

> **Posicionamento:** **Jarvis** é um **time de criação híbrido, orquestrado por IA com validação humana** — conduzindo produtos digitais da ideia inicial até artefatos executivos, especificações técnicas, segurança/QA e pacote **Dev-Ready Handoff** pronto para Coding Agents.
>
> **Repositório:** https://github.com/AuronForge/jarvis · **Release:** `v1.0.0` (+ commits de hardening MCP & porta `4304`) · **Status:** Operacional em modo local (`http://127.0.0.1:4304`)

---

## 1. Resumo Executivo (Onde Estamos Hoje)

Todo o escopo planejado para o **MVP inicial (10/10)** e para as **4 Ondas completas de produto** foi construído, compilado, documentado, rebrandeado e validado com testes automatizados (**11/11 `pytest` passando**, build TypeScript/Vite com **0 erros** e MCP local `stdio` validado ao vivo em **269ms**).

| Indicador | Entregue |
|---|---|
| **Papéis Especialistas (Squad Híbrida)** | **16 papéis** com 4 modos de cadeira (`agent`, `hybrid`, `human`, `off`) |
| **Motor Misto de Skills** | **14 skills oficiais** (**9 determinísticas 0-token** + **5 de IA**) |
| **Playbooks Prontos** | **5 playbooks YAML** (`saas-b2b`, `app-mobile`, `api-microservice`, `produto-ia-rag`, `ecommerce`) |
| **Pipeline Modular** | **8 etapas** com `skip` em etapas opcionais + **Decision Gates** humanos |
| **Interfaces Unificadas** | **Web UI** (`:4304`, Dark/Light) + **CLI Global** (`jarvis` / `pf`, 25 cmds) + **MCP Híbrido** (`18 tools`, `4 resources`) |
| **Clientes MCP Registrados** | **5 clientes** (Claude Code, Gemini CLI, Codex, Ultron MCP Hub e Antigravity) |
| **Testes Automatizados** | **11/11 `pytest` passando** + validação live `stdio` MCP + `/brand/*` HTTP `200` |
| **Documentação & Roadmap** | `README.md`, `CHANGELOG.md`, **10 guias** em `docs/` e planilha executiva `.xlsx` (5 abas com fórmulas) |

---

## 2. Arquitetura Técnica Implementada

```mermaid
flowchart LR
    H["Humano (Decisões & Gates)"] <--> UI["Web UI React/Vite (:4304)\nHybrid Nexus Dark & Light"]
    H <--> CLI["CLI Global (jarvis / pf)\n25 comandos + Banner ANSI"]
    AG["Claude Code · Gemini CLI\nCodex · Ultron · Antigravity"] <-->|"stdio / JSON-RPC 2.0"| MCP["packages/mcp-local\n(jarvis-mcp)"]
    UI --> ENG["Jarvis Core Engine (FastAPI · Python 3.13)\n60+ endpoints REST · SSE · /api/mcp"]
    CLI --> ENG
    MCP --> ENG
    ENG -.->|"Bridges opcionais c/ fallback local"| ECO["Ultron · Alexandria · Minerva"]
    ENG --> HAND["09-handoff/\nCLAUDE.md · AGENTS.md · specs/ · tasks/"]
```

### Pilares do Monorepo
- **`engine/` (Python 3.13 + FastAPI + Pydantic v2):** Orquestrador do pipeline, motor misto de skills, ingestão multimodal, exportadores determinísticos (DOCX, PDF, XLSX com fórmulas, OpenAPI, SQL, Mermaid, `.sd`, HTML, ZIP), governança, handoff, Auth OTP, Cofre BYOK, Marketplace `.jpack` e servidor MCP JSON-RPC 2.0.
- **`packages/web/` (React 18 + Vite + Tailwind):** Interface completa com identidade **Hybrid Nexus** (Dark & Light Mode), visualização de Markdown/Mermaid/Planilhas/Protótipos HTML em `<iframe sandbox>`, edição inline, Diff visual e **Stream SSE ao vivo**.
- **`packages/cli/` (`jarvis` / `pf`):** 25 comandos globais vinculados no `PATH` gerenciando automaticamente o ciclo de vida do Core Engine.
- **`packages/mcp-local/` (`jarvis-mcp`):** Ponte `stdio` leve para clientes MCP locais e remotos (`JARVIS_ENGINE_URL` + `JARVIS_API_TOKEN`).

---

## 3. Capacidades Entregues por Bloco

### A. Squad Híbrida (16 Papéis) & Playbooks
- **Produto, Negócio & Gestão:** PM, PO, Product Designer (UX/UI), Business/FinOps Analyst, PMO/Delivery Manager.
- **Engenharia, Dados & Operação:** Solutions Architect, Backend, Frontend, DevOps/SRE, Data/Analytics & AI, Mobile.
- **Qualidade, Segurança & Conformidade:** QA Engineer, AppSec/Pentester, Legal/DPO (LGPD).
- **Lançamento & Adoção:** Product Marketing (PMM/GTM), Tech Writer/Enablement.
- **Apoio à Decisão:** **Sala de Guerra (War Room)** com convocação paralela de especialistas, **Decision Advisor**, **Decision Log** e **Memória de Lições Aprendidas Cross-Project (`[LESSON-XX]`)**.

### B. Motor Misto de Skills (IA + Determinísticas 0-Token)
- **9 Skills Determinísticas (Python puro, 0 tokens):** `rice-calculator`, `finops-calculator`, `backlog-integrity-audit` (detecta ciclos e valida Fibonacci/BDD), `diagram-linter` (Mermaid + `sequencediagram.org`), `openapi-linter` (OpenAPI 3.1), `sql-ddl-linter`, `stage-consistency-audit`, `security-qa-audit` e `traceability-audit`.
- **5 Skills de IA (`SKILL.md`):** `discovery-interview`, `user-journeys`, `interactive-html-prototype`, `tech-spec-adr` e `stride-owasp-threat-model`.

### C. Pipeline Modular de 8 Etapas & Context Hub Multimodal
1. **`discovery`** — Discovery multi-rodada com **Radar de 7 Dimensões (0–100%)** + `discovery.md/.docx`.
2. **`business`** *(opcional: `skip`)* — Lean Canvas + **FinOps 12M** (`viabilidade-custos.xlsx` com fórmulas `SUMIF` e projeção).
3. **`strategy`** — Roadmap + MVP com ranking **RICE/MoSCoW** + `roadmap.xlsx` (Gantt).
4. **`ux`** *(opcional: `skip`)* — Jornadas, mapa de telas (`.mmd`) e **protótipos HTML interativos** (`data-minerva-section`).
5. **`backlog`** — Épicos e User Stories BDD/Gherkin (`backlog.md`, `.xlsx`, `.csv`).
6. **`architect`** — Tech Spec, ADRs, `openapi.yaml` (3.1), `schema.sql`, `tracking-plan.xlsx`, Mermaid e `sequencediagram.org` (`.sd`).
7. **`security_qa`** *(opcional: `skip`)* — Threat Modeling STRIDE/OWASP, `pentest-checklist.xlsx`, `qa-test-cases.xlsx` e `mapa-dados-lgpd.xlsx`.
8. **`export`** — `gestao-completa.xlsx` (RACI + Gantt + Riscos) + pacote completo `.zip` + publicação 1-clique na **Minerva**.

- **Context Hub Multimodal (`[SRC-XX]`):** PDF, DOCX, Markdown/texto, imagens/prints (**Vision via Gemini/OpenAI**) e áudio (**Speech-to-Text automático via Gemini Audio/OpenAI Whisper**), lendo chaves ao vivo tanto do `.env` quanto do **Cofre BYOK**.
- **Stream ao Vivo (SSE):** A Web UI assina `/api/projects/{id}/events` exibindo em tempo real a execução da Squad, cada parecer individual da Revisão Cruzada paralela (`cross_review_opinion`) e o resultado das auditorias 0-token (`deterministic_checks_done`).

### D. Governança, Dev-Ready Handoff & Segurança
- **Edição Inline, Refinamento Cirúrgico de Trecho e Diff Visual** com snapshots versionados.
- **Grafo de Rastreabilidade (0 tokens) + Análise de Impacto (BFS) + Baselines (`v1.0`/`v1.1`).**
- **Pacote Dev-Ready (`09-handoff/`):** `CLAUDE.md`, `AGENTS.md`, `specs/` e `tasks/` ordenadas topologicamente + **Orquestrador de Coding Agents** em branch git isolada (`dry-run` padrão / `--execute`).
- **Colaboração, BYOK & Self-Hosted:** Auth OTP 6 dígitos + HMAC/RBAC (`owner`/`editor`/`viewer`), Comentários, Votos, Auditoria, **Cofre BYOK criptografado** (Encrypt-then-MAC), **Marketplace `.jpack`** (validação SHA-256 com bloqueio padrão de `.py`), autenticação opcional Bearer/API-Key no `/api/mcp` (`JARVIS_MCP_API_KEY`) e **Docker Compose 1-comando** (+ profile `postgres` / `redis`).

### E. Rebrand Hybrid Nexus & Integração MCP Completa
- Identidade visual **Hybrid Nexus** aplicada em todos os 12 componentes TSX (Ink `#101419`, Paper `#F5F6F8`, Petrol `#006B95`/`#0B3A50`, Cyan `#00A6E2`/`#71D1F6`, Forge Gold `#FFC400`, fontes `Inter` + `JetBrains Mono`, logos SVG Dark/Light servidos em `/brand/*` e banner ANSI no CLI).
- **Jarvis MCP registrado e validado** em **Claude Code**, **Gemini CLI**, **Codex**, **Ultron MCP Hub** (`[ONLINE] 269ms · 18 tools`) e **Antigravity**.

---

## 4. Próximos Passos (Roadmap `v1.1` → `v2.0`)

| Versão | Janela | Foco Principal | Principais Iniciativas |
|---|---|---|---|
| **v1.1** | 2–4 sem. | Uso Real & Prontidão Operacional | Calibração em 2 projetos reais com LLMs vivos (`cli:claude`/`cli:gemini`), validação `docker compose up --build` + SMTP OTP real, validação ao vivo das bridges (Ultron/Alexandria/Minerva) e testes E2E Playwright. |
| **v1.5** | 1–2 meses | Beta Fechado em Time | Persistência PostgreSQL + Redis, RBAC granular por projeto, sync bidirecional GitHub/Linear/Jira + PRs automáticos, Editor visual de `SKILL.md` e Painel FinOps de consumo. |
| **v2.0** | 3–6 meses | Escala SaaS & Continuous Discovery | Multi-tenancy + SSO, Coding Agents em containers efêmeros isolados, detecção de *drift* Spec ↔ Código, Marketplace `.jpack` assinado e Evals contínuos de Skills. |

> Consulte os detalhes completos em `docs/10-roadmap.md` e acompanhe o progresso vivo na planilha `docs/jarvis-roadmap-acompanhamento.xlsx`.
