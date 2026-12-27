<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./brand/logos/jarvis-horizontal-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="./brand/logos/jarvis-horizontal-light.svg" />
    <img alt="Jarvis — Sua squad híbrida. Da ideia ao handoff dev-ready." src="./brand/logos/jarvis-horizontal-light.svg" height="72" />
  </picture>
</p>

<h3 align="center">Sua squad híbrida. Da ideia ao handoff dev-ready.</h3>

**Jarvis** é um **time de criação híbrido**, orquestrado por IA com validação humana.
Monte times combinando humanos e até **16 papéis especialistas** com **Skills Determinísticas (0 tokens) e de IA**, conduzindo produtos digitais do **Discovery Profundo** até **FinOps 12M**, **Protótipos HTML interativos**, **Backlog/RACI/Gantt**, **Contratos OpenAPI 3.1 + SQL/DDL**, **AppSec/Pentest/QA/LGPD**, **Grafo de Rastreabilidade & Impacto** e **Pacote Dev-Ready (`CLAUDE.md`, `AGENTS.md`, `specs/`, `tasks/`)** para Coding Agents.

> O Jarvis opera de forma 100% independente (standalone) e também oferece pontes opcionais para peças do ecossistema **AuronForge** (como Ultron, Alexandria e Minerva).

---

## Principais Capacidades

- **Squad Híbrida (16 Papéis, 4 Modos):** configure cada cadeira como `agent`, `hybrid`, `human` ou `off` ou aplique um dos **5 Playbooks prontos** (`saas-b2b`, `app-mobile`, `api-microservice`, `produto-ia-rag`, `ecommerce`).
- **Motor Misto de Skills (14 Oficiais):** combina `SKILL.md` (IA) com executores Python determinísticos (0 tokens) para RICE, FinOps, integridade de Backlog/ciclos, linters de OpenAPI/SQL/Mermaid/`.sd`, AppSec/QA e Rastreabilidade.
- **Pipeline Modular de 8 Etapas + Decision Gates:** Discovery Radar (7 dimensões), Context Hub multimodal (`[SRC-XX]`), Revisão Cruzada paralela, Sala de Guerra, Checkpoints (`--resume`), Edição Inline, Refinamento de Seção e Diff Visual.
- **Governança & Dev-Ready Handoff:** Grafo de Rastreabilidade (0 tokens), Análise de Impacto (BFS), Baselines (`v1.0`/`v1.1`), geração de `09-handoff/` com tasks ordenadas topologicamente e Orquestrador de Coding Agents em branch isolada.
- **3 Interfaces Unificadas:** **Web UI** (`jarvis ui`), **CLI Global** (`jarvis` / `pf`, 25 comandos) e **Servidor MCP Híbrido** (`stdio` local + `/api/mcp` remoto com 18 tools e 4 resources).
- **Colaboração, BYOK & Self-Hosted:** Auth OTP 6 dígitos + RBAC (`owner`/`editor`/`viewer`), Comentários, Votos, Auditoria, Cofre BYOK criptografado, Marketplace `.jpack` (SHA-256) e Deploy Docker 1-comando.

---

## Início Rápido

```powershell
# 1. Verificar ambiente, 16 papéis, 14 skills, CLIs locais e bridges
jarvis doctor

# 2. Abrir a Web UI local (sobe o Core Engine automaticamente em http://127.0.0.1:8765)
jarvis ui

# 3. Gerar configuração pronta do MCP para Antigravity, Claude Code, Gemini CLI ou Codex
jarvis mcp-config
```

### Deploy Self-Hosted Corporativo (Docker)

```bash
cp .env.example .env
docker compose up -d --build

# Modo escala com PostgreSQL 16 + Redis 7:
docker compose --profile postgres up -d --build
```

---

## Documentação Completa

Consulte o índice completo em [**docs/README.md**](./docs/README.md) ou acesse diretamente cada guia:

1. [01 — Início Rápido e Instalação Local](./docs/01-inicio-rapido.md)
2. [02 — Arquitetura e Integrações](./docs/02-arquitetura-e-ecossistema.md)
3. [03 — Squad Híbrida, 16 Papéis e Playbooks](./docs/03-squad-hibrida-e-playbooks.md)
4. [04 — Motor Misto de Skills e Marketplace `.jpack`](./docs/04-skills-e-marketplace.md)
5. [05 — Governança, Rastreabilidade e Handoff Dev-Ready](./docs/05-governanca-e-handoff.md)
6. [06 — Referência Completa do CLI (`jarvis` / `pf`)](./docs/06-cli-referencia.md)
7. [07 — Servidor MCP Híbrido (`stdio` + `/api/mcp`)](./docs/07-mcp-servidor-hibrido.md)
8. [08 — Referência da API REST + SSE](./docs/08-api-rest-referencia.md)
9. [09 — Deploy Self-Hosted, Segurança e Troubleshooting](./docs/09-deploy-self-hosted-e-seguranca.md)
10. [10 — Roadmap de Evolução do Jarvis](./docs/10-roadmap.md)
