# 05 — Governança, Rastreabilidade, Baselines e Handoff Dev-Ready

Além de gerar documentos e planilhas, o Jarvis garante **governança contínua** sobre mudanças de escopo e entrega um pacote pronto para **Coding Agents** implementarem o produto com segurança.

---

## 1. Edição Inline, Refinamento de Seção e Diff Visual

Antes ou depois de aprovar um Gate, você tem controle cirúrgico sobre qualquer artefato textual (`.md`, `.yaml`, `.sql`, `.mmd`, `.sd`, `.html`):

1. **Edição Inline:** edite diretamente na Web UI (`PUT /api/projects/{id}/artifacts/content`). Cada salvamento cria automaticamente um **snapshot versionado** no histórico do arquivo.
2. **Refinamento de Seção por IA:** selecione apenas um trecho do documento e dê uma instrução pontual (`POST /api/projects/{id}/artifacts/refine-section`) — sem precisar regerar a etapa inteira.
3. **Diff Unificado:** compare qualquer duas versões de um artefato pela Web UI ou CLI:
   ```powershell
   jarvis diff meu-projeto 06-tech-spec/openapi.yaml
   ```

---

## 2. Grafo de Rastreabilidade e Análise de Impacto (0 Tokens)

O motor de governança ([engine/src/productforge_engine/governance/](../engine/src/productforge_engine/governance/)) constrói deterministicamente um grafo ligando todos os elementos do projeto:

```mermaid
flowchart LR
    REQ["Objetivos & Requisitos (Discovery)"] --> FEAT["Features MVP (Strategy)"]
    FEAT --> US["User Stories (Backlog)"]
    US --> API["Endpoints & Tabelas (Architect)"]
    US --> QA["Casos de Teste (QA)"]
    API --> THR["Ameaças STRIDE & Pentest (AppSec)"]
```

- **Métricas instantâneas (0 tokens):** total de nós, arestas, **% de cobertura QA sobre User Stories** e lista de **nós órfãos** (ex: User Story sem caso de teste ou sem vínculo com feature).
- **Análise de Impacto (BFS):** dado um nó (ex: `US-01`, `F01`, `THR-01`) ou uma descrição textual de mudança, o algoritmo percorre o grafo em largura e lista todos os nós *upstream*, *downstream*, etapas afetadas e ações recomendadas.

```powershell
# Ver grafo e cobertura QA
jarvis trace meu-projeto

# Simular impacto de alterar a User Story US-01
jarvis impact meu-projeto --node US-01 --change "Adicionar suporte a multi-moeda"
```

---

## 3. Baselines Versionadas (`v1.0`, `v1.1`)

Capture congelamentos formais do estado do projeto (nós do grafo, decisões, status das etapas e artefatos) em marcos importantes — por exemplo, após aprovação do Backlog (`v1.0`) e após Spec + AppSec (`v1.1`):

```powershell
jarvis baseline meu-projeto v1.0 --note "Escopo MVP e Backlog congelados"
```

Na Web UI ou via `GET /api/projects/{id}/baselines/compare?from_label=v1.0&to_label=v1.1`, você visualiza exatamente quais nós foram adicionados/removidos e quais etapas mudaram entre baselines.

---

## 4. Pacote Dev-Ready Handoff (`09-handoff/`)

Quando a especificação está aprovada, o Jarvis compila o pacote **Dev-Ready** pronto para ser consumido por engenheiros humanos ou por **Coding Agents** (Claude Code, Gemini CLI, Codex, Antigravity):

```powershell
# Gera em workspaces/<id>/09-handoff/ e opcionalmente copia para a raiz do repo de código
jarvis handoff meu-projeto --target-repo C:\projetos\meu-app
```

### O que o Handoff inclui:
- **`CLAUDE.md`** e **`AGENTS.md`**: instruções arquiteturais, convenções, restrições de segurança/LGPD, Decision Log resumido e ordem oficial de execução das tasks.
- **`specs/`**: cópia organizada de `openapi.yaml`, `schema.sql`, `tech-spec.md`, `security-pentest-qa.md` e diagramas.
- **`tasks/manifest.json`** + **`tasks/TASK-XX.md`**: lista de tarefas **ordenadas topologicamente** respeitando todas as dependências entre User Stories (ex: `US-01` antes de `US-02`), já classificadas por especialidade (`backend`, `frontend`, `fullstack`, `devops`, `qa`) com nome de branch sugerido (`jarvis/task-01-...`) e critérios BDD de aceite.

---

## 5. Orquestrador de Coding Agents (Dry-Run & Execução Isolada)

Você pode acionar um Coding Agent diretamente para executar uma task aprovada do `manifest.json`:

```powershell
# 1. Modo seguro padrão (DRY-RUN): mostra branch, prompt e comando sem alterar arquivos
jarvis code-task meu-projeto TASK-01 --provider cli:claude

# 2. Execução real em branch isolada (cria branch git, executa o agente e roda os testes)
jarvis code-task meu-projeto TASK-01 `
  --provider cli:claude `
  --target-repo C:\projetos\meu-app `
  --test-cmd "pytest -v" `
  --execute
```

> **Segurança operacional:** o orquestrador **nunca** executa em modo real sem `--execute` + `--target-repo` explícitos, e cria uma branch isolada (`jarvis/task-XX-...`) para que você revise o diff antes de qualquer merge.
