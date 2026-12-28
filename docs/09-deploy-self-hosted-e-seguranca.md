# 09 — Deploy Self-Hosted, Segurança e Troubleshooting

O Jarvis foi projetado para evoluir sem reescrita de **Uso Local (sua máquina)** → **Beta em Time (VPS com Docker)** → **Cloud Corporativa (com PostgreSQL + Redis)**.

---

## 1. Deploy Self-Hosted em 1 Comando (Docker Compose)

Arquivos prontos na raiz do repositório: [Dockerfile](../Dockerfile) (build multi-stage Node + Python) e [docker-compose.yml](../docker-compose.yml).

```bash
# 1. Crie seu .env a partir do template
cp .env.example .env

# 2. Edite .env definindo JARVIS_MASTER_SECRET forte, JARVIS_AUTH_MODE=otp e chaves/bridges
# 3. Suba o Jarvis completo (Web UI + Core Engine + MCP Remoto em :8765)
docker compose up -d --build
```

### Modo Escala com PostgreSQL 16 + Redis 7

```bash
docker compose --profile postgres up -d --build
```

Os diretórios `./workspaces`, `./skills`, `./playbooks` e `./knowledge` são montados como volumes persistentes para backups simples e versionamento em Git.

---

## 2. Variáveis de Ambiente (`.env`)

Baseado em [.env.example](../.env.example) e [config.py](../engine/src/productforge_engine/config.py):

| Variável | Padrão | Descrição |
|---|---|---|
| `PF_ENGINE_HOST` / `PF_ENGINE_PORT` | `127.0.0.1` / `8765` | Host e porta do Core Engine (`0.0.0.0` em Docker). |
| `PF_DEFAULT_PROVIDER` | `cli:claude` | Provedor padrão (`cli:claude`, `cli:gemini`, `cli:codex`, `api:gemini`, `api:openai`, `api:anthropic`, `mock:demo`). |
| `PF_FALLBACK_PROVIDER` | *(vazio)* | Provedor de contingência caso o primário falhe. |
| `PF_ENABLE_LOCAL_CLIS` | `true` | Habilita detecção de CLIs locais (`false` em containers Docker). |
| `PF_WORKSPACES_DIR` | `./workspaces` | Diretório onde ficam os projetos e `.jarvis_memory/`. |
| `JARVIS_SKILLS_DIR` / `JARVIS_PLAYBOOKS_DIR` / `JARVIS_KNOWLEDGE_DIR` | `./skills`, `./playbooks`, `./knowledge` | Caminhos dos catálogos declarativos. |
| `JARVIS_AUTH_MODE` | `local` | `local` (sem login, uso individual) ou `otp` (login por e-mail OTP 6 dígitos + Bearer token). |
| `JARVIS_ADMIN_EMAIL` | `admin@auronforge.local` | E-mail do primeiro `owner` em modo `otp`. |
| `JARVIS_MASTER_SECRET` | *(dev default)* | **Obrigatório trocar em produção!** Assina tokens HMAC e deriva chaves do Cofre BYOK. |
| `JARVIS_EXPOSE_DEV_OTP` | `true` | Em dev, retorna `dev_otp_preview` na resposta de `/api/auth/request-otp`. **Defina `false` em produção.** |
| `JARVIS_MCP_API_KEY` | *(vazio)* | Chave estática opcional para autenticar clientes MCP (`Authorization: Bearer` ou `X-API-Key`). Em modo `otp`, tokens Bearer OTP também são aceitos. |
| `GEMINI_API_KEY` / `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` | *(vazio)* | Chaves de API opcionais (também podem ser cadastradas via BYOK na Web UI). |
| `PF_GEMINI_MODEL` / `PF_OPENAI_MODEL` / `PF_ANTHROPIC_MODEL` | `gemini-2.5-flash` / `gpt-4o-mini` / `claude-3-5-sonnet-latest` | Modelos padrão por provedor de API. |
| `JARVIS_ULTRON_MODE` / `ULTRON_API_URL` | `auto` / *(vazio)* | Controle da bridge com o Ultron (`auto`, `enabled`, `disabled`). |
| `JARVIS_ALEXANDRIA_MODE` / `ALEXANDRIA_API_URL` / `ALEXANDRIA_API_KEY` | `auto` / *(vazio)* | Controle da bridge com a Alexandria. |
| `JARVIS_MINERVA_MODE` / `MINERVA_URL` / `MINERVA_API_KEY` | `auto` / `http://localhost:3000` | Controle da bridge com a Minerva. |

---

## 3. Segurança, Autenticação OTP e Cofre BYOK

### Autenticação OTP + RBAC (`JARVIS_AUTH_MODE=otp`)
1. O usuário solicita um código de 6 dígitos em `POST /api/auth/request-otp`.
2. Valida em `POST /api/auth/verify-otp` e recebe um **Bearer token assinado com HMAC-SHA256**.
3. Papéis suportados no time: **`owner`**, **`editor`** e **`viewer`**.
4. Comentários, votos em decisões e aprovações gravam o ator autenticado na **Trilha de Auditoria** (`GET /api/projects/{id}/audit`).

### Cofre BYOK Criptografado (`workspaces/.jarvis_memory/byok_vault.json`)
- Chaves de API salvas via Web UI ou `jarvis byok-set` **nunca ficam em texto plano em disco**: são criptografadas com esquema **Encrypt-then-MAC** derivado de `JARVIS_MASTER_SECRET`.
- A UI e a API exibem apenas a versão mascarada (ex: `AIza...4321`).
- Ao salvar ou remover uma chave, o provedor é ativado/desativado **imediatamente sem precisar reiniciar o servidor**.

---

## 4. Troubleshooting (Soluções Rápidas)

| Sintoma | Causa Provável | Solução |
|---|---|---|
| PowerShell bloqueia `npm`, `jarvis` ou `claude` (`PSSecurityException` em `.ps1`) | `ExecutionPolicy` restritiva no Windows | Use os wrappers `.cmd` (`npm.cmd`, `jarvis.cmd`, `pf.cmd`). O Core Engine já resolve automaticamente `.cmd`/`.exe` para CLIs de IA. |
| `UNABLE_TO_VERIFY_LEAF_SIGNATURE` no `npm install` | Proxy corporativo / CA interna | Defina `$env:NODE_OPTIONS="--use-system-ca"` (Node 22+) antes de rodar `npm.cmd install`. Não desabilite TLS. |
| `jarvis ui` demora alguns segundos para abrir | Cold start do Python importando `pypdf`/`python-docx` | Normal na primeira abertura (~3–5s). O CLI aguarda automaticamente `/api/health` ficar pronto antes de abrir o navegador. |
| Cliente MCP `stdio` não lista tools ou falha ao subir | `packages/mcp-local` não compilado ou `.venv` ausente | Rode `npm.cmd run build` na raiz e verifique `engine\.venv\Scripts\python.exe` com `jarvis.cmd doctor`. |
| Erro `HPE_INVALID_CHUNK_SIZE` em `POST /api/mcp` local | Filtro HTTP local alterando o path `/api/mcp` | A ponte `packages/mcp-local` já usa automaticamente o alias `/api/jsonrpc` para evitar interferência de filtros locais. |
| Chaves BYOK não descriptografam após migração | `JARVIS_MASTER_SECRET` foi alterado | Mantenha o mesmo `JARVIS_MASTER_SECRET` ao migrar `workspaces/` ou recadastre as chaves via `jarvis byok-set`. |
