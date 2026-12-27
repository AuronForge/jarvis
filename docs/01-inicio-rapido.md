# 01 — Início Rápido e Instalação Local

Este guia leva você da instalação local até a geração completa do seu primeiro projeto no **Jarvis** (time de criação híbrido, orquestrado por IA com validação humana) — desde a ideia inicial até planilhas gerenciais, protótipos interativos HTML, OpenAPI/SQL, AppSec/Pentest e pacote **Dev-Ready Handoff**.

---

## 1. Pré-requisitos

| Ferramenta | Versão Mínima | Observação |
|---|---|---|
| **Python** | 3.11+ (testado em 3.13) | Roda o Core Engine (FastAPI + exporters + skills determinísticas) |
| **Node.js** | 20+ (testado em v22) | Roda CLI (`jarvis`), Local MCP (`jarvis-mcp`) e Web UI (React/Vite) |
| **Git** | 2.30+ | Opcional; usado pelo Orquestrador de Coding Agents em branches isoladas |
| **Docker** | 24+ | Opcional; apenas para deploy Self-Hosted (`docker compose`) |

### Motores de IA suportados (você escolhe!)

O Jarvis funciona com **3 modos de IA**, configuráveis por projeto, por etapa ou por papel:
1. **CLIs locais já instalados na sua máquina (sem gastar chave de API extra):**
   - `cli:claude` (Claude Code)
   - `cli:gemini` (Gemini CLI)
   - `cli:codex` (OpenAI Codex CLI)
2. **APIs em nuvem (via `.env` ou cofre BYOK criptografado na Web UI):**
   - `api:gemini` (`GEMINI_API_KEY`)
   - `api:openai` (`OPENAI_API_KEY`)
   - `api:anthropic` (`ANTHROPIC_API_KEY`)
3. **Modo Offline / Demonstração (`mock:demo`):**
   - Gera projetos completos instantaneamente com custo zero — ideal para testar pipelines, planilhas, protótipos e integrações.

---

## 2. Instalação Local (Passo a Passo)

### 2.1. Configurar o Core Engine Python (`engine/`)

```powershell
cd C:\Users\dudu_\.gemini\antigravity\scratch\jarvis\engine

# Criar e ativar o ambiente virtual
python -m venv .venv
.\.venv\Scripts\pip.exe install -e ".[dev]"
```

*(Linux/macOS: `python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"`)*

### 2.2. Instalar, compilar e vincular CLI + MCP + Web UI

```powershell
cd C:\Users\dudu_\.gemini\antigravity\scratch\jarvis

# Instalar dependências TypeScript (no PowerShell use npm.cmd se ExecutionPolicy bloquear .ps1)
npm.cmd install

# Compilar todos os workspaces (shared, cli, mcp-local, web)
npm.cmd run build

# Vincular comandos globais `jarvis`, `pf` e `jarvis-mcp` no PATH
npm.cmd link -w packages/cli -w packages/mcp-local
```

> **Dica (Windows corporativo com proxy/CA próprio):** se o `npm install` reclamar de certificado TLS (`UNABLE_TO_VERIFY_LEAF_SIGNATURE`), rode com `$env:NODE_OPTIONS="--use-system-ca"` antes do comando.

### 2.3. Verificar o ambiente com `jarvis doctor`

```powershell
jarvis doctor
```

O `doctor` verifica:
- Versão do Python e diretório de workspaces;
- Contagem de papéis (**16**), skills (**14**) e bases de conhecimento;
- Quais CLIs locais (`claude`, `gemini`, `codex`) e chaves de API estão prontas;
- Status das 3 pontes do ecossistema (**Ultron**, **Alexandria** e **Minerva**).

---

## 3. Tutorial Rápido: Seu Primeiro Projeto em 5 Minutos

Você pode conduzir todo o fluxo pela **Web UI** (`jarvis ui`) ou pelo **CLI**:

### Opção A — Pela Web UI (Recomendado para Discovery, Protótipos e Revisão Visual)

```powershell
jarvis ui
```

Isso sobe o Core Engine automaticamente em `http://127.0.0.1:8765` e abre o painel completo no navegador.

### Opção B — Pelo Terminal (CLI)

```powershell
# 1. Criar projeto aplicando um Playbook pronto (ex: saas-b2b)
jarvis init "Gestor Clínico" `
  --idea "SaaS B2B para agendamento, prontuário e faturamento de clínicas." `
  --playbook saas-b2b `
  --provider cli:claude

# 2. (Opcional) Anexar PDF, DOCX, print ou nota de reunião no Context Hub
jarvis attach gestor-clinico .\rfp-cliente.pdf --notes "Requisitos iniciais do cliente"

# 3. Conferir ou ajustar cadeiras da Squad Híbrida (agent | hybrid | human | off)
jarvis squad gestor-clinico --set architect=human legal_dpo=agent

# 4. Rodar a etapa de Discovery (com Radar de Lacunas 7 dimensões + Revisão Cruzada)
jarvis run gestor-clinico discovery

# 5. Aprovar o Decision Gate para liberar a próxima etapa (ou refinar antes)
jarvis refine gestor-clinico discovery -f "Incluir integração com convênios TISS"
jarvis approve gestor-clinico discovery -n "Escopo de Discovery validado"

# 6. Etapas opcionais (business, ux, security_qa) podem ser puladas quando não se aplicam
# jarvis skip gestor-clinico ux -r "Produto 100% API"

# 7. Consultar a Sala de Guerra quando travar em uma decisão
jarvis war-room gestor-clinico "Monólito modular ou microsserviços no MVP?" --roles pm,architect,appsec --save

# 8. Exportar todos os artefatos (MD, DOCX, XLSX/Gantt/RACI/FinOps, OpenAPI, SQL, .sd, ZIP)
jarvis export gestor-clinico

# 9. Gerar o Pacote Dev-Ready (CLAUDE.md, AGENTS.md, specs/ e tasks/ ordenadas)
jarvis handoff gestor-clinico --target-repo C:\projetos\gestor-clinico-app
```

---

## 4. Onde ficam os arquivos gerados?

Cada projeto cria um diretório limpo e versionável em `workspaces/<project-id>/`:

```text
workspaces/<project-id>/
├── project.json                # Estado do pipeline, Squad, Decision Log e Quality Scores
├── config.yaml                 # Roteamento de provedores/modelos e KBs Alexandria
├── 00-sources/                 # Anexos do Context Hub ([SRC-01], [SRC-02]...)
├── 01-discovery/               # discovery.md, discovery.docx
├── 02-business/                # lean-canvas-finops.md/.docx, viabilidade-custos.xlsx (fórmulas 12M)
├── 03-roadmap-mvp/             # roadmap-mvp.md, roadmap.xlsx (RICE + Gantt)
├── 04-ux/                      # ux-jornadas.md, mapa-telas.mmd, prototypes/*.html
├── 05-backlog/                 # backlog.md, backlog.xlsx, backlog.csv
├── 06-tech-spec/               # tech-spec.md/.docx, openapi.yaml, schema.sql, tracking-plan.xlsx, diagrams/*.sd
├── 07-security-qa/             # security-pentest-qa.md/.docx, pentest-checklist.xlsx, qa-test-cases.xlsx, mapa-dados-lgpd.xlsx
├── 08-export/                  # gestao-completa.xlsx (RACI + Gantt + Riscos), <id>-pacote-completo.zip
└── 09-handoff/                 # CLAUDE.md, AGENTS.md, specs/, tasks/manifest.json e TASK-XX.md
```

---

## Próximos Passos

- Entenda a fundo o sistema em [02 — Arquitetura e Integrações](./02-arquitetura-e-ecossistema.md).
- Configure sua equipe em [03 — Squad Híbrida e Playbooks](./03-squad-hibrida-e-playbooks.md).
- Conecte o Jarvis no Antigravity, Claude Code, Gemini CLI ou Codex em [07 — Servidor MCP Híbrido](./07-mcp-servidor-hibrido.md).
