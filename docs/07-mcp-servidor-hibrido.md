# 07 — Servidor MCP Híbrido (`stdio` Local + `/api/mcp` Remoto)

O Jarvis implementa o padrão **Model Context Protocol (MCP — JSON-RPC 2.0, `2024-11-05`)** em arquitetura híbrida, permitindo que **Antigravity, Claude Code, Gemini CLI, Codex e Cursor** operem a Squad Híbrida diretamente dentro do seu editor ou agente favorito.

---

## 1. Arquitetura Híbrida

```mermaid
flowchart LR
    C1["Antigravity / Claude Code / Gemini CLI / Codex"] -->|"stdio (JSON-RPC 2.0)"| ML["packages/mcp-local (jarvis-mcp)"]
    ML -->|"HTTP local/remoto (/api/jsonrpc)"| ENG["Jarvis Core Engine (FastAPI)"]
    C2["Clientes MCP Remotos / Self-Hosted"] -->|"Streamable HTTP (POST /api/mcp)"| ENG
```

- **Modo Local (`stdio`):** [packages/mcp-local/src/index.ts](../packages/mcp-local/src/index.ts) — sobe ou conecta automaticamente ao Core Engine Python local (e encerra o processo filho ao fechar o cliente). Zero poluição em `stdout` (diagnósticos vão exclusivamente para `stderr`).
- **Modo Remoto (Streamable HTTP):** `GET /api/mcp` (descoberta, incluindo `auth_required`) e `POST /api/mcp` (JSON-RPC 2.0, com `202 Accepted` para notificações como `notifications/initialized`). Também exposto no alias `POST /api/jsonrpc` para compatibilidade com proxies/filtros locais.
- **Segurança no MCP Remoto:** em uso local (`JARVIS_AUTH_MODE=local` sem `JARVIS_MCP_API_KEY`), funciona sem login. Em modo `JARVIS_AUTH_MODE=otp` ou quando `JARVIS_MCP_API_KEY` está configurada, `POST /api/mcp` e `POST /api/jsonrpc` exigem `Authorization: Bearer <token-ou-mcp-key>` ou `X-API-Key: <mcp-key>` (caso contrário retornam `401 Unauthorized`).

---

## 2. Configuração Pronta para Clientes MCP

Você pode gerar o snippet com o caminho absoluto exato da sua máquina a qualquer momento:

```powershell
jarvis mcp-config
```

### Opção A — Modo Local (`stdio`) — Antigravity, Claude Code, Gemini CLI, Codex, Cursor

```json
{
  "mcpServers": {
    "jarvis": {
      "command": "node",
      "args": [
        "C:\\Users\\dudu_\\.gemini\\antigravity\\scratch\\jarvis\\packages\\mcp-local\\dist\\index.js"
      ]
    }
  }
}
```

### Opção B — Ponte `stdio` conectada a um Jarvis Self-Hosted/VPS com Autenticação OTP

```json
{
  "mcpServers": {
    "jarvis-cloud": {
      "command": "node",
      "args": [
        "C:\\Users\\dudu_\\.gemini\\antigravity\\scratch\\jarvis\\packages\\mcp-local\\dist\\index.js"
      ],
      "env": {
        "JARVIS_ENGINE_URL": "https://jarvis.suaempresa.com",
        "JARVIS_API_TOKEN": "<seu-bearer-token>"
      }
    }
  }
}
```

### Opção C — Modo Remoto Direto (Streamable HTTP)

```json
{
  "mcpServers": {
    "jarvis-remote": {
      "url": "http://127.0.0.1:8765/api/mcp"
    }
  }
}
```

---

## 3. Catálogo das 18 Tools MCP

| Tool | Parâmetros Obrigatórios | Descrição |
|---|---|---|
| `jarvis_doctor` | — | Diagnostica provedores, 16 papéis, 14 skills, playbooks, lições e bridges. |
| `jarvis_list_projects` | — | Lista todos os projetos do workspace. |
| `jarvis_create_project` | `name`, `idea` *(opc: `playbook_id`, `default_provider`)* | Cria projeto com Playbook opcional. |
| `jarvis_get_project` | `project_id` | Retorna estado completo do projeto, squad, etapas e artefatos. |
| `jarvis_update_squad` | `project_id`, `seat_modes` | Atualiza cadeiras (`role_id -> agent|hybrid|human|off`). |
| `jarvis_clarify_stage` | `project_id`, `stage` *(opc: `answers`, `provider`)* | Executa rodada do Discovery Radar (7 dimensões) ou clarificação. |
| `jarvis_run_stage` | `project_id`, `stage` *(opc: `answers`, `provider`, `resume_from_checkpoint`)* | Executa etapa com Squad, Skills Determinísticas e Revisão Cruzada. |
| `jarvis_refine_stage` | `project_id`, `stage`, `feedback` | Refina etapa antes da aprovação do Gate. |
| `jarvis_approve_stage` | `project_id`, `stage` *(opc: `note`)* | Aprova Decision Gate e libera a próxima etapa. |
| `jarvis_skip_stage` | `project_id`, `stage` *(opc: `reason`)* | Pula etapa opcional (`business`, `ux`, `security_qa`). |
| `jarvis_summon_war_room` | `project_id`, `question` *(opc: `role_ids`, `provider`)* | Convoca especialistas na Sala de Guerra para debate e síntese. |
| `jarvis_ask_advisor` | `project_id`, `question` *(opc: `stage`, `provider`)* | Consulta o Decision Advisor com contexto completo. |
| `jarvis_record_decision` | `project_id`, `title`, `decision` | Grava decisão no Decision Log (+ Ultron se ativo). |
| `jarvis_get_traceability` | `project_id` | Retorna Grafo de Rastreabilidade, cobertura QA e nós órfãos (0 tokens). |
| `jarvis_analyze_impact` | `project_id` *(opc: `node_id`, `change_description`)* | Análise de impacto determinística (BFS). |
| `jarvis_generate_handoff` | `project_id` *(opc: `target_repo_path`)* | Gera pacote Dev-Ready (`CLAUDE.md`, `AGENTS.md`, `specs/`, `tasks/`). |
| `jarvis_read_artifact` | `project_id`, `relative_path` | Lê o conteúdo textual de qualquer artefato do projeto. |
| `jarvis_publish_minerva` | `project_id` *(opc: `paths`)* | Publica Markdown e protótipos HTML na Minerva como Rascunho. |

---

## 4. Catálogo dos 4 Resources MCP

| URI | MIME Type | Conteúdo |
|---|---|---|
| `jarvis://roles` | `application/json` | Catálogo oficial dos 16 papéis especialistas. |
| `jarvis://skills` | `application/json` | Catálogo das 14 skills (AI, Determinísticas e Híbridas). |
| `jarvis://playbooks` | `application/json` | Os 5 Playbooks YAML prontos por tipo de produto. |
| `jarvis://lessons` | `application/json` | Memória cross-project de Lições Aprendidas. |

---

## 5. Exemplo de Chamada JSON-RPC 2.0

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/call",
  "params": {
    "name": "jarvis_create_project",
    "arguments": {
      "name": "Portal B2B",
      "idea": "Plataforma de gestão de contratos recorrentes.",
      "playbook_id": "saas-b2b"
    }
  }
}
```
