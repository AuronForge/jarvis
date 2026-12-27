# Documentação Oficial — Jarvis

Bem-vindo à documentação completa do **Jarvis** — um **time de criação híbrido**, orquestrado por IA com validação humana.

---

## Mapa da Documentação

| Guia | Conteúdo | Público Principal |
|---|---|---|
| [01 — Início Rápido e Instalação](./01-inicio-rapido.md) | Pré-requisitos, instalação local (Python + Node), configuração de CLIs/APIs e tutorial do primeiro projeto. | Todos |
| [02 — Arquitetura e Integrações](./02-arquitetura-e-ecossistema.md) | Monorepo, pipeline modular de 8 etapas, Decision Gates, Radar, Checkpoints, Context Hub e pontes opcionais (Ultron, Alexandria, Minerva). | Arquitetos, Tech Leads |
| [03 — Squad Híbrida, 16 Papéis e Playbooks](./03-squad-hibrida-e-playbooks.md) | Os 4 modos de cadeira (`agent`/`hybrid`/`human`/`off`), catálogo dos 16 papéis, 5 Playbooks prontos, Sala de Guerra e Lições Aprendidas. | PMs, POs, Gestores |
| [04 — Motor Misto de Skills e Marketplace `.jpack`](./04-skills-e-marketplace.md) | Skills de IA vs Determinísticas (0 tokens), catálogo das 14 skills oficiais, como criar novas skills e empacotamento `.jpack`. | Engenharia, Customização |
| [05 — Governança, Rastreabilidade e Handoff Dev-Ready](./05-governanca-e-handoff.md) | Edição inline, Diff visual, Grafo de Rastreabilidade, Análise de Impacto (BFS), Baselines, `09-handoff/` e Coding Agents. | Tech Leads, PMO, Devs |
| [06 — Referência Completa do CLI (`jarvis` / `pf`)](./06-cli-referencia.md) | Todos os 25 comandos, flags e exemplos de uso no terminal. | Todos |
| [07 — Servidor MCP Híbrido (`stdio` + `/api/mcp`)](./07-mcp-servidor-hibrido.md) | Integração com Antigravity, Claude Code, Gemini CLI, Codex e Cursor; catálogo das 18 tools e 4 resources MCP. | Usuários de Agentes & IDEs |
| [08 — Referência da API REST + SSE](./08-api-rest-referencia.md) | Catálogo dos 60+ endpoints FastAPI do Core Engine e streaming SSE. | Integradores, Frontend/Backend |
| [09 — Deploy Self-Hosted, Segurança e Troubleshooting](./09-deploy-self-hosted-e-seguranca.md) | Docker Compose 1-comando, PostgreSQL/Redis, variáveis `.env`, Auth OTP + RBAC, Cofre BYOK e resolução de problemas. | DevOps, Admins |
| [10 — Roadmap de Evolução do Jarvis](./10-roadmap.md) | Baseline v1.0 entregue e planejamento estruturado para v1.1 (Uso Real), v1.5 (Beta em Time) e v2.0 (SaaS & Continuous Discovery). | Produto, Liderança, Engenharia |
| [Planilha de Acompanhamento do Roadmap (.xlsx)](./jarvis-roadmap-acompanhamento.xlsx) | Dashboard Executivo com fórmulas, 21 iniciativas (`RM-01`–`RM-21`), Cronograma S1–S12, Marcos/Exit Criteria e Matriz de Riscos. | Gestão, PMO, Liderança |

---

## Trilha Recomendada de Leitura

- **Quero testar agora em 5 minutos:** comece por [01 — Início Rápido](./01-inicio-rapido.md) e rode `jarvis ui`.
- **Quero usar o Jarvis dentro do Antigravity / Claude Code / Gemini CLI:** vá direto para [07 — Servidor MCP Híbrido](./07-mcp-servidor-hibrido.md) e rode `jarvis mcp-config`.
- **Quero publicar o Jarvis para meu time em uma VPS:** siga [09 — Deploy Self-Hosted e Segurança](./09-deploy-self-hosted-e-seguranca.md).
