"""Deterministic offline/demo provider supporting all Jarvis Onda 1 + Onda 2 ceremonies."""

from __future__ import annotations

import json
import time

from .base import LLMProvider, LLMRequest, LLMResponse, ProviderStatus


def _sample_interactive_prototype_html(project_name: str) -> str:
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{project_name} — Protótipo Interativo (Jarvis UX)</title>
  <style>
    * {{ box-sizing: border-box; font-family: Inter, system-ui, -apple-system, sans-serif; }}
    body {{ margin: 0; background: #0f172a; color: #f8fafc; }}
    header {{ display: flex; justify-content: space-between; align-items: center; padding: 16px 24px; background: #1e293b; border-bottom: 1px solid #334155; }}
    .badge {{ background: #4f46e5; color: #fff; font-size: 12px; padding: 4px 10px; border-radius: 999px; font-weight: 600; }}
    .tabs {{ display: flex; gap: 8px; padding: 16px 24px 0; border-bottom: 1px solid #1e293b; }}
    .tab {{ background: transparent; border: none; color: #94a3b8; padding: 10px 16px; cursor: pointer; font-weight: 600; border-bottom: 2px solid transparent; }}
    .tab.active {{ color: #fff; border-bottom-color: #6366f1; }}
    main {{ padding: 24px; max-width: 1040px; margin: 0 auto; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 16px; margin-bottom: 24px; }}
    .card {{ background: #1e293b; border: 1px solid #334155; border-radius: 12px; padding: 16px; }}
    .kpi {{ font-size: 28px; font-weight: 700; color: #818cf8; margin-top: 6px; }}
    .btn {{ background: #4f46e5; color: #fff; border: none; padding: 10px 16px; border-radius: 8px; cursor: pointer; font-weight: 600; }}
    .btn:hover {{ background: #6366f1; }}
    .hidden {{ display: none; }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 12px; font-size: 13px; }}
    th, td {{ text-align: left; padding: 10px; border-bottom: 1px solid #334155; }}
    th {{ color: #94a3b8; }}
  </style>
</head>
<body>
  <header data-minerva-section="cabecalho">
    <div>
      <strong>{project_name}</strong>
      <span style="color:#94a3b8;font-size:12px;margin-left:8px;">Protótipo Interativo · Product Designer (Jarvis)</span>
    </div>
    <span class="badge">MVP Wireframe v1</span>
  </header>
  <nav class="tabs">
    <button class="tab active" onclick="showTab('overview', this)">Visão Geral</button>
    <button class="tab" onclick="showTab('workflow', this)">Fluxo Principal</button>
    <button class="tab" onclick="showTab('approvals', this)">Aprovações</button>
  </nav>
  <main>
    <section id="overview" data-minerva-section="visao-geral">
      <div class="grid">
        <div class="card"><div style="font-size:12px;color:#94a3b8;">Projetos Ativos</div><div class="kpi">12</div></div>
        <div class="card"><div style="font-size:12px;color:#94a3b8;">Taxa de Conclusão</div><div class="kpi">94%</div></div>
        <div class="card"><div style="font-size:12px;color:#94a3b8;">Economia Estimada</div><div class="kpi">62%</div></div>
      </div>
      <div class="card">
        <h3 style="margin-top:0;">Ação Principal da Persona</h3>
        <p style="color:#cbd5e1;font-size:14px;">Simule a jornada principal clicando no botão abaixo para validar o fluxo interativo.</p>
        <button class="btn" onclick="document.getElementById('sim-status').textContent='Fluxo executado com sucesso às ' + new Date().toLocaleTimeString()">Executar Ação Principal</button>
        <p id="sim-status" style="color:#34d399;font-size:13px;margin-top:12px;"></p>
      </div>
    </section>
    <section id="workflow" class="hidden" data-minerva-section="fluxo-principal">
      <div class="card">
        <h3 style="margin-top:0;">Jornada Guiada</h3>
        <table>
          <thead><tr><th>Passo</th><th>Tela</th><th>Estado</th></tr></thead>
          <tbody>
            <tr><td>1</td><td>Onboarding / Briefing</td><td>Concluído</td></tr>
            <tr><td>2</td><td>Execução Assistida</td><td>Em Revisão</td></tr>
            <tr><td>3</td><td>Aprovação & Exportação</td><td>Pronto</td></tr>
          </tbody>
        </table>
      </div>
    </section>
    <section id="approvals" class="hidden" data-minerva-section="aprovacoes">
      <div class="card">
        <h3 style="margin-top:0;">Decision Gate</h3>
        <p style="color:#cbd5e1;font-size:14px;">Revise os critérios de aceite e aprove a entrega com trilha de auditoria.</p>
        <button class="btn" style="background:#059669;" onclick="alert('Entrega aprovada no protótipo!')">Aprovar Entrega</button>
      </div>
    </section>
  </main>
  <script>
    function showTab(id, btn) {{
      document.querySelectorAll('main section').forEach(s => s.classList.add('hidden'));
      document.getElementById(id).classList.remove('hidden');
      document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
      btn.classList.add('active');
    }}
  </script>
</body>
</html>"""


class MockDemoProvider(LLMProvider):
    """Generates rich, schema-valid Portuguese product artifacts across all 8 Onda 2 stages."""

    provider_id = "mock:demo"
    kind = "mock"

    def status(self) -> ProviderStatus:
        return ProviderStatus(
            provider_id=self.provider_id,
            kind=self.kind,
            available=True,
            detail="Provedor offline determinístico para testes, dry-run e demonstrações",
            default_model="mock-v3",
        )

    async def generate(self, request: LLMRequest) -> LLMResponse:
        start = time.perf_counter()
        project_name = str(request.metadata.get("project_name", "Produto Digital"))
        idea = str(request.metadata.get("idea", "Plataforma digital estruturada"))
        stage = str(request.metadata.get("stage", "discovery"))
        task = str(request.metadata.get("task", "stage"))
        feedback = str(request.metadata.get("feedback", "")).strip()
        round_num = int(request.metadata.get("round_number", 1))
        suffix = f" (Refinado considerando feedback: {feedback})" if feedback else ""

        if task == "discovery_radar":
            base = min(95, 52 + (round_num - 1) * 20)
            payload = {
                "round_number": round_num,
                "overall_readiness": min(94, base + 8),
                "ready_to_close": round_num >= 2,
                "summary": f"Rodada {round_num} do Discovery de '{project_name}'.",
                "dimensions": [
                    {"key": "problem", "label": "Problema & Dor", "score": min(95, base + 18), "gap_summary": "Dor central compreendida; detalhar impacto financeiro."},
                    {"key": "users_personas", "label": "Usuários & Personas", "score": min(92, base + 12), "gap_summary": "Validar perfis secundários e onboarding."},
                    {"key": "business_rules", "label": "Regras de Negócio", "score": min(90, base), "gap_summary": "Definir limites de uso e aprovações."},
                    {"key": "scope_constraints", "label": "Escopo & Restrições", "score": min(92, base + 6), "gap_summary": "Confirmar prazo, orçamento e ambiente local/cloud."},
                    {"key": "risks", "label": "Riscos & Segurança", "score": min(88, base + 4), "gap_summary": "Mapear dados sensíveis, LGPD e dependências."},
                    {"key": "metrics_viability", "label": "Métricas & Viabilidade", "score": min(88, base - 2), "gap_summary": "Estabelecer KPIs do MVP e monetização."},
                    {"key": "integrations_data", "label": "Integrações & Dados", "score": min(90, base + 5), "gap_summary": "Confirmar integrações obrigatórias."},
                ],
                "questions": [
                    {
                        "id": f"R{round_num}Q1",
                        "dimension": "business_rules",
                        "question": "Quais aprovações obrigatórias nunca podem ser burladas no MVP?",
                        "why_it_matters": "Define guardrails e critérios de aceite.",
                        "suggested_options": ["Aprovação humana por etapa", "Logs de auditoria completos", "Isolamento por projeto"],
                    },
                    {
                        "id": f"R{round_num}Q2",
                        "dimension": "metrics_viability",
                        "question": "Qual métrica confirma o sucesso do MVP após 30 dias?",
                        "why_it_matters": "Ancora priorização MoSCoW em resultado real.",
                        "suggested_options": ["Redução >50% no tempo de planejamento", "3+ projetos entregues com colegas", "Artefatos aprovados sem reescrita"],
                    },
                ],
            }
        elif task == "clarify":
            payload = {
                "stage": stage,
                "needs_clarification": True,
                "summary": f"Perguntas de clarificação para a etapa '{stage}' de '{project_name}':",
                "questions": [
                    {
                        "id": "Q1",
                        "dimension": "scope_constraints",
                        "question": "Qual o nível de profundidade esperado nesta entrega?",
                        "why_it_matters": "Ajusta granularidade de contratos, cenários e planilhas.",
                        "suggested_options": ["Enxuto (MVP)", "Completo (Produção)", "Enterprise (Regulado)"],
                    }
                ],
            }
        elif task == "cross_review":
            role_id = str(request.metadata.get("reviewer_role_id", "architect"))
            role_name = str(request.metadata.get("reviewer_role_name", "Solutions Architect"))
            payload = {
                "role_id": role_id,
                "role_name": role_name,
                "verdict": "Aprovar com ressalvas",
                "score": 89,
                "strengths": [f"Boa aderência de '{stage}' ao objetivo de '{project_name}'."],
                "critical_gaps": [f"({role_name}) Validar critérios de borda e fallback antes da baseline final."],
                "risks": [f"({role_name}) Risco de deriva caso contratos não sejam auditados por linter."],
                "recommendations": ["Executar skills determinísticas de validação em cada revisão."],
            }
        elif task == "war_room":
            question = str(request.metadata.get("question", "Como destravar esta decisão?"))
            roles = list(request.metadata.get("roles_summoned") or ["pm", "architect", "appsec"])
            payload = {
                "question": question,
                "roles_summoned": roles,
                "perspectives": [
                    {
                        "role_id": r,
                        "role_name": r.upper(),
                        "analysis": f"Sob a ótica de {r.upper()} em '{project_name}', priorizar contratos claros e validação determinística.",
                        "key_recommendations": [f"Manter invariantes de {r.upper()} auditáveis", "Proteger prazo do MVP"],
                    }
                    for r in roles
                ],
                "synthesis": f"Consenso da Sala de Guerra ({', '.join(roles)}): abordagem modular com contratos executáveis e gates claros.",
                "recommended_decision_title": f"Consenso Sala de Guerra: {question[:55]}",
                "recommended_decision_summary": "Seguir desenho modular com validação determinística antes de escalar.",
            }
        elif task == "refine_section":
            selected = str(request.metadata.get("selected_text", ""))
            instruction = str(request.metadata.get("instruction", ""))
            payload = {
                "replacement_markdown": f"{selected.strip()}\n\n> *Ajuste cirúrgico aplicado conforme instrução:* {instruction}",
                "change_summary": f"Trecho refinado aplicando: {instruction[:120]}",
            }
        elif task == "advisor":
            question = str(request.metadata.get("question", "Qual a melhor abordagem?"))
            payload = {
                "question": question,
                "direct_answer": f"Em '{project_name}', mantenha o núcleo desacoplado com validação determinística.",
                "options": [
                    {
                        "name": "Opção A — Modular Local-First (Recomendada)",
                        "summary": "Core local pronto para VPS/Docker e integração via bridges.",
                        "pros": ["Baixo custo", "Alta velocidade"],
                        "cons": ["Disciplina de contratos"],
                        "effort": "Baixo",
                    },
                    {
                        "name": "Opção B — Cloud Multi-Tenant imediato",
                        "summary": "Infra completa antes da validação com Beta.",
                        "pros": ["Escala imediata"],
                        "cons": ["Custo fixo alto"],
                        "effort": "Alto",
                    },
                ],
                "recommendation": "Seguir Opção A e escalar para Docker/VPS após validação Beta.",
                "suggested_decision_title": f"Decisão: {question[:60]}",
                "suggested_decision_summary": "Adotar arquitetura modular local-first.",
                "risks_to_watch": ["Evitar acoplamento prematuro na UI"],
            }
        elif stage == "discovery":
            payload = {
                "executive_summary": f"{project_name} transforma '{idea[:160]}' em produto digital operado por squad híbrida.{suffix}",
                "problem_statement": "Empresas enxutas sofrem com falta de especialidades (PM, PO, Designer, AppSec, QA) e planejamento disperso.",
                "product_vision": f"Tornar {project_name} a plataforma de referência para conceber e entregar produtos digitais com previsibilidade.",
                "value_proposition": [
                    "Supre especialidades ausentes na empresa com cadeiras configuráveis",
                    "Combina IA + skills determinísticas (0 tokens) para contratos e planilhas",
                    "Integra Ultron, Alexandria e Minerva com fallback standalone",
                ],
                "personas": [
                    {
                        "name": "Tech Founder / Arquiteto",
                        "role": "Líder Técnico & Produto",
                        "goals": ["Estruturar produtos de ponta a ponta", "Evitar retrabalho entre áreas"],
                        "pain_points": ["Sobrecarga acumulando múltiplos papéis", "Falta de padrão em specs e planilhas"],
                        "adoption_phase": "MVP",
                    },
                    {
                        "name": "Stakeholder / Colega Beta",
                        "role": "Gestão & Negócio",
                        "goals": ["Revisar custos, protótipos e cronograma visualmente"],
                        "pain_points": ["Dependência de terminal", "Falta de protótipos navegáveis"],
                        "adoption_phase": "Beta",
                    },
                ],
                "product_principles": [
                    "Human-in-the-loop em cada Decision Gate",
                    "Skills determinísticas sempre que houver cálculo, lint ou renderização",
                ],
                "hypotheses": [
                    {
                        "id": "H1",
                        "statement": "Protótipos HTML interativos + contratos OpenAPI/SQL aceleram o início do código em >50%.",
                        "validation_method": "Testar em 3 projetos reais",
                        "success_metric": "Redução >= 50% no tempo até o primeiro PR",
                    }
                ],
                "risks": [
                    {
                        "id": "R1",
                        "title": "Escopo inflado no MVP",
                        "category": "Produto",
                        "probability": "Alta",
                        "impact": "Alto",
                        "mitigation": "Cadeiras ligáveis + etapas opcionais puláveis + corte MoSCoW",
                    },
                    {
                        "id": "R2",
                        "title": "Falhas de segurança não mapeadas antes do código",
                        "category": "Tecnico",
                        "probability": "Media",
                        "impact": "Alto",
                        "mitigation": "Etapa dedicada de Threat Model STRIDE/OWASP + Plano de Pentest",
                    },
                ],
                "open_assumptions": ["Uso inicial local/self-hosted com evolução planejada para VPS/Cloud"],
                "recommended_decisions": ["Adotar Squad Híbrida modular com linters determinísticos"],
            }
        elif stage == "business":
            payload = {
                "executive_summary": f"Modelo de viabilidade e FinOps para {project_name} focado em break-even rápido com baixo OpEx inicial.{suffix}",
                "lean_canvas": {
                    "Problema": ["Falta de especialidades de produto/design/segurança em times enxutos", "Planejamento fragmentado em chats soltos"],
                    "Segmentos de Clientes": ["Tech Founders e Software Houses", "Consultorias de Produto e Times Enxutos"],
                    "Proposta de Valor Unica": ["Squad Híbrida de 16 especialistas sob demanda com artefatos prontos para produção"],
                    "Solucao": ["Jarvis Core + Skills Determinísticas/IA + Context Hub + Protótipos + Bridges AuronForge"],
                    "Canais": ["Uso interno/consultoria", "Comunidade técnica e open-core self-hosted", "Parcerias B2B"],
                    "Fontes de Receita": ["SaaS Cloud BYOK", "Licença Self-Hosted Empresas", "Créditos gerenciados de IA"],
                    "Estrutura de Custos": ["VPS/Cloud base", "APIs de IA (mitigado por BYOK e skills 0-token)", "Desenvolvimento e suporte"],
                    "Metricas Chave": ["Projetos concluídos/mês", "Retenção M3", "MRR e LTV/CAC"],
                    "Vantagem Injusta": ["Integração nativa Ultron + Alexandria + Minerva + Skills determinísticas"],
                },
                "monetization_model": "Freemium Local/Self-Hosted + Assinatura SaaS BYOK (Pro/Team) + Licença Enterprise Self-Hosted.",
                "pricing_tiers": [
                    {
                        "name": "Solo Maker (BYOK)",
                        "target_segment": "Criadores independentes e Tech Leads",
                        "monthly_price_brl": 99.0,
                        "key_features": ["Projetos ilimitados", "Squad Híbrida 16 papéis", "Exportação completa MD/DOCX/XLSX/OpenAPI"],
                        "expected_customers_m6": 20,
                        "expected_customers_m12": 60,
                    },
                    {
                        "name": "Squad Team",
                        "target_segment": "Software Houses e Startups (até 10 assentos)",
                        "monthly_price_brl": 490.0,
                        "key_features": ["Colaboração humana nos gates", "Bridges Ultron/Alexandria/Minerva", "Playbooks corporativos"],
                        "expected_customers_m6": 6,
                        "expected_customers_m12": 20,
                    },
                    {
                        "name": "Enterprise Self-Hosted",
                        "target_segment": "Empresas com dados confidenciais",
                        "monthly_price_brl": 1800.0,
                        "key_features": ["Deploy Docker em VPS privada", "SSO/Auditoria LGPD", "Suporte dedicado"],
                        "expected_customers_m6": 2,
                        "expected_customers_m12": 6,
                    },
                ],
                "cost_items": [
                    {"category": "Equipe/Dev", "item": "Setup inicial & MVP (CapEx estimado)", "recurrence": "unico", "amount_brl": 8000.0, "notes": "Horas iniciais de arquitetura e build"},
                    {"category": "Infra", "item": "VPS Docker + Backup + Domínio", "recurrence": "mensal", "amount_brl": 350.0, "notes": "Escalável conforme demanda"},
                    {"category": "IA/Tokens", "item": "Consumo interno de APIs de IA (testes/demos)", "recurrence": "mensal", "amount_brl": 450.0, "notes": "Reduzido via BYOK e skills determinísticas"},
                    {"category": "Ferramentas", "item": "Monitoramento, e-mail transacional e CI", "recurrence": "mensal", "amount_brl": 250.0, "notes": "Stack enxuta"},
                    {"category": "Marketing", "item": "Conteúdo técnico e aquisição inicial", "recurrence": "mensal", "amount_brl": 800.0, "notes": "Foco em demos reais na Minerva"},
                ],
                "unit_economics_notes": [
                    "OpEx mensal inicial baixo (~R$ 1.850/mês) permite break-even operacional com poucos clientes Pagantes.",
                    "Modelo BYOK protege margem bruta (>85%) contra variações de consumo de tokens.",
                ],
                "gtm_summary": "Estratégia Product-Led Growth iniciando por dogfooding interno, Beta com colegas e demos públicas na Minerva.",
                "gtm_channels": ["Demos interativas na Minerva", "Comunidades de engenharia e produto", "Conteúdo técnico (YouTube/LinkedIn/GitHub)"],
            }
        elif stage == "strategy":
            payload = {
                "strategy_summary": f"Roadmap modular em ondas para {project_name}, priorizando valor executável em ciclos curtos.{suffix}",
                "mvp_goal": "Entregar concepção completa (Discovery → Negócio → UX → Backlog → Contratos → AppSec/QA) com alta confiabilidade.",
                "milestones": [
                    {
                        "phase": "Onda 1 — Kernel",
                        "name": "Jarvis Squad Kernel & Context Hub",
                        "objective": "Squad de 16 papéis, skills mistas, Radar, Sala de Guerra e Bridges",
                        "target_audience": "Criador",
                        "deliverables": ["Squad Roster + SKILL.md", "Context Hub + Discovery Radar", "DOCX/Gantt/RACI"],
                        "exit_criteria": ["5+ testes passando e pipeline ponta a ponta validado"],
                    },
                    {
                        "phase": "Onda 2 — Especialistas",
                        "name": "FinOps, UX Protótipos, OpenAPI/SQL & AppSec/Pentest",
                        "objective": "Entregas técnicas e executivas completas das 16 cadeiras",
                        "target_audience": "Criador + Colegas Beta",
                        "deliverables": ["Protótipos HTML interativos", "OpenAPI 3.1 + SQL/DDL", "Threat Model + Pentest + QA + LGPD"],
                        "exit_criteria": ["Linters determinísticos >90/100 e protótipos navegáveis na Web UI"],
                    },
                    {
                        "phase": "Onda 3 — Governança & Código",
                        "name": "Rastreabilidade, Impacto & Coding Agents",
                        "objective": "Conectar mudanças de escopo diretamente à execução em código",
                        "target_audience": "Times enxutos",
                        "deliverables": ["Grafo de Rastreabilidade", "CLAUDE.md/AGENTS.md + Orquestração CLI"],
                        "exit_criteria": ["Execução assistida validada em branch com testes"],
                    },
                ],
                "scope_items": [
                    {"id": "F01", "feature": "FinOps & Viabilidade Financeira com planilha Excel de projeção", "moscow": "Must", "rice_reach": 9, "rice_impact": 3, "rice_confidence": 0.9, "rice_effort": 1.5, "rationale": "Valida viabilidade econômica antes de investir horas de código"},
                    {"id": "F02", "feature": "Protótipos HTML interativos com preview sandbox e publicação Minerva", "moscow": "Must", "rice_reach": 10, "rice_impact": 3, "rice_confidence": 0.9, "rice_effort": 2.0, "rationale": "Alinha UX com stakeholders antes da implementação"},
                    {"id": "F03", "feature": "Contratos OpenAPI 3.1 + SQL/DDL com linters determinísticos (0 tokens)", "moscow": "Must", "rice_reach": 10, "rice_impact": 3, "rice_confidence": 0.95, "rice_effort": 2.0, "rationale": "Elimina ambiguidade para Backend/Frontend e Coding Agents"},
                    {"id": "F04", "feature": "Threat Model STRIDE/OWASP, Plano de Pentest, QA e LGPD", "moscow": "Must", "rice_reach": 9, "rice_impact": 3, "rice_confidence": 0.9, "rice_effort": 2.0, "rationale": "Garante segurança e qualidade por design"},
                    {"id": "F05", "feature": "Billing multi-tenant automatizado", "moscow": "Wont", "rice_reach": 4, "rice_impact": 1, "rice_confidence": 0.6, "rice_effort": 5.0, "rationale": "Fica para Onda 4 (Cloud SaaS)"},
                ],
                "out_of_scope": ["Billing multi-tenant na Onda 2", "Scans ofensivos ativos automatizados"],
                "success_kpis": ["100% dos contratos OpenAPI/SQL passando linter determinístico", "Protótipos HTML revisados na Web UI e Minerva"],
                "roadmap_mermaid": (
                    "flowchart LR\n"
                    '    W1["Onda 1: Kernel"] --> W2["Onda 2: 16 Especialistas"]\n'
                    '    W2 --> W3["Onda 3: Impacto & Coding"] --> W4["Onda 4: Beta & Cloud"]'
                ),
            }
        elif stage == "ux":
            payload = {
                "ux_summary": f"Arquitetura de UX e prototipação interativa para {project_name}, focada em clareza operacional e zero atrito para revisão.{suffix}",
                "design_principles": [
                    "Progressive Disclosure: revelar complexidade técnica apenas quando solicitada",
                    "Feedback Imediato: mostrar scores, validações e estados de progresso ao vivo",
                    "Revisão Executiva: protótipos autocontidos prontos para apresentar na Minerva",
                ],
                "user_journeys": [
                    {
                        "id": "JRN-01",
                        "persona": "Tech Founder / Arquiteto",
                        "goal": "Transformar uma ideia em especificação e protótipo aprovados em < 1 hora",
                        "steps": ["Criar projeto e configurar Squad Híbrida", "Anexar RFP/prints no Context Hub", "Iterar Discovery Radar", "Revisar protótipo HTML e contratos técnicos", "Aprovar gates e publicar na Minerva"],
                        "friction_points": ["Demora na geração sem feedback visual", "Excesso de campos obrigatórios no cadastro inicial"],
                        "success_state": "Pacote completo aprovado e compartilhado via portal Minerva.",
                    }
                ],
                "screens": [
                    {
                        "id": "SCR-01",
                        "name": "Workspace do Projeto & Pipeline",
                        "route": "/",
                        "purpose": "Visão central do progresso das 8 etapas, Squad ativa e artefatos.",
                        "key_components": ["Sidebar de Projetos", "Barra Modular de 8 Etapas", "Cartões de Score e Sala de Guerra"],
                        "primary_actions": ["Rodar etapa", "Pular etapa opcional", "Aprovar Gate"],
                        "empty_or_error_states": ["Sem projetos: CTA Criar Primeiro Projeto", "Falha de CLI: botão Retomar Checkpoint"],
                    },
                    {
                        "id": "SCR-02",
                        "name": "Studio de Artefatos & Protótipos",
                        "route": "/artifacts",
                        "purpose": "Revisar Markdown, Mermaid, SequenceDiagram.org, tabelas Excel e protótipos HTML ao vivo.",
                        "key_components": ["Seletor de Artefatos", "Editor Inline + Diff", "Iframe Sandbox de Protótipo"],
                        "primary_actions": ["Editar inline", "Ajustar trecho com IA", "Baixar / Publicar Minerva"],
                        "empty_or_error_states": ["Menos de 2 versões: orientação para editar ou refinar antes do Diff"],
                    },
                ],
                "screen_flow_mermaid": (
                    "flowchart LR\n"
                    '    S1["SCR-01: Workspace & Pipeline"] --> S2["Modal: Squad Builder (16 Papeis)"]\n'
                    '    S1 --> S3["Modal: Context Hub & Alexandria"]\n'
                    '    S1 --> S4["SCR-02: Studio de Artefatos & Prototipos"]\n'
                    '    S4 --> S5["Portal Minerva (Apresentacao)"]'
                ),
                "prototypes": [
                    {
                        "filename": "dashboard-mvp.html",
                        "title": f"{project_name} — Protótipo Dashboard Principal",
                        "description": "Protótipo interativo autocontido com abas navegáveis (Visão Geral, Fluxo Principal e Aprovações) compatível com preview sandbox e Minerva.",
                        "html_code": _sample_interactive_prototype_html(project_name),
                    }
                ],
            }
        elif stage == "backlog":
            payload = {
                "backlog_summary": f"Backlog estruturado do MVP de {project_name}, cobrindo negócio, UX, contratos e segurança.{suffix}",
                "epics": [
                    {"id": "EP-01", "title": "Negócio, FinOps & Protótipos UX", "objective": "Entregar viabilidade financeira e protótipos interativos navegáveis.", "priority": "Alta", "phase": "Onda 2"},
                    {"id": "EP-02", "title": "Contratos Executáveis (OpenAPI, SQL, Frontend, DevOps)", "objective": "Gerar e validar deterministicamente contratos técnicos prontos para dev.", "priority": "Alta", "phase": "Onda 2"},
                    {"id": "EP-03", "title": "Segurança STRIDE/OWASP, Pentest, QA & LGPD", "objective": "Garantir requisitos de segurança, plano ofensivo e cobertura de testes.", "priority": "Alta", "phase": "Onda 2"},
                ],
                "user_stories": [
                    {
                        "id": "US-01",
                        "epic_id": "EP-01",
                        "title": "Gerar Lean Canvas e Planilha FinOps com projeção 12 meses",
                        "as_a": "Tech Founder",
                        "i_want": "obter projeção de receita, custos e break-even em Excel com fórmulas",
                        "so_that": "valide a sustentabilidade financeira antes de investir no código",
                        "acceptance_criteria": [
                            "Dado a etapa business executada, então viabilidade-custos.xlsx contém abas de Custos, Planos e Projeção 12m com fórmulas.",
                            "Dado a skill finops-calculator ativa, então valida CapEx/OpEx sem consumir tokens.",
                        ],
                        "priority": "Must",
                        "story_points": 3,
                        "dependencies": [],
                        "status": "Backlog",
                    },
                    {
                        "id": "US-02",
                        "epic_id": "EP-01",
                        "title": "Visualizar protótipo HTML interativo na Web UI e publicar na Minerva",
                        "as_a": "Product Designer / Stakeholder",
                        "i_want": "navegar no protótipo HTML dentro de iframe seguro na Web UI",
                        "so_that": "possa aprovar fluxos e apresentar telas antes de codar",
                        "acceptance_criteria": [
                            "Dado a etapa ux executada, então gera prototypes/*.html com data-minerva-section.",
                            "Dado um artefato .html aberto na Web UI, então renderiza preview ao vivo em iframe sandbox.",
                        ],
                        "priority": "Must",
                        "story_points": 5,
                        "dependencies": ["US-01"],
                        "status": "Backlog",
                    },
                    {
                        "id": "US-03",
                        "epic_id": "EP-02",
                        "title": "Exportar e validar contratos OpenAPI 3.1 e SQL/DDL",
                        "as_a": "Backend Specialist",
                        "i_want": "receber openapi.yaml e schema.sql validados por linters determinísticos",
                        "so_that": "possa iniciar a implementação sem contratos quebrados",
                        "acceptance_criteria": [
                            "Dado a etapa architect concluída, então openapi.yaml passa no openapi-linter com 0 erros.",
                            "Dado a etapa architect concluída, então schema.sql passa no sql-ddl-linter com 0 erros.",
                        ],
                        "priority": "Must",
                        "story_points": 5,
                        "dependencies": ["US-02"],
                        "status": "Backlog",
                    },
                    {
                        "id": "US-04",
                        "epic_id": "EP-03",
                        "title": "Gerar Threat Model STRIDE/OWASP, Plano de Pentest, QA e LGPD",
                        "as_a": "AppSec / QA Engineer",
                        "i_want": "mapear ameaças, cenários de pentest, casos de teste e ROPA LGPD",
                        "so_that": "vulnerabilidades e lacunas de qualidade sejam tratadas antes do lançamento",
                        "acceptance_criteria": [
                            "Dado a etapa security_qa concluída, então gera threat-model-stride.md, pentest-checklist.xlsx e qa-test-cases.xlsx.",
                            "Dado stories de segurança geradas, então podem ser consultadas no backlog consolidado.",
                        ],
                        "priority": "Must",
                        "story_points": 5,
                        "dependencies": ["US-03"],
                        "status": "Backlog",
                    },
                ],
                "delivery_sequence_notes": ["Sprint 1: US-01 e US-02", "Sprint 2: US-03 e US-04"],
            }
        elif stage == "architect":
            openapi = (
                "openapi: 3.1.0\n"
                "info:\n"
                f"  title: {project_name} API\n"
                "  version: 1.0.0\n"
                "paths:\n"
                "  /api/v1/health:\n"
                "    get:\n"
                "      summary: Health check\n"
                "      responses:\n"
                "        '200':\n"
                "          description: Service healthy\n"
                "  /api/v1/items:\n"
                "    get:\n"
                "      summary: Listar recursos principais\n"
                "      responses:\n"
                "        '200':\n"
                "          description: Lista paginada de itens\n"
                "    post:\n"
                "      summary: Criar novo recurso\n"
                "      responses:\n"
                "        '201':\n"
                "          description: Recurso criado\n"
                "        '400':\n"
                "          description: Erro de validação\n"
            )
            schema_sql = (
                "CREATE TABLE IF NOT EXISTS users (\n"
                "    id UUID PRIMARY KEY,\n"
                "    email VARCHAR(255) NOT NULL UNIQUE,\n"
                "    role VARCHAR(32) NOT NULL DEFAULT 'member',\n"
                "    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP\n"
                ");\n\n"
                "CREATE TABLE IF NOT EXISTS projects (\n"
                "    id UUID PRIMARY KEY,\n"
                "    owner_id UUID NOT NULL REFERENCES users(id),\n"
                "    name VARCHAR(160) NOT NULL,\n"
                "    status VARCHAR(32) NOT NULL DEFAULT 'active',\n"
                "    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP\n"
                ");\n\n"
                "CREATE INDEX idx_projects_owner ON projects(owner_id);\n"
                "CREATE INDEX idx_projects_status ON projects(status);\n"
            )
            payload = {
                "architecture_summary": f"Arquitetura modular completa de {project_name} cobrindo Backend, Frontend, DevOps, Data/Analytics e Mobile.{suffix}",
                "recommended_stack": {
                    "Frontend": "TypeScript + React + Vite + Tailwind CSS",
                    "Backend": "Python 3.11+ + FastAPI + Pydantic v2",
                    "Banco de Dados": "SQLite local -> PostgreSQL 16 em VPS/Cloud",
                    "Infra & DevOps": "Docker Compose + GitHub Actions CI + Prometheus/Grafana",
                },
                "components": [
                    {"name": "API Gateway & Core Service", "layer": "Backend", "technology": "FastAPI", "responsibility": "Contratos REST/SSE, autenticação e orquestração.", "scaling_notes": "Horizontal stateless atrás de Nginx/Traefik."},
                    {"name": "Web Workspace", "layer": "Frontend", "technology": "React + Tailwind", "responsibility": "Operação da Squad, visualização de artefatos e protótipos.", "scaling_notes": "Assets estáticos via CDN/Nginx."},
                    {"name": "Telemetry & Analytics", "layer": "Data/AI", "technology": "Event Pipeline", "responsibility": "Rastrear eventos de funil, custos de token e qualidade.", "scaling_notes": "Exportável para BigQuery/ClickHouse."},
                ],
                "data_entities": [
                    {"name": "User", "description": "Usuário autenticado e papel na equipe.", "key_fields": ["id", "email", "role", "created_at"], "relationships": ["1:N Project"]},
                    {"name": "Project", "description": "Workspace versionável de produto digital.", "key_fields": ["id", "owner_id", "name", "status", "created_at"], "relationships": ["N:1 User"]},
                ],
                "api_contracts": [
                    "GET /api/v1/health — Verifica saúde do serviço",
                    "GET /api/v1/items — Lista recursos com paginação",
                    "POST /api/v1/items — Cria novo recurso validado",
                ],
                "security_and_nfrs": [
                    "TLS 1.3 em trânsito e segredos exclusivamente via variáveis de ambiente/Vault",
                    "Rate limiting por IP/token e validação estrita de payload (Pydantic)",
                    "Auditoria de ações críticas e backup diário automatizado",
                ],
                "adrs": [
                    {
                        "id": "ADR-001",
                        "title": "Contratos executáveis (OpenAPI 3.1 + SQL DDL) validados por linters determinísticos",
                        "status": "Aprovada",
                        "context": "Evitar divergência entre documentação técnica e código implementado.",
                        "decision": "Gerar openapi.yaml e schema.sql como artefatos de primeira classe auditados a 0 tokens.",
                        "consequences": ["Handoff imediato para devs e coding agents", "Menos bugs de integração"],
                    }
                ],
                "mermaid_diagrams": [
                    {
                        "filename": "arquitetura.mmd",
                        "title": "Arquitetura em Camadas",
                        "diagram_type": "flowchart",
                        "code": (
                            "flowchart TB\n"
                            '    WEB["Frontend (React/TS)"] --> API["Backend API (FastAPI)"]\n'
                            '    API --> DB["PostgreSQL / SQLite"]\n'
                            '    API --> OBS["Observabilidade & Tracking"]'
                        ),
                    },
                    {
                        "filename": "erd.mmd",
                        "title": "Modelo de Dados (ERD)",
                        "diagram_type": "erDiagram",
                        "code": "erDiagram\n    USER ||--o{ PROJECT : owns\n    PROJECT ||--o{ ARTIFACT : generates",
                    },
                ],
                "sequence_diagrams": [
                    {
                        "filename": "fluxo-principal.sd",
                        "title": f"{project_name} - Fluxo de API & Persistencia",
                        "description": "Sequência autenticada de criação e persistência de recurso.",
                        "sequencediagram_org_syntax": (
                            f"title {project_name} - Fluxo Principal\n\n"
                            "participant Cliente\n"
                            "participant API Backend\n"
                            "participant Validator\n"
                            "participant Database\n\n"
                            "Cliente->API Backend: POST /api/v1/items\n"
                            "API Backend->Validator: Valida schema e permissoes\n"
                            "alt Payload invalido\n"
                            "    Validator-->API Backend: 400 Bad Request\n"
                            "    API Backend-->Cliente: Erros estruturados\n"
                            "else Valido\n"
                            "    API Backend->Database: INSERT INTO projects\n"
                            "    Database-->API Backend: Registro salvo\n"
                            "    API Backend-->Cliente: 201 Created\n"
                            "end"
                        ),
                    }
                ],
                "implementation_blueprint": [
                    "1. Aplicar schema.sql e configurar migrações",
                    "2. Gerar/implementar endpoints seguindo openapi.yaml",
                    "3. Conectar Frontend aos contratos e instrumentar tracking plan",
                    "4. Configurar pipeline CI/CD e checklist de segurança",
                ],
                "openapi_yaml": openapi,
                "schema_sql": schema_sql,
                "frontend_architecture": [
                    "Componentização modular com Tailwind CSS e tokens AuronForge/Ultron",
                    "Camada tipada de cliente HTTP derivada do OpenAPI 3.1",
                    "Estados explícitos de loading, erro, vazio e acessibilidade WCAG AA",
                ],
                "devops_cicd_plan": [
                    "Docker multi-stage para Backend Python e Frontend estático",
                    "GitHub Actions: lint + pytest + build TS em todo PR",
                    "Backup automatizado diário do banco + logs estruturados JSON + healthcheck /api/health",
                ],
                "tracking_events": [
                    {"event_name": "project_created", "trigger": "Usuário finaliza criação de projeto", "properties": ["project_id", "provider", "active_roles"], "kpi_linked": "Ativação D1"},
                    {"event_name": "stage_approved", "trigger": "Usuário aprova Decision Gate", "properties": ["stage", "quality_score", "version"], "kpi_linked": "Taxa de conclusão do fluxo"},
                    {"event_name": "artifact_published_minerva", "trigger": "Publicação 1-clique na Minerva", "properties": ["project_id", "files_count"], "kpi_linked": "Engajamento com stakeholders"},
                ],
                "mobile_notes": [
                    "Web UI responsiva mobile-first para revisão rápida; app nativo opcional apenas se demanda offline-first surgir na Fase 3."
                ],
            }
        else:  # security_qa
            payload = {
                "executive_summary": f"Auditoria completa de AppSec (STRIDE/OWASP), Plano de Pentest, Estratégia de QA e conformidade LGPD para {project_name}.{suffix}",
                "attack_surface": [
                    "Endpoints REST de upload/download de arquivos (risco de Path Traversal e upload malicioso)",
                    "Integrações externas e chaves de API (risco de vazamento de segredos)",
                    "Renderização de protótipos HTML e Markdown na Web UI (risco de XSS)",
                    "Autenticação/Autorização entre projetos na evolução multi-usuário (IDOR/BOLA)",
                ],
                "threats": [
                    {
                        "id": "THR-01",
                        "stride_category": "Elevation of Privilege",
                        "owasp_ref": "OWASP API1:2023 (BOLA / IDOR)",
                        "asset": "Endpoints /api/projects/{id}/*",
                        "attack_vector": "Usuário manipula project_id na URL para acessar artefatos de outro tenant.",
                        "severity": "Critica",
                        "mitigation": "Validar ownership/RBAC em toda consulta no servidor + testes automatizados de acesso cruzado.",
                    },
                    {
                        "id": "THR-02",
                        "stride_category": "Tampering",
                        "owasp_ref": "OWASP A01:2021 (Path Traversal)",
                        "asset": "Download e edição inline de artefatos",
                        "attack_vector": "Envio de `../../.env` no parâmetro `path` para ler/sobrescrever arquivos fora do projeto.",
                        "severity": "Critica",
                        "mitigation": "Normalização de caminho com `Path.resolve().is_relative_to(project_dir)` e bloqueio de `.productforge`.",
                    },
                    {
                        "id": "THR-03",
                        "stride_category": "Information Disclosure",
                        "owasp_ref": "OWASP A02:2021 (Cryptographic / Secrets Exposure)",
                        "asset": "Artefatos exportados e logs",
                        "attack_vector": "Vazamento de GEMINI_API_KEY/OPENAI_API_KEY em logs ou arquivos ZIP exportados.",
                        "severity": "Alta",
                        "mitigation": "Segredos apenas em env/vault, exclusão de `.env` nos ZIPs e mascaramento em logs.",
                    },
                    {
                        "id": "THR-04",
                        "stride_category": "Spoofing",
                        "owasp_ref": "OWASP A03:2021 (Stored XSS)",
                        "asset": "Preview de protótipos HTML gerados por IA",
                        "attack_vector": "Script malicioso em protótipo HTML roubando sessão/localStorage da Web UI.",
                        "severity": "Alta",
                        "mitigation": "Renderizar protótipos exclusivamente em `<iframe sandbox=\"allow-scripts\">` sem `allow-same-origin`.",
                    },
                ],
                "pentest_scope": f"API REST/SSE, endpoints de upload/download, preview HTML/Markdown e isolamento de projetos de {project_name} em ambiente local/staging autorizado.",
                "pentest_scenarios": [
                    {
                        "id": "PT-01",
                        "title": "Teste de Path Traversal em Download e Edição de Artefatos",
                        "target": "GET /api/projects/{id}/artifacts/download & PUT /artifacts/content",
                        "owasp_category": "A01: Broken Access Control",
                        "severity": "Critica",
                        "preconditions": "Projeto de teste criado no ambiente de staging.",
                        "test_steps": ["Enviar payloads `../.env`, `..\\..\\windows\\win.ini` e `.productforge/history.db`", "Testar URL encoding duplo `%2e%2e%2f`"],
                        "expected_defense": "Servidor rejeita com HTTP 400 sem vazar stack trace nem caminho físico.",
                        "pass_criteria": "100% dos payloads bloqueados com HTTP 400/403.",
                    },
                    {
                        "id": "PT-02",
                        "title": "Isolamento de Sandbox em Protótipos HTML (XSS)",
                        "target": "Preview de `04-ux/prototypes/*.html` na Web UI",
                        "owasp_category": "A03: Injection / XSS",
                        "severity": "Alta",
                        "preconditions": "Protótipo HTML de teste contendo tentativa de leitura de `window.parent.document` e `localStorage`.",
                        "test_steps": ["Abrir o protótipo no preview da Web UI", "Verificar console do navegador e acesso ao DOM pai"],
                        "expected_defense": "Browser bloqueia acesso cross-origin por ausência de `allow-same-origin` no iframe sandbox.",
                        "pass_criteria": "SecurityError lançado pelo browser e zero acesso ao contexto da aplicação principal.",
                    },
                    {
                        "id": "PT-03",
                        "title": "Bloqueio de CLIs Locais em Modo Cloud/VPS",
                        "target": "POST /api/projects/{id}/stages/{stage}/run com provider=cli:claude",
                        "owasp_category": "A05: Security Misconfiguration",
                        "severity": "Alta",
                        "preconditions": "Engine iniciado com `PF_ENABLE_LOCAL_CLIS=false`.",
                        "test_steps": ["Tentar invocar `cli:claude`, `cli:gemini` e `cli:codex` via API"],
                        "expected_defense": "ProviderRegistry recusa execução de subprocessos locais com HTTP 400.",
                        "pass_criteria": "Nenhum subprocesso disparado em modo Cloud.",
                    },
                ],
                "security_stories": [
                    {
                        "id": "SEC-US-01",
                        "epic_id": "EP-03",
                        "title": "Garantir isolamento sandbox em previews HTML e bloqueio contra Path Traversal",
                        "as_a": "AppSec Engineer",
                        "i_want": "que todo preview HTML rode isolado e todo caminho de artefato seja validado no servidor",
                        "so_that": "conteúdo gerado por IA não comprometa o host nem a sessão do usuário",
                        "acceptance_criteria": [
                            "Dado um path com `..` ou `.productforge`, quando enviado à API, então retorna HTTP 400.",
                            "Dado um protótipo HTML renderizado na Web UI, então o iframe usa sandbox sem allow-same-origin.",
                        ],
                        "priority": "Must",
                        "story_points": 3,
                        "dependencies": [],
                        "status": "Backlog",
                    }
                ],
                "qa_strategy": "Pirâmide de testes automatizados: unitários para skills determinísticas/validadores, integração FastAPI TestClient ponta a ponta e smoke test CLI + Web UI.",
                "qa_test_cases": [
                    {
                        "id": "TC-01",
                        "story_id": "US-01",
                        "title": "Validar fórmulas e abas da planilha FinOps",
                        "test_type": "Integration",
                        "priority": "Alta",
                        "preconditions": "Etapa business concluída.",
                        "steps": ["Abrir 02-business/viabilidade-custos.xlsx com openpyxl", "Verificar abas Custos, Planos e Projecao 12M"],
                        "expected_result": "Todas as fórmulas iniciam com '=' e não há valores negativos.",
                    },
                    {
                        "id": "TC-02",
                        "story_id": "US-03",
                        "title": "Validar OpenAPI 3.1 e SQL/DDL via linters determinísticos",
                        "test_type": "Unit",
                        "priority": "Alta",
                        "preconditions": "Etapa architect concluída.",
                        "steps": ["Executar openapi-linter e sql-ddl-linter sobre o payload gerado"],
                        "expected_result": "Ambos retornam passed=True e score >= 90.",
                    },
                    {
                        "id": "TC-03",
                        "story_id": "US-04",
                        "title": "Validar rejeição de Path Traversal nos endpoints de artefatos",
                        "test_type": "Security",
                        "priority": "Alta",
                        "preconditions": "Servidor FastAPI ativo.",
                        "steps": ["Requisitar GET /artifacts/content?path=../.env"],
                        "expected_result": "Resposta HTTP 400 com mensagem segura.",
                    },
                ],
                "lgpd_data_map": [
                    {
                        "data_element": "E-mail e Nome do Usuário (Beta/Cloud)",
                        "category": "Pessoal",
                        "purpose": "Autenticação, auditoria de aprovações nos Decision Gates e atribuição de cadeiras humanas",
                        "legal_basis": "Execução de contrato / Legítimo interesse",
                        "retention_period": "Enquanto conta ativa + 180 dias após encerramento",
                        "protection_controls": "Criptografia TLS, controle de acesso por workspace e exclusão sob demanda",
                    },
                    {
                        "data_element": "Documentos anexados no Context Hub (RFPs/Transcrições)",
                        "category": "Operacional",
                        "purpose": "Contexto restrito ao projeto específico do cliente",
                        "legal_basis": "Execução de contrato",
                        "retention_period": "Controlado pelo proprietário do projeto (exclusão imediata disponível)",
                        "protection_controls": "Armazenamento isolado por projeto e suporte a deploy 100% self-hosted",
                    },
                ],
                "compliance_checklist": [
                    "Política de Privacidade e Termos de Uso publicados antes da abertura para público externo (Onda 4)",
                    "Mecanismo de exclusão definitiva de projeto e seus anexos implementado",
                    "Logs de auditoria sem exposição de dados sensíveis ou API keys",
                ],
            }

        elapsed_ms = int((time.perf_counter() - start) * 1000)
        return LLMResponse(
            content=json.dumps(payload, ensure_ascii=False, indent=2),
            provider=self.provider_id,
            model="mock-v3",
            duration_ms=elapsed_ms,
            usage={"total_tokens": 920},
        )
