# 08 — Referência da API REST + SSE do Core Engine

O Core Engine ([engine/src/productforge_engine/api/app.py](../engine/src/productforge_engine/api/app.py)) roda em FastAPI (padrão `http://127.0.0.1:8765`) e também expõe documentação interativa OpenAPI/Swagger automática em **`/docs`** quando o servidor está no ar.

---

## 1. Saúde, Diagnóstico e Catálogos

| Método | Rota | Descrição |
|---|---|---|
| `GET` | `/api/health` | Status do engine, versão e diretório de workspaces. |
| `GET` | `/api/doctor` | Diagnóstico completo (Python, provedores, 16 papéis, skills, playbooks, lições, KBs e bridges). |
| `GET` | `/api/roles` | Lista os 16 papéis especialistas (`skills/roles.yaml`). |
| `GET` | `/api/skills` | Lista as skills carregadas (AI, Determinísticas e Híbridas). |
| `GET` | `/api/knowledge-bases` | Lista KBs da Alexandria (ou fallback local em `knowledge/`). |
| `GET` | `/api/playbooks` | Lista os Playbooks prontos de Squad. |
| `GET` | `/api/lessons` | Lista Lições Aprendidas cross-project. |
| `POST` | `/api/lessons` | Registra uma nova Lição Aprendida preventiva. |
| `DELETE` | `/api/lessons/{lesson_id}` | Remove uma Lição Aprendida. |

---

## 2. Projetos, Squad Híbrida, Context Hub e Configuração

| Método | Rota | Descrição |
|---|---|---|
| `GET` | `/api/projects` | Lista projetos do workspace. |
| `POST` | `/api/projects` | Cria projeto (`name`, `idea`, `language`, `default_provider`, `playbook_id`). |
| `GET` | `/api/projects/{project_id}` | Detalhes completos (estado, config, anexos, checkpoints, artefatos). |
| `GET` | `/api/projects/{project_id}/squad` | Retorna o roster atual da Squad Híbrida. |
| `PUT` | `/api/projects/{project_id}/squad` | Atualiza os modos (`agent`/`hybrid`/`human`/`off`) e skills das cadeiras. |
| `GET` | `/api/projects/{project_id}/sources` | Lista anexos `[SRC-XX]` do Context Hub. |
| `POST` | `/api/projects/{project_id}/sources` | Upload multipart de PDF, DOCX, TXT/MD, imagem ou áudio + `notes`. |
| `DELETE` | `/api/projects/{project_id}/sources/{source_id}` | Remove um anexo do Context Hub. |
| `GET` | `/api/projects/{project_id}/config` | Lê `config.yaml` do projeto (provedores por etapa/papel, orçamento, KBs). |
| `PUT` | `/api/projects/{project_id}/config` | Atualiza `config.yaml` do projeto. |
| `GET` | `/api/projects/{project_id}/checkpoints` | Lista checkpoints salvos para retomada. |

---

## 3. Pipeline de 8 Etapas, Sala de Guerra, Exportação e Minerva

| Método | Rota | Descrição |
|---|---|---|
| `POST` | `/api/projects/{project_id}/stages/{stage}/clarify` | Executa rodada do Discovery Radar (7 dimensões) ou clarificação da etapa. |
| `POST` | `/api/projects/{project_id}/stages/{stage}/run` | Executa a etapa com Squad, Revisão Cruzada e Skills Determinísticas. |
| `POST` | `/api/projects/{project_id}/stages/{stage}/refine` | Refina etapa com feedback direcionado antes do Gate. |
| `POST` | `/api/projects/{project_id}/stages/{stage}/approve` | Aprova o Decision Gate e libera a próxima etapa. |
| `POST` | `/api/projects/{project_id}/stages/{stage}/skip` | Pula etapa opcional (`business`, `ux`, `security_qa`). |
| `POST` | `/api/projects/{project_id}/war-room` | Convoca especialistas da Squad para debate paralelo e síntese. |
| `POST` | `/api/projects/{project_id}/advisor` | Consulta o Decision Advisor. |
| `POST` | `/api/projects/{project_id}/decisions` | Registra decisão no Decision Log (+ Ultron se conectado). |
| `POST` | `/api/projects/{project_id}/export` | Gera pacote completo (DOCX, XLSX/Gantt/RACI, CSV, `.mmd`, `.sd`, ZIP). |
| `POST` | `/api/projects/{project_id}/publish/minerva` | Publica artefatos Markdown e HTML na Minerva como Rascunho. |

---

## 4. Governança, Rastreabilidade, Baselines e Handoff Dev-Ready

| Método | Rota | Descrição |
|---|---|---|
| `GET` | `/api/projects/{project_id}/traceability` | Grafo de rastreabilidade determinístico (0 tokens) + cobertura QA + órfãos. |
| `POST` | `/api/projects/{project_id}/impact` | Análise de impacto determinística (BFS) por `node_id` ou `change_description`. |
| `GET` | `/api/projects/{project_id}/baselines` | Lista Baselines congeladas do projeto. |
| `POST` | `/api/projects/{project_id}/baselines` | Cria uma nova Baseline (`label`, `note`). |
| `GET` | `/api/projects/{project_id}/baselines/compare` | Compara duas baselines (`?from_label=v1.0&to_label=v1.1`). |
| `GET` | `/api/projects/{project_id}/handoff` | Retorna o manifesto Dev-Ready atual (`09-handoff/`). |
| `POST` | `/api/projects/{project_id}/handoff/generate` | Gera `CLAUDE.md`, `AGENTS.md`, `specs/` e `tasks/` ordenadas topologicamente. |
| `POST` | `/api/projects/{project_id}/handoff/execute-task` | Executa ou simula (`dry_run: true`) uma task com Coding Agent em branch isolada. |

---

## 5. Artefatos, Edição Inline, Diff, Planilhas e Eventos SSE

| Método | Rota | Descrição |
|---|---|---|
| `GET` | `/api/projects/{project_id}/artifacts` | Lista todos os artefatos do projeto com tipo e tamanho. |
| `GET` | `/api/projects/{project_id}/artifacts/content?path=...` | Lê texto + lista de snapshots versionados do artefato. |
| `PUT` | `/api/projects/{project_id}/artifacts/content` | Salva edição inline criando novo snapshot automático. |
| `POST` | `/api/projects/{project_id}/artifacts/refine-section` | Refina com IA apenas o trecho selecionado de um documento. |
| `GET` | `/api/projects/{project_id}/artifacts/diff?path=...` | Retorna diff unificado entre duas versões (`from_version`, `to_version`). |
| `GET` | `/api/projects/{project_id}/artifacts/table?path=...` | Pré-visualiza abas e linhas de planilhas `.xlsx`/`.csv` em JSON. |
| `GET` | `/api/projects/{project_id}/artifacts/download?path=...` | Faz download binário do artefato (DOCX, XLSX, ZIP, etc.). |
| `GET` | `/api/projects/{project_id}/events` | Stream **Server-Sent Events (SSE)** com progresso em tempo real da execução. |

---

## 6. Colaboração Beta, Auth OTP, Cofre BYOK, Marketplace e MCP

| Método | Rota | Descrição |
|---|---|---|
| `GET` | `/api/auth/me` | Retorna o ator autenticado (ou usuário local em `JARVIS_AUTH_MODE=local`). |
| `POST` | `/api/auth/request-otp` | Gera código OTP de 6 dígitos para o e-mail informado. |
| `POST` | `/api/auth/verify-otp` | Valida OTP e emite token Bearer HMAC assinado. |
| `GET` / `POST` | `/api/team/members` | Lista ou cadastra membros do time (`owner`, `editor`, `viewer`). |
| `GET` / `POST` | `/api/projects/{project_id}/comments` | Lista ou adiciona comentários inline em artefatos. |
| `POST` | `/api/projects/{project_id}/comments/{comment_id}/resolve` | Marca comentário como resolvido. |
| `GET` / `POST` | `/api/projects/{project_id}/votes` | Lista ou registra votos (`approve`, `reject`, `abstain`) em decisões/gates. |
| `GET` | `/api/projects/{project_id}/audit` | Retorna trilha de auditoria completa do projeto. |
| `GET` / `PUT` / `DELETE` | `/api/byok/keys` (e `/{provider_id}`) | Gerencia chaves de API criptografadas no Cofre BYOK (efeito imediato). |
| `POST` | `/api/marketplace/export` | Exporta pacote `.jpack` binário com SHA-256. |
| `POST` | `/api/marketplace/import` | Importa `.jpack` (`allow_deterministic_code=false` por padrão). |
| `GET` / `POST` | `/api/mcp` e `POST /api/jsonrpc` | Servidor MCP Híbrido (JSON-RPC 2.0). |
