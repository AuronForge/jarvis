"""Structured Markdown generators for all 8 Jarvis ceremonies and Decision Log."""

from __future__ import annotations

from ..models.artifacts import (
    BacklogOutput,
    BusinessFinOpsOutput,
    DiscoveryOutput,
    SecurityQAOutput,
    StrategyOutput,
    TechSpecOutput,
    UXPrototypeOutput,
)
from ..models.project import DecisionLogEntry, ProjectState


def render_discovery_md(state: ProjectState, data: DiscoveryOutput) -> str:
    lines: list[str] = [
        f"# {state.name} — Discovery & Visão de Produto",
        "",
        f"> **Projeto:** `{state.id}`  ",
        f"> **Atualizado em:** {state.updated_at}",
        "",
        "## Resumo Executivo",
        data.executive_summary,
        "",
        "## Declaração do Problema",
        data.problem_statement,
        "",
        "## Visão de Produto",
        data.product_vision,
        "",
        "## Proposta de Valor",
        *[f"- {item}" for item in data.value_proposition],
        "",
        "## Personas",
    ]
    for p in data.personas:
        lines.extend(
            [
                f"### {p.name} ({p.role}) — *{p.adoption_phase}*",
                "**Objetivos:**",
                *[f"- {g}" for g in p.goals],
                "**Dores:**",
                *[f"- {pain}" for pain in p.pain_points],
                "",
            ]
        )

    lines.extend(["## Princípios de Produto", *[f"- {pr}" for pr in data.product_principles], ""])
    lines.extend(
        [
            "## Hipóteses a Validar",
            "| ID | Hipótese | Método de Validação | Métrica de Sucesso |",
            "| :--- | :--- | :--- | :--- |",
            *[f"| {h.id} | {h.statement} | {h.validation_method} | {h.success_metric} |" for h in data.hypotheses],
            "",
            "## Matriz de Riscos",
            "| ID | Risco | Categoria | Probabilidade | Impacto | Mitigação |",
            "| :--- | :--- | :--- | :---: | :---: | :--- |",
            *[
                f"| {r.id} | {r.title} | {r.category} | {r.probability} | {r.impact} | {r.mitigation} |"
                for r in data.risks
            ],
            "",
        ]
    )
    if data.open_assumptions:
        lines.extend(["## Premissas em Aberto", *[f"- {a}" for a in data.open_assumptions], ""])
    if data.recommended_decisions:
        lines.extend(["## Decisões Recomendadas", *[f"- {d}" for d in data.recommended_decisions], ""])
    return "\n".join(lines).strip() + "\n"


def render_business_md(state: ProjectState, data: BusinessFinOpsOutput) -> str:
    lines: list[str] = [
        f"# {state.name} — Negócio, Lean Canvas & Viabilidade FinOps",
        "",
        "## Resumo Executivo",
        data.executive_summary,
        "",
        "## Lean Canvas",
    ]
    for block, items in data.lean_canvas.items():
        lines.append(f"### {block}")
        lines.extend([f"- {it}" for it in items])
        lines.append("")

    lines.extend(
        [
            "## Modelo de Monetização",
            data.monetization_model,
            "",
            "| Plano | Segmento | Ticket Mensal (BRL) | Clientes M6 | Clientes M12 |",
            "| :--- | :--- | :---: | :---: | :---: |",
            *[
                f"| {t.name} | {t.target_segment} | R$ {t.monthly_price_brl:,.2f} | {t.expected_customers_m6} | {t.expected_customers_m12} |"
                for t in data.pricing_tiers
            ],
            "",
            "## Estrutura de Custos (CapEx & OpEx)",
            "| Categoria | Item | Recorrência | Valor (BRL) | Notas |",
            "| :--- | :--- | :---: | :---: | :--- |",
            *[
                f"| {c.category} | {c.item} | {c.recurrence} | R$ {c.amount_brl:,.2f} | {c.notes} |"
                for c in data.cost_items
            ],
            "",
        ]
    )
    if data.unit_economics_notes:
        lines.extend(["## Unit Economics & Break-even", *[f"- {n}" for n in data.unit_economics_notes], ""])
    if data.gtm_summary:
        lines.extend(["## Estratégia Go-To-Market (GTM)", data.gtm_summary, ""])
        if data.gtm_channels:
            lines.extend([f"- {ch}" for ch in data.gtm_channels] + [""])
    return "\n".join(lines).strip() + "\n"


def render_strategy_md(state: ProjectState, data: StrategyOutput) -> str:
    lines: list[str] = [
        f"# {state.name} — Roadmap & Recorte de MVP",
        "",
        "## Estratégia Geral",
        data.strategy_summary,
        "",
        "## Objetivo do MVP",
        f"> {data.mvp_goal}",
        "",
        "## Fluxo de Fases (Mermaid)",
        "```mermaid",
        data.roadmap_mermaid.strip(),
        "```",
        "",
        "## Fases & Marcos (Milestones)",
    ]
    for m in data.milestones:
        lines.extend(
            [
                f"### {m.phase}: {m.name}",
                f"- **Objetivo:** {m.objective}",
                f"- **Público-alvo:** {m.target_audience}",
                "- **Entregáveis:**",
                *[f"  - {d}" for d in m.deliverables],
                "- **Critérios de Saída:**",
                *[f"  - {c}" for c in m.exit_criteria],
                "",
            ]
        )

    lines.extend(
        [
            "## Priorização de Escopo (MoSCoW + RICE)",
            "| ID | Funcionalidade | MoSCoW | Reach | Impact | Conf. | Effort | RICE | Justificativa |",
            "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |",
        ]
    )
    for item in data.scope_items:
        effort = item.rice_effort if item.rice_effort > 0 else 1.0
        rice = round((item.rice_reach * item.rice_impact * item.rice_confidence) / effort, 2)
        lines.append(
            f"| {item.id} | {item.feature} | **{item.moscow}** | {item.rice_reach} | "
            f"{item.rice_impact} | {item.rice_confidence:.2f} | {item.rice_effort:.1f} | {rice} | {item.rationale} |"
        )

    lines.extend(
        [
            "",
            "## Explicitamente Fora do MVP (Out of Scope)",
            *[f"- {o}" for o in data.out_of_scope],
            "",
            "## KPIs de Sucesso",
            *[f"- {k}" for k in data.success_kpis],
            "",
        ]
    )
    return "\n".join(lines).strip() + "\n"


def render_ux_md(state: ProjectState, data: UXPrototypeOutput) -> str:
    lines: list[str] = [
        f"# {state.name} — UX, Jornadas & Prototipação Interativa",
        "",
        "## Visão de Experiência (UX)",
        data.ux_summary,
        "",
        "## Princípios de Design",
        *[f"- {p}" for p in data.design_principles],
        "",
        "## Mapa de Navegação de Telas (Mermaid)",
        "```mermaid",
        data.screen_flow_mermaid.strip(),
        "```",
        "",
        "## Jornadas do Usuário",
    ]
    for j in data.user_journeys:
        lines.extend(
            [
                f"### {j.id} — {j.persona}: {j.goal}",
                "**Passos:**",
                *[f"1. {s}" for s in j.steps],
                "**Pontos de Atrito:**",
                *[f"- {f}" for f in j.friction_points],
                f"**Estado de Sucesso:** {j.success_state}",
                "",
            ]
        )

    lines.append("## Especificação de Telas")
    for sc in data.screens:
        lines.extend(
            [
                f"### {sc.id} — {sc.name} (`{sc.route}`)",
                sc.purpose,
                f"- **Componentes:** {', '.join(sc.key_components)}",
                f"- **Ações principais:** {', '.join(sc.primary_actions)}",
                *([f"- **Estados vazios/erro:** {'; '.join(sc.empty_or_error_states)}"] if sc.empty_or_error_states else []),
                "",
            ]
        )

    if data.prototypes:
        lines.append("## Protótipos HTML Interativos Gerados")
        for pr in data.prototypes:
            lines.append(f"- **{pr.title}** (`prototypes/{pr.filename}`): {pr.description}")
        lines.append("")
    return "\n".join(lines).strip() + "\n"


def render_backlog_md(state: ProjectState, data: BacklogOutput) -> str:
    total_points = sum(s.story_points for s in data.user_stories)
    lines: list[str] = [
        f"# {state.name} — Backlog & Histórias de Usuário",
        "",
        data.backlog_summary,
        "",
        f"- **Total de Épicos:** {len(data.epics)}",
        f"- **Total de User Stories:** {len(data.user_stories)}",
        f"- **Total de Story Points:** {total_points}",
        "",
        "## Épicos",
        "| ID | Título | Prioridade | Fase | Objetivo |",
        "| :--- | :--- | :---: | :---: | :--- |",
        *[f"| {e.id} | {e.title} | {e.priority} | {e.phase} | {e.objective} |" for e in data.epics],
        "",
        "## User Stories",
    ]
    for s in data.user_stories:
        deps = ", ".join(s.dependencies) if s.dependencies else "Nenhuma"
        lines.extend(
            [
                f"### {s.id} — {s.title}",
                f"> **Épico:** `{s.epic_id}` | **Prioridade:** `{s.priority}` | **Pontos:** `{s.story_points}` | **Dependências:** {deps}",
                "",
                f"**Como** {s.as_a}, **quero** {s.i_want}, **para que** {s.so_that}.",
                "",
                "**Critérios de Aceite:**",
                *[f"- [ ] {ac}" for ac in s.acceptance_criteria],
                "",
            ]
        )
    if data.delivery_sequence_notes:
        lines.extend(["## Sequenciamento Sugerido de Entrega", *[f"- {n}" for n in data.delivery_sequence_notes], ""])
    return "\n".join(lines).strip() + "\n"


def render_tech_spec_md(state: ProjectState, data: TechSpecOutput) -> str:
    lines: list[str] = [
        f"# {state.name} — Especificação Técnica & Contratos Executáveis",
        "",
        "## Visão Geral da Arquitetura",
        data.architecture_summary,
        "",
        "## Stack Tecnológica Recomendada",
        "| Camada / Área | Tecnologia |",
        "| :--- | :--- |",
        *[f"| {k} | {v} |" for k, v in data.recommended_stack.items()],
        "",
        "## Componentes do Sistema",
        "| Componente | Camada | Tecnologia | Responsabilidade | Notas de Escala |",
        "| :--- | :--- | :--- | :--- | :--- |",
        *[
            f"| {c.name} | {c.layer} | {c.technology} | {c.responsibility} | {c.scaling_notes} |"
            for c in data.components
        ],
        "",
        "## Modelo de Dados (Entidades)",
    ]
    for ent in data.data_entities:
        lines.extend(
            [
                f"### {ent.name}",
                ent.description,
                f"- **Campos-chave:** `{'`, `'.join(ent.key_fields)}`",
                *([f"- **Relacionamentos:** {', '.join(ent.relationships)}"] if ent.relationships else []),
                "",
            ]
        )

    lines.extend(
        [
            "## Contratos de API & Executáveis",
            "- Contrato OpenAPI 3.1: `openapi.yaml`",
            "- Script SQL/DDL: `schema.sql`",
            "- JSON Schemas das Entidades: `json-schemas/`",
            *[f"- `{c}`" for c in data.api_contracts],
            "",
            "## Segurança & Requisitos Não-Funcionais",
            *[f"- {nfr}" for nfr in data.security_and_nfrs],
            "",
        ]
    )

    if data.frontend_architecture:
        lines.extend(["## Especificação de Frontend", *[f"- {f}" for f in data.frontend_architecture], ""])
    if data.devops_cicd_plan:
        lines.extend(["## DevOps, CI/CD & Observabilidade", *[f"- {d}" for d in data.devops_cicd_plan], ""])
    if data.mobile_notes:
        lines.extend(["## Notas Mobile", *[f"- {m}" for m in data.mobile_notes], ""])

    lines.append("## Diagramas Mermaid")
    for diag in data.mermaid_diagrams:
        lines.extend([f"### {diag.title} (`diagrams/{diag.filename}`)", "```mermaid", diag.code.strip(), "```", ""])

    lines.append("## Diagramas de Sequência (`sequencediagram.org`)")
    for sd in data.sequence_diagrams:
        lines.extend(
            [
                f"### {sd.title} (`diagrams/{sd.filename}`)",
                sd.description,
                "",
                "```text",
                sd.sequencediagram_org_syntax.strip(),
                "```",
                "",
            ]
        )

    lines.extend(["## Plano de Implementação", *[f"- {step}" for step in data.implementation_blueprint], ""])
    return "\n".join(lines).strip() + "\n"


def render_adrs_md(state: ProjectState, data: TechSpecOutput) -> str:
    lines: list[str] = [f"# {state.name} — Architecture Decision Records (ADRs)", ""]
    for adr in data.adrs:
        lines.extend(
            [
                f"## {adr.id} — {adr.title}",
                f"**Status:** {adr.status}",
                "",
                f"**Contexto:** {adr.context}",
                "",
                f"**Decisão:** {adr.decision}",
                "",
                "**Consequências:**",
                *[f"- {c}" for c in adr.consequences],
                "",
            ]
        )
    return "\n".join(lines).strip() + "\n"


def render_security_qa_md(state: ProjectState, data: SecurityQAOutput) -> str:
    lines: list[str] = [
        f"# {state.name} — Segurança (STRIDE/OWASP), Pentest, QA & LGPD",
        "",
        "## Resumo Executivo",
        data.executive_summary,
        "",
        "## Superfície de Ataque",
        *[f"- {a}" for a in data.attack_surface],
        "",
        "## Threat Model (STRIDE + OWASP Top 10)",
        "| ID | STRIDE | OWASP | Ativo | Vetor de Ataque | Severidade | Mitigação |",
        "| :--- | :--- | :--- | :--- | :--- | :---: | :--- |",
        *[
            f"| {t.id} | {t.stride_category} | {t.owasp_ref} | {t.asset} | {t.attack_vector} | **{t.severity}** | {t.mitigation} |"
            for t in data.threats
        ],
        "",
        "## Plano & Cenários de Pentest",
        f"**Escopo autorizado:** {data.pentest_scope}",
        "",
    ]
    for p in data.pentest_scenarios:
        lines.extend(
            [
                f"### {p.id} — {p.title} (`{p.severity}` · {p.owasp_category})",
                f"- **Alvo:** `{p.target}`",
                f"- **Pré-condições:** {p.preconditions}",
                "- **Passos:**",
                *[f"  - {st}" for st in p.test_steps],
                f"- **Defesa esperada:** {p.expected_defense}",
                f"- **Critério de aprovação:** {p.pass_criteria}",
                "",
            ]
        )

    if data.security_stories:
        lines.append("## User Stories de Segurança (Injetáveis no Backlog)")
        for s in data.security_stories:
            lines.extend(
                [
                    f"### {s.id} — {s.title}",
                    f"**Como** {s.as_a}, **quero** {s.i_want}, **para que** {s.so_that}.",
                    *[f"- [ ] {ac}" for ac in s.acceptance_criteria],
                    "",
                ]
            )

    lines.extend(
        [
            "## Estratégia & Casos de Teste QA",
            data.qa_strategy,
            "",
            "| ID | Story | Tipo | Prioridade | Título | Resultado Esperado |",
            "| :--- | :---: | :---: | :---: | :--- | :--- |",
            *[
                f"| {q.id} | {q.story_id} | {q.test_type} | {q.priority} | {q.title} | {q.expected_result} |"
                for q in data.qa_test_cases
            ],
            "",
        ]
    )

    if data.lgpd_data_map:
        lines.extend(
            [
                "## Mapeamento LGPD (ROPA)",
                "| Dado | Categoria | Finalidade | Base Legal | Retenção | Controles |",
                "| :--- | :---: | :--- | :--- | :--- | :--- |",
                *[
                    f"| {i.data_element} | {i.category} | {i.purpose} | {i.legal_basis} | {i.retention_period} | {i.protection_controls} |"
                    for i in data.lgpd_data_map
                ],
                "",
            ]
        )
    if data.compliance_checklist:
        lines.extend(["## Checklist de Compliance", *[f"- [ ] {c}" for c in data.compliance_checklist], ""])

    return "\n".join(lines).strip() + "\n"


def render_decision_log_md(state: ProjectState, entries: list[DecisionLogEntry]) -> str:
    lines: list[str] = [
        f"# {state.name} — Decision Log",
        "",
        "| ID | Etapa | Origem | Título | Decisão | Justificativa | Data (UTC) |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for d in entries:
        lines.append(
            f"| {d.id} | {d.stage} | {d.source} | {d.title} | {d.decision} | {d.rationale} | {d.created_at[:19]} |"
        )
    return "\n".join(lines).strip() + "\n"
