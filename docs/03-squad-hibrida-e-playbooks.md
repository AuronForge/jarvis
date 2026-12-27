# 03 — Squad Híbrida, 16 Papéis e Playbooks

A essência do **Jarvis** é montar uma **Squad Híbrida** sob medida para suprir lacunas de especialidade no seu time — combinando humanos onde você já tem especialistas e agentes de IA onde precisa de apoio completo ou copiloto.

---

## 1. Os 4 Modos de Cadeira (`SeatMode`)

Cada um dos 16 papéis do projeto pode operar em um destes 4 modos (alteráveis a qualquer momento via Web UI, `jarvis squad` ou MCP `jarvis_update_squad`):

| Modo | Comportamento | Quando usar |
|---|---|---|
| **`agent`** | O agente assume a liderança técnica/funcional da cadeira, injeta suas `SKILL.md`, gera entregáveis e participa da Revisão Cruzada. | Quando você **não tem** essa especialidade na empresa. |
| **`hybrid`** | Modo copiloto: o agente propõe rascunhos, críticas e checklists que atuam junto com você (humano responsável). | Quando você entende da área mas quer acelerar e evitar pontos cegos. |
| **`human`** | A cadeira é conduzida por uma pessoa real (`human_owner`). A IA respeita a titularidade humana e não sobrescreve decisões dessa cadeira. | Quando você já tem um Tech Lead, Designer ou PM dedicado. |
| **`off`** | Cadeira desativada no projeto — não injeta prompts, economiza tokens e não gera ruído. | Quando o papel não se aplica (ex: `mobile` em um SaaS Web ou `designer` em uma API interna). |

---

## 2. Catálogo Oficial dos 16 Papéis Especialistas

Definidos de forma declarativa e editável em [skills/roles.yaml](../skills/roles.yaml):

### Produto, Negócio & Gestão
| ID | Papel | Modo Padrão | Etapas Líder | Etapas Revisor | Skills Padrão |
|---|---|---|---|---|---|
| `pm` | **Product Manager (PM)** | `agent` | `discovery`, `strategy` | `business`, `ux`, `backlog` | `discovery-interview`, `rice-calculator` |
| `po` | **Product Owner (PO)** | `agent` | `strategy`, `backlog` | `discovery`, `ux`, `architect` | `backlog-integrity-audit`, `rice-calculator` |
| `designer` | **Product Designer (UX/UI)** | `agent` | `discovery`, `ux` | `strategy`, `backlog` | `user-journeys`, `interactive-html-prototype` |
| `business_finops` | **Business / FinOps Analyst** | `hybrid` | `business` | `discovery`, `strategy` | `finops-calculator`, `rice-calculator` |
| `pmo` | **PMO / Delivery Manager** | `agent` | `strategy`, `backlog`, `export` | `business`, `strategy`, `backlog` | `stage-consistency-audit` |

### Engenharia, Dados & Operação
| ID | Papel | Modo Padrão | Etapas Líder | Etapas Revisor | Skills Padrão |
|---|---|---|---|---|---|
| `architect` | **Solutions Architect / Tech Lead** | `hybrid` | `architect` | `discovery`, `ux`, `backlog`, `security_qa` | `tech-spec-adr`, `diagram-linter` |
| `backend` | **Backend Specialist** | `hybrid` | `architect` | `backlog`, `security_qa` | `tech-spec-adr`, `openapi-linter`, `sql-ddl-linter` |
| `frontend` | **Frontend Specialist** | `hybrid` | `ux`, `architect` | `ux`, `backlog` | `user-journeys`, `interactive-html-prototype` |
| `devops` | **DevOps / SRE Specialist** | `hybrid` | `architect` | `business`, `security_qa` | `tech-spec-adr` |
| `data_ai` | **Data / Analytics & AI Engineer** | `off` | `architect` | `discovery`, `business` | `sql-ddl-linter` |
| `mobile` | **Mobile Specialist** | `off` | `ux`, `architect` | `ux`, `architect` | — |

### Qualidade, Segurança & Conformidade
| ID | Papel | Modo Padrão | Etapas Líder | Etapas Revisor | Skills Padrão |
|---|---|---|---|---|---|
| `qa` | **QA Engineer** | `agent` | `security_qa` | `discovery`, `ux`, `backlog`, `architect` | `backlog-integrity-audit`, `security-qa-audit`, `stage-consistency-audit` |
| `appsec` | **AppSec / Pentester** | `agent` | `security_qa` | `discovery`, `backlog`, `architect` | `stride-owasp-threat-model`, `security-qa-audit` |
| `legal_dpo` | **Legal / DPO (LGPD & Compliance)** | `off` | `security_qa` | `discovery`, `security_qa` | `security-qa-audit` |

### Lançamento & Adoção
| ID | Papel | Modo Padrão | Etapas Líder | Etapas Revisor | Skills Padrão |
|---|---|---|---|---|---|
| `pmm_gtm` | **Product Marketing / GTM (PMM)** | `off` | `business`, `export` | `discovery`, `strategy` | — |
| `tech_writer` | **Tech Writer / Enablement** | `off` | `export` | `ux`, `architect` | — |

---

## 3. Os 5 Playbooks Prontos de Squad

Playbooks ficam em `playbooks/*.yaml` e pré-configuram cadeiras, dicas de Discovery (`discovery_hints`) e etapas recomendadas para `skip`:

| Playbook ID | Nome | Etapas para `skip` | Destaques da Configuração |
|---|---|---|---|
| `saas-b2b` | **SaaS B2B Completo** | Nenhuma | Ativa `business_finops`, `data_ai`, `legal_dpo` e `pmm_gtm` como `agent`; `mobile` e `tech_writer` em `off`. Foco em multi-tenant, RBAC, SSO e LGPD. |
| `app-mobile` | **App Mobile (iOS / Android)** | Nenhuma | Ativa `mobile`, `data_ai` e `legal_dpo` como `agent`; desliga `frontend`. Foco em offline-first, permissões nativas e publicação nas lojas. |
| `api-microservice` | **API / Microsserviço Técnico** | `business`, `ux` | Squad enxuta: `backend`, `devops` e `tech_writer` como `agent`; desliga `designer`, `business_finops`, `frontend`, `mobile`. Foco em OpenAPI 3.1, SLA e segurança de APIs. |
| `produto-ia-rag` | **Produto de IA / Agentes / RAG** | Nenhuma | Ativa `data_ai`, `business_finops`, `appsec` e `legal_dpo`. Foco em evals, FinOps de tokens e defesa contra Prompt Injection. |
| `ecommerce` | **E-commerce / Marketplace** | Nenhuma | Squad completa com `mobile: hybrid`, `pmm_gtm`, `business_finops`, `legal_dpo` e `appsec`. Foco em conversão, checkout seguro, antifraude e logística. |

Uso ao criar um projeto:
```powershell
jarvis init "Minha API de Pagamentos" --playbook api-microservice --idea "Gateway REST..."
```

---

## 4. Sala de Guerra (War Room), Decision Advisor e Lições Aprendidas

### Sala de Guerra (`jarvis war-room`)
Convoque múltiplos especialistas simultaneamente para debater um dilema de produto ou arquitetura. Cada especialista responde sob sua ótica (PM, Arquiteto, AppSec, FinOps, etc.), o Jarvis gera uma síntese consolidada e você pode gravar o consenso direto no **Decision Log** com `--save`.

### Decision Advisor (`jarvis advise`)
Consulta estruturada de apoio à decisão considerando todo o contexto do projeto (artefatos já aprovados, anexos `[SRC-XX]` e restrições), devolvendo resposta direta, prós/contras, recomendação e título sugerido para registro.

### Memória de Lições Aprendidas Cross-Project (`[LESSON-XX]`)
Fica persistida em `workspaces/.jarvis_memory/lessons.json` (gerenciável via `jarvis lessons`, Web UI ou API `/api/lessons`). Cada lição possui categoria, o que aconteceu e **regra preventiva**, sendo injetada automaticamente em projetos futuros para evitar a repetição dos mesmos erros arquiteturais, de segurança ou de produto.
