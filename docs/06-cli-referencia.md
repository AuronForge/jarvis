# 06 — Referência Completa do CLI (`jarvis` / `pf`)

O CLI do Jarvis (`packages/cli`) gerencia automaticamente o ciclo de vida do Core Engine Python: se o servidor já estiver rodando em `http://127.0.0.1:8765`, ele se conecta a ele; caso contrário, sobe o Core Engine sob demanda e o encerra ao terminar o comando.

> **Nota (Windows PowerShell):** caso a ExecutionPolicy bloqueie `jarvis.ps1`, invoque `jarvis.cmd` (ou `pf.cmd`).

---

## 1. Diagnóstico, Catálogos e Interface

| Comando | Descrição | Exemplo |
|---|---|---|
| `jarvis doctor` | Diagnostica Python, workspaces, papéis, skills, KBs, provedores de IA (CLIs + APIs) e bridges (Ultron, Alexandria, Minerva). | `jarvis doctor` |
| `jarvis roles` | Lista os **16 papéis especialistas** da Squad Híbrida e seus modos padrão. | `jarvis roles` |
| `jarvis skills` | Lista todas as **14 skills** (AI, Determinísticas e Híbridas). | `jarvis skills` |
| `jarvis playbooks` | Lista os **5 playbooks prontos** de Squad. | `jarvis playbooks` |
| `jarvis lessons` | Lista a memória cross-project de **Lições Aprendidas** (`[LESSON-XX]`). | `jarvis lessons` |
| `jarvis mcp-config` | Imprime snippets prontos para conectar o **Jarvis Hybrid MCP** (`stdio` e `/api/mcp`). Opções: `-u, --url <url>`, `--json`. | `jarvis mcp-config --json` |
| `jarvis ui` | Inicia o Core Engine e abre a Web UI local. Opções: `-p, --port <port>` (padrão `8765`), `--no-open`. | `jarvis ui --port 8765` |

---

## 2. Gestão de Projetos, Squad e Context Hub

| Comando | Opções | Descrição |
|---|---|---|
| `jarvis init <name>` | `-i, --idea <text>`, `-f, --idea-file <path>`, `-p, --provider <id>`, `--playbook <id>`, `-l, --language <lang>` | Cria um novo projeto Jarvis aplicando opcionalmente um Playbook de Squad. |
| `jarvis list` | — | Lista todos os projetos no workspace com etapa atual, agentes ativos e total de decisões. |
| `jarvis status <projectId>` | — | Exibe pipeline completo, scores, anexos do Context Hub, checkpoints, artefatos e contagem do Decision Log. |
| `jarvis squad <projectId>` | `-s, --set <role=mode...>` | Visualiza ou ajusta cadeiras (`agent`, `hybrid`, `human`, `off`). Ex: `jarvis squad meu-app --set pm=agent architect=human mobile=off`. |
| `jarvis attach <projectId> <filePath>` | `-n, --notes <text>` | Ingere anexo multimodal (PDF, DOCX, TXT/MD, imagem ou áudio) no Context Hub como `[SRC-XX]`. |

---

## 3. Pipeline Modular, Decision Gates e Revisão

| Comando | Opções | Descrição |
|---|---|---|
| `jarvis run <projectId> [stage]` | `--skip-clarify`, `--resume`, `-p, --provider <id>` | Executa a etapa atual (ou informada): roda Discovery Radar / perguntas interativas, gera artefatos com a Squad, executa Skills Determinísticas (0 tokens) e Revisão Cruzada. |
| `jarvis refine <projectId> <stage>` | `-f, --feedback <text>` *(obrigatório)*, `-p, --provider <id>` | Gera uma nova versão da etapa incorporando seu feedback antes de aprovar o Gate. |
| `jarvis approve <projectId> <stage>` | `-n, --note <text>` | Aprova o Decision Gate, registra no Decision Log (+ Ultron se ativo) e libera a etapa seguinte. |
| `jarvis skip <projectId> <stage>` | `-r, --reason <text>` | Pula etapa modular opcional (`business`, `ux`, `security_qa`) e libera a próxima etapa. |
| `jarvis diff <projectId> <artifactPath>` | — | Mostra o diff unificado entre versões de um artefato textual. |
| `jarvis export <projectId>` | — | Exporta todos os artefatos (MD, PDF, DOCX, XLSX/Gantt/RACI, CSV, Mermaid, `.sd` e `.zip`). |
| `jarvis publish <projectId>` | — | Publica documentos Markdown e protótipos HTML na **Minerva** como Rascunho (`/p/{slug}`). |

---

## 4. Apoio à Decisão, Governança e Handoff

| Comando | Opções | Descrição |
|---|---|---|
| `jarvis war-room <projectId> <question>` | `-r, --roles <csv>`, `--save` | Convoca especialistas (ex: `pm,architect,appsec`) para debater uma decisão e sintetizar consenso. `--save` grava no Decision Log. |
| `jarvis advise <projectId> <question>` | `-s, --stage <stage>`, `-p, --provider <id>`, `--save` | Consulta o Decision Advisor comparando opções com recomendação. |
| `jarvis trace <projectId>` | — | Exibe o Grafo de Rastreabilidade determinístico (0 tokens), % de cobertura QA e órfãos. |
| `jarvis impact <projectId>` | `-n, --node <id>`, `-c, --change <text>` | Executa Análise de Impacto determinística (BFS) a partir de um nó (`US-01`, `F01`, `THR-01`) ou mudança proposta. |
| `jarvis baseline <projectId> <label>` | `-n, --note <text>` | Congela uma Baseline versionada do projeto (ex: `v1.0`, `v1.1`). |
| `jarvis handoff <projectId>` | `-t, --target-repo <path>` | Gera o Pacote Dev-Ready (`CLAUDE.md`, `AGENTS.md`, `specs/`, `tasks/` ordenadas topologicamente) e opcionalmente copia para o repo destino. |
| `jarvis code-task <projectId> <taskId>` | `-p, --provider <id>`, `-t, --target-repo <path>`, `--test-cmd <cmd>`, `--execute` | Simula (`dry-run` padrão) ou executa (`--execute`) uma task aprovada com Coding Agent em branch git isolada. |

---

## 5. Segurança BYOK, Marketplace `.jpack` e Colaboração

| Comando | Opções | Descrição |
|---|---|---|
| `jarvis byok-set <providerId> <apiKey>` | — | Salva chave de API (`api:gemini`, `api:openai`, `api:anthropic`) criptografada no cofre BYOK (ativa imediatamente sem reiniciar). |
| `jarvis pack-export <name>` | `-o, --out <path>` | Empacota Skills e Playbooks em um arquivo `.jpack` com manifesto e checksums SHA-256. |
| `jarvis pack-import <filePath>` | `--allow-code` | Valida e importa um `.jpack` (bloqueia `.py` por padrão, a menos que `--allow-code` seja informado). |
| `jarvis comment <projectId> <artifactPath> <text>` | — | Adiciona um comentário colaborativo em um artefato do projeto. |
| `jarvis audit <projectId>` | — | Exibe a trilha de auditoria completa do projeto (ator, papel, ação e alvo). |
