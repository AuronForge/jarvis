"""Prompt templates enriched with Squad Roster, SKILL.md, Context Hub [SRC-XX], and Alexandria [KB-XX] (Onda 1 + Onda 2)."""

from __future__ import annotations

import json
from typing import Any

from ..models.project import STAGE_ORDER, ProjectState, StageName


def _format_context(
    state: ProjectState,
    up_to_stage: StageName | None = None,
    squad_block: str = "",
    sources_block: str = "",
    kb_block: str = "",
) -> str:
    sections = [
        f"PROJETO: {state.name} (id={state.id})",
        f"IDIOMA OBRIGATÓRIO DAS RESPOSTAS: {state.language}",
        f"IDEIA / BRIEFING INICIAL:\n{state.idea.strip()}",
    ]

    if squad_block:
        sections.append(squad_block)
    if sources_block:
        sections.append(sources_block)
    if kb_block:
        sections.append(kb_block)

    if state.decision_log:
        decisions_txt = "\n".join(
            f"- [{d.id}] ({d.stage}/{d.source}) {d.title}: {d.decision} | Justificativa: {d.rationale}"
            for d in state.decision_log
        )
        sections.append(f"DECISION LOG APROVADO (RESPEITE RIGOROSAMENTE):\n{decisions_txt}")

    for st in STAGE_ORDER:
        if st == StageName.EXPORT:
            break
        if up_to_stage and st == up_to_stage:
            break
        rec = state.stages.get(st.value)
        if rec and rec.approved_output:
            # Strip large html_code from UX context to keep downstream token budget lean
            clean_obj = dict(rec.approved_output)
            if st == StageName.UX and "prototypes" in clean_obj:
                clean_obj["prototypes"] = [
                    {"filename": p.get("filename"), "title": p.get("title"), "description": p.get("description")}
                    for p in (clean_obj.get("prototypes") or [])
                ]
            compact = json.dumps(clean_obj, ensure_ascii=False, indent=2)
            sections.append(f"CONTEXTO APROVADO DA ETAPA '{st.value.upper()}':\n{compact[:6000]}")

    return "\n\n---\n\n".join(sections)


def build_discovery_radar_prompts(
    state: ProjectState,
    round_number: int,
    previous_qa: list[dict[str, Any]],
    squad_block: str = "",
    sources_block: str = "",
    kb_block: str = "",
) -> tuple[str, str]:
    system_prompt = (
        "Você é o Product Manager (PM) liderando o Discovery Multi-Rodada no Jarvis.\n"
        "Avalie o nível atual de clareza (0 a 100) em exatamente 7 dimensões:\n"
        "1. problem (Problema & Dor)\n"
        "2. users_personas (Usuários & Personas)\n"
        "3. business_rules (Regras de Negócio)\n"
        "4. scope_constraints (Escopo & Restrições)\n"
        "5. risks (Riscos & Segurança)\n"
        "6. metrics_viability (Métricas & Viabilidade)\n"
        "7. integrations_data (Integrações & Dados)\n\n"
        "Gere de 3 a 4 perguntas cirúrgicas focadas SOMENTE nas dimensões com menor pontuação, "
        "com opções sugeridas práticas. Marque ready_to_close=true quando overall_readiness >= 80."
    )
    parts = [_format_context(state, up_to_stage=StageName.DISCOVERY, squad_block=squad_block, sources_block=sources_block, kb_block=kb_block)]
    if previous_qa:
        qa_txt = "\n".join(
            f"- [{q.get('id')}] ({q.get('dimension')}) {q.get('question')} => Resposta: {q.get('answer') or '(sem resposta)'}"
            for q in previous_qa
        )
        parts.append(f"RODADAS ANTERIORES DO DISCOVERY:\n{qa_txt}")
    parts.append(f"Execute a avaliação da RODADA {round_number} do Discovery Radar.")
    return system_prompt, "\n\n---\n\n".join(parts)


def build_clarify_prompts(
    state: ProjectState,
    stage: StageName,
    squad_block: str = "",
    sources_block: str = "",
    kb_block: str = "",
) -> tuple[str, str]:
    system_prompt = (
        "Você é um líder de produto e arquitetura no Jarvis.\n"
        "Regra de ouro: PERGUNTAR ANTES DE INVENTAR.\n"
        "Gere 3 a 5 perguntas objetivas de alto impacto com opções sugeridas para eliminar ambiguidades desta etapa."
    )
    user_prompt = (
        f"Etapa alvo: {stage.value}\n\n"
        f"{_format_context(state, up_to_stage=stage, squad_block=squad_block, sources_block=sources_block, kb_block=kb_block)}\n\n"
        "Gere as perguntas de clarificação mais relevantes para esta etapa."
    )
    return system_prompt, user_prompt


def build_stage_prompts(
    state: ProjectState,
    stage: StageName,
    clarifications: list[dict[str, Any]],
    feedback: str | None = None,
    squad_block: str = "",
    sources_block: str = "",
    kb_block: str = "",
) -> tuple[str, str]:
    role_map = {
        StageName.DISCOVERY: (
            "Você é o Product Manager (PM) com apoio do Product Designer e Business Analyst da Squad Híbrida Jarvis.\n"
            "Produza um Discovery profundo, concreto e sem clichês: problema real, visão, proposta de valor, personas, "
            "princípios, hipóteses mensuráveis, matriz de riscos e decisões recomendadas."
        ),
        StageName.BUSINESS: (
            "Você é o Business / FinOps Analyst + PMM/GTM da Squad Híbrida Jarvis.\n"
            "Estruture um Lean Canvas completo, modelo de monetização realista (em BRL), planos/preços com projeção de "
            "clientes nos meses 6 e 12, tabela de custos CapEx/OpEx (infra, tokens/IA, dev, ferramentas, marketing), "
            "notas de unit economics (CAC/LTV/Break-even) e estratégia inicial de Go-To-Market (GTM)."
        ),
        StageName.STRATEGY: (
            "Você é o PM + Product Owner + PMO da Squad Híbrida Jarvis.\n"
            "Estruture fases/marcos claros, priorização MoSCoW + RICE realista, itens fora de escopo, "
            "KPIs mensuráveis e diagrama Mermaid `flowchart LR` válido."
        ),
        StageName.UX: (
            "Você é o Product Designer (UX/UI) + Frontend Specialist da Squad Híbrida Jarvis.\n"
            "Mapeie jornadas críticas do usuário, inventário de telas com estados vazios/erro, diagrama Mermaid de "
            "navegação (`flowchart LR`) e gere pelo menos 1 protótipo HTML5 interativo autocontido (com CSS inline limpo, "
            "abas/filtros funcionais em JS vanilla e atributos `data-minerva-section` para Modo Apresentação na Minerva)."
        ),
        StageName.BACKLOG: (
            "Você é o Product Owner (PO) + QA Engineer da Squad Híbrida Jarvis.\n"
            "Quebre o MVP aprovado em Épicos e User Stories prontas para engenharia, com critérios de aceite "
            "em formato BDD/Gherkin, prioridade MoSCoW, story points Fibonacci (1, 2, 3, 5, 8) e dependências acíclicas."
        ),
        StageName.ARCHITECT: (
            "Você é o Solutions Architect liderando Backend, Frontend, DevOps/SRE, Data/AI e Mobile na Squad Híbrida Jarvis.\n"
            "Produza uma Especificação Técnica executável completa:\n"
            "- Stack, componentes, entidades, contratos de API, segurança/NFRs, ADRs\n"
            "- Diagramas Mermaid (`flowchart` + `erDiagram`) e `sequencediagram.org` (`.sd`)\n"
            "- Contrato `openapi_yaml` válido em OpenAPI 3.1 (YAML puro)\n"
            "- Script `schema_sql` válido em SQL/DDL (CREATE TABLE, PRIMARY KEY, CREATE INDEX)\n"
            "- Especificação de Frontend (`frontend_architecture`), DevOps/CI-CD (`devops_cicd_plan`), "
            "Tracking Plan de Dados/Analytics (`tracking_events`) e notas Mobile se aplicável."
        ),
        StageName.SECURITY_QA: (
            "Você é o AppSec/Pentester + QA Engineer + Legal/DPO (LGPD) da Squad Híbrida Jarvis.\n"
            "Produza uma auditoria completa antes do desenvolvimento:\n"
            "- Threat Model cobrindo STRIDE + OWASP Top 10 e superfície de ataque\n"
            "- Plano & Cenários concretos de Pentest (passos, defesa esperada e critérios de aprovação)\n"
            "- User Stories de segurança (BDD) prontas para injetar no Backlog\n"
            "- Estratégia e Casos de Teste QA (Unit/Integration/E2E/Security) vinculados às User Stories\n"
            "- Mapeamento de dados pessoais LGPD (ROPA, bases legais, retenção e controles)."
        ),
    }

    system_prompt = (
        f"{role_map[stage]}\n\n"
        "Regras obrigatórias:\n"
        "1. Seja concreto e específico ao domínio do projeto; cite `[SRC-XX]` e `[KB-XX]` quando relevante.\n"
        "2. Respeite 100% do Decision Log e das respostas de clarificação.\n"
        "3. Retorne APENAS o objeto JSON válido conforme o schema."
    )

    parts = [
        _format_context(
            state,
            up_to_stage=stage,
            squad_block=squad_block,
            sources_block=sources_block,
            kb_block=kb_block,
        )
    ]

    if clarifications:
        qa_lines = []
        for item in clarifications:
            ans = item.get("answer") or "(não respondida — sinalizar como premissa)"
            qa_lines.append(f"- [{item.get('id')}] {item.get('question')}\n  Resposta: {ans}")
        parts.append("RESPOSTAS DE CLARIFICAÇÃO DO USUÁRIO:\n" + "\n".join(qa_lines))

    existing_draft = state.stages[stage.value].draft_output
    if feedback and existing_draft:
        parts.append(
            "RASCUNHO ANTERIOR:\n"
            + json.dumps(existing_draft, ensure_ascii=False, indent=2)[:8000]
            + f"\n\nFEEDBACK DE REFINAMENTO (APLICAR INTEGRALMENTE):\n{feedback}"
        )

    parts.append(f"Gere agora a saída estruturada completa para a etapa '{stage.value}'.")
    return system_prompt, "\n\n---\n\n".join(parts)


def build_cross_review_prompts(
    state: ProjectState,
    stage: StageName,
    reviewer_role_id: str,
    reviewer_role_name: str,
    reviewer_mission: str,
    draft_payload: dict[str, Any],
) -> tuple[str, str]:
    system_prompt = (
        f"Você é o especialista **{reviewer_role_name}** (`{reviewer_role_id}`) atuando como REVISOR CRUZADO "
        "na Sala de Guerra do Jarvis.\n"
        f"Sua missão: {reviewer_mission}\n"
        "Audite criticamente o rascunho abaixo antes de ir para o Decision Gate humano. "
        "Retorne estritamente o JSON no schema CrossReviewFeedback."
    )
    user_prompt = (
        f"Projeto: {state.name} | Etapa em revisão: {stage.value}\n\n"
        f"RASCUNHO A AUDITAR:\n{json.dumps(draft_payload, ensure_ascii=False, indent=2)[:7000]}"
    )
    return system_prompt, user_prompt


def build_war_room_prompts(
    state: ProjectState,
    question: str,
    role_descriptions: list[str],
    sources_block: str = "",
    kb_block: str = "",
) -> tuple[str, str]:
    system_prompt = (
        "Você coordena a **Sala de Guerra do Jarvis** (debate multidisciplinar da Squad Híbrida).\n"
        "Para cada especialista convocado, apresente sua perspectiva distinta e recomendações práticas, "
        "seguidas de uma síntese executiva e proposta pronta para gravar no Decision Log."
    )
    user_prompt = (
        f"{_format_context(state, sources_block=sources_block, kb_block=kb_block)}\n\n"
        f"ESPECIALISTAS CONVOCADOS:\n" + "\n".join(role_descriptions) + "\n\n"
        f"PAUTA / BLOQUEIO NA SALA DE GUERRA:\n{question.strip()}"
    )
    return system_prompt, user_prompt


def build_section_refine_prompts(
    state: ProjectState,
    relative_path: str,
    selected_text: str,
    instruction: str,
) -> tuple[str, str]:
    system_prompt = (
        "Você é um editor técnico cirúrgico do Jarvis.\n"
        "Reescreva APENAS o trecho selecionado aplicando a instrução do usuário. Retorne JSON SectionRefineOutput."
    )
    user_prompt = (
        f"Projeto: {state.name} | Arquivo: {relative_path}\n\n"
        f"TRECHO SELECIONADO:\n{selected_text}\n\n"
        f"INSTRUÇÃO DE AJUSTE:\n{instruction}"
    )
    return system_prompt, user_prompt


def build_advisor_prompts(
    state: ProjectState,
    question: str,
    stage: str | None = None,
    sources_block: str = "",
    kb_block: str = "",
) -> tuple[str, str]:
    system_prompt = (
        "Você é o Decision Advisor do Jarvis — conselheiro sênior de Produto e Arquitetura.\n"
        "Compare 2 a 3 opções reais com prós, contras e esforço, dê uma recomendação clara e formule "
        "título e resumo prontos para gravar no Decision Log."
    )
    stage_note = f"Etapa em foco: {stage}" if stage else f"Etapa atual: {state.current_stage.value}"
    user_prompt = (
        f"{stage_note}\n\n"
        f"{_format_context(state, sources_block=sources_block, kb_block=kb_block)}\n\n"
        f"DÚVIDA / DECISÃO:\n{question.strip()}"
    )
    return system_prompt, user_prompt
