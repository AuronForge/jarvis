# 04 — Motor Misto de Skills e Marketplace `.jpack`

O Jarvis utiliza um **Motor Misto de Skills** versionável em arquivos na pasta `skills/`: combinando **Skills de IA** (`SKILL.md` com instruções especializadas) e **Skills Determinísticas** (`SKILL.md` + `run.py` executadas em Python puro a **0 tokens**).

---

## 1. Tipos de Skill

| Tipo (`kind`) | Como funciona | Custo de Tokens | Uso típico |
|---|---|---|---|
| **`ai`** | Injeta as instruções especializadas do `SKILL.md` no prompt das etapas onde o papel dono está ativo. | Consome LLM | Entrevistas de Discovery, Jornadas UX, Protótipos HTML, ADRs, Threat Modeling STRIDE. |
| **`deterministic`** | Executa `run.py` diretamente sobre o JSON estruturado da etapa, gerando score (0–100), métricas, erros e avisos antes do Gate. | **0 tokens** | Cálculo RICE, FinOps/Break-even, detecção de ciclos no Backlog, lint de OpenAPI/SQL/Mermaid/`.sd`, auditoria QA/AppSec/LGPD. |
| **`hybrid`** | Combina instruções de prompt (`SKILL.md`) com validação/cálculo pós-geração (`run.py`). | Misto | Skills customizadas que guiam a IA e depois validam matematicamente o resultado. |

---

## 2. Catálogo Completo das 14 Skills Oficiais

### Skills Determinísticas (9 skills — 0 tokens)

| ID | Etapas | Pasta | O que valida/calcula |
|---|---|---|---|
| `rice-calculator` | `strategy` | `skills/pm/` | Recalcula score RICE, ordena prioridades e detecta inconsistências MoSCoW. |
| `finops-calculator` | `business` | `skills/business/` | Calcula custos mensais/anuais, projeção de receita, break-even e sanidade financeira (bloqueia custos negativos/inconsistentes). |
| `backlog-integrity-audit` | `backlog` | `skills/po/` | Verifica critérios BDD, pontos Fibonacci, vínculos com épicos e detecta **dependências circulares** no backlog. |
| `diagram-linter` | `strategy`, `architect` | `skills/architecture/` | Valida cabeçalhos Mermaid (`.mmd`) e blocos balanceados (`alt`/`opt`/`loop`/`end`) em `sequencediagram.org` (`.sd`). |
| `openapi-linter` | `architect` | `skills/backend/` | Faz parse YAML e valida estrutura OpenAPI 3.x (`openapi`, `info`, `paths`, `responses`). |
| `sql-ddl-linter` | `architect` | `skills/backend/` | Valida `CREATE TABLE`, `PRIMARY KEY`, parênteses balanceados e índices no `schema.sql`. |
| `stage-consistency-audit` | `discovery`, `strategy`, `backlog`, `architect` | `skills/pmo/` | Audita completude dos campos obrigatórios e consistência entre etapas antes do Decision Gate. |
| `security-qa-audit` | `security_qa` | `skills/quality-security/` | Verifica presença mínima de ameaças STRIDE/OWASP, cenários de Pentest, casos de teste QA e mapa de dados LGPD. |
| `traceability-audit` | `security_qa`, `export` | `skills/pmo/` | Verifica cobertura de testes QA sobre User Stories e sinaliza requisitos órfãos. |

### Skills de IA (5 skills)

| ID | Etapas | Pasta | Especialidade |
|---|---|---|---|
| `discovery-interview` | `discovery` | `skills/pm/` | Conduz Discovery multi-rodada avaliando o Radar de 7 dimensões (0–100%). |
| `user-journeys` | `discovery`, `strategy`, `backlog` | `skills/designer/` | Mapeia jornadas críticas, fricções de onboarding, fluxos de tela e estados de erro/vazio. |
| `interactive-html-prototype` | `ux` | `skills/designer/` | Gera protótipos navegáveis autocontidos em HTML+Tailwind compatíveis com `<iframe sandbox>` e `data-minerva-section`. |
| `tech-spec-adr` | `architect` | `skills/architecture/` | Projeta arquitetura em camadas, ADRs, contratos de API, ERD e diagramas Mermaid + `sequencediagram.org`. |
| `stride-owasp-threat-model` | `discovery`, `backlog`, `architect` | `skills/quality-security/` | Revisa requisitos, backlog e arquitetura sob STRIDE + OWASP Top 10 e elabora cenários de Pentest. |

---

## 3. Como Criar uma Nova Skill Customizada

Basta criar uma pasta dentro de `skills/<area>/<sua-skill>/`:

### Exemplo A — Skill de IA (`SKILL.md`)

```markdown
---
id: finops-aws-checklist
name: Checklist FinOps AWS
kind: ai
stages: [business, architect]
description: Garante boas práticas de redução de custos em arquiteturas AWS.
---

Ao projetar arquitetura ou custos em nuvem AWS:
- Prefira serverless ou Fargate Spot para cargas assíncronas no MVP.
- Estime transferência de dados (NAT Gateway / egress) separadamente.
- Defina alarmes de billing no AWS Budgets desde o dia 1.
```

### Exemplo B — Skill Determinística (`SKILL.md` + `run.py`)

```markdown
---
id: naming-convention-linter
name: Validador de Nomenclatura de APIs
kind: deterministic
stages: [architect]
description: Verifica se todos os endpoints OpenAPI seguem kebab-case e prefixo /v1/.
---
```

```python
# skills/backend/naming-convention-linter/run.py
def run(payload: dict) -> dict:
    openapi = str(payload.get("openapi_yaml") or "")
    errors = []
    warnings = []
    if "/v1/" not in openapi:
        warnings.append("Nenhum endpoint versionado com /v1/ detectado.")
    return {
        "passed": len(errors) == 0,
        "score": 100 if not errors and not warnings else 85,
        "errors": errors,
        "warnings": warnings,
        "metrics": {"checked_bytes": len(openapi)},
    }
```

Depois associe o `id` da nova skill a um ou mais papéis em `skills/roles.yaml` (ou diretamente na cadeira da squad do projeto).

---

## 4. Marketplace `.jpack` (Exportação e Importação Segura)

O formato **`.jpack`** permite empacotar suas Skills e Playbooks customizados para compartilhar entre projetos, equipes ou publicar em um repositório interno.

### Exportar um pacote `.jpack`

```powershell
# Exporta skills e playbooks em um arquivo .jpack com manifest + checksums SHA-256
jarvis pack-export "Jarvis Enterprise Pack" --out jarvis-enterprise.jpack
```

### Importar com Política de Segurança

Por padrão, o importador `.jpack` **valida integridade SHA-256**, **bloqueia path traversal** e **recusa automaticamente executores `.py`** de origem não verificada (importando apenas `SKILL.md` e `playbooks/*.yaml`):

```powershell
# Modo seguro padrão (ignora arquivos .py e lista o que foi pulado)
jarvis pack-import .\jarvis-enterprise.jpack

# Apenas quando o pacote for 100% confiável e revisado:
jarvis pack-import .\jarvis-enterprise.jpack --allow-code
```

A mesma operação está disponível na Web UI (aba **Marketplace `.jpack`**) e via API REST (`/api/marketplace/export` e `/api/marketplace/import`).
