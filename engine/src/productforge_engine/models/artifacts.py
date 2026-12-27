"""Structured Pydantic schemas for every Jarvis Squad ceremony (Onda 1 + Onda 2)."""

from __future__ import annotations

from pydantic import BaseModel, Field


class ClarificationQuestion(BaseModel):
    id: str = Field(description="Short ID like Q1, Q2")
    question: str
    why_it_matters: str
    dimension: str = "general"
    suggested_options: list[str] = Field(default_factory=list)


class ClarificationOutput(BaseModel):
    stage: str
    needs_clarification: bool = True
    summary: str
    questions: list[ClarificationQuestion] = Field(default_factory=list)


class RadarDimension(BaseModel):
    key: str
    label: str
    score: int = Field(ge=0, le=100)
    gap_summary: str


class DiscoveryRadarOutput(BaseModel):
    round_number: int = 1
    overall_readiness: int = Field(ge=0, le=100)
    ready_to_close: bool = False
    summary: str
    dimensions: list[RadarDimension]
    questions: list[ClarificationQuestion] = Field(default_factory=list)


class CrossReviewFeedback(BaseModel):
    role_id: str
    role_name: str
    verdict: str = "Aprovar com ressalvas"
    score: int = Field(default=80, ge=0, le=100)
    strengths: list[str] = Field(default_factory=list)
    critical_gaps: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)


class SpecialistPerspective(BaseModel):
    role_id: str
    role_name: str
    analysis: str
    key_recommendations: list[str] = Field(default_factory=list)


class WarRoomResponse(BaseModel):
    question: str
    roles_summoned: list[str]
    perspectives: list[SpecialistPerspective]
    synthesis: str
    recommended_decision_title: str
    recommended_decision_summary: str


class SectionRefineOutput(BaseModel):
    replacement_markdown: str
    change_summary: str


class Persona(BaseModel):
    name: str
    role: str
    goals: list[str]
    pain_points: list[str]
    adoption_phase: str = "MVP"


class Hypothesis(BaseModel):
    id: str
    statement: str
    validation_method: str
    success_metric: str


class RiskItem(BaseModel):
    id: str
    title: str
    category: str = "Produto"
    probability: str = "Media"
    impact: str = "Alto"
    mitigation: str


class DiscoveryOutput(BaseModel):
    executive_summary: str
    problem_statement: str
    product_vision: str
    value_proposition: list[str]
    personas: list[Persona]
    product_principles: list[str]
    hypotheses: list[Hypothesis]
    risks: list[RiskItem]
    open_assumptions: list[str] = Field(default_factory=list)
    recommended_decisions: list[str] = Field(default_factory=list)


# --- Onda 2: Business & FinOps ---
class PricingTier(BaseModel):
    name: str
    target_segment: str
    monthly_price_brl: float
    key_features: list[str]
    expected_customers_m6: int = 10
    expected_customers_m12: int = 30


class CostItem(BaseModel):
    category: str  # Infra | IA/Tokens | Ferramentas | Equipe/Dev | Marketing
    item: str
    recurrence: str = "mensal"  # unico | mensal
    amount_brl: float
    notes: str = ""


class BusinessFinOpsOutput(BaseModel):
    executive_summary: str
    lean_canvas: dict[str, list[str]]  # Problema, Solucao, Proposta de Valor, Canais, Segmentos, Custos, Receita, Metricas, Vantagem
    monetization_model: str
    pricing_tiers: list[PricingTier]
    cost_items: list[CostItem]
    unit_economics_notes: list[str] = Field(default_factory=list)
    gtm_summary: str = ""
    gtm_channels: list[str] = Field(default_factory=list)


class ScopeItem(BaseModel):
    id: str
    feature: str
    moscow: str
    rice_reach: int = 5
    rice_impact: int = 3
    rice_confidence: float = 0.8
    rice_effort: float = 2.0
    rationale: str


class Milestone(BaseModel):
    phase: str
    name: str
    objective: str
    target_audience: str
    deliverables: list[str]
    exit_criteria: list[str]


class StrategyOutput(BaseModel):
    strategy_summary: str
    mvp_goal: str
    milestones: list[Milestone]
    scope_items: list[ScopeItem]
    out_of_scope: list[str]
    success_kpis: list[str]
    roadmap_mermaid: str


# --- Onda 2: UX & Interactive HTML Prototypes ---
class UserJourney(BaseModel):
    id: str
    persona: str
    goal: str
    steps: list[str]
    friction_points: list[str]
    success_state: str


class ScreenSpec(BaseModel):
    id: str
    name: str
    route: str
    purpose: str
    key_components: list[str]
    primary_actions: list[str]
    empty_or_error_states: list[str] = Field(default_factory=list)


class InteractivePrototype(BaseModel):
    filename: str
    title: str
    description: str
    html_code: str = Field(description="Self-contained interactive HTML5 + CSS/Tailwind prototype with data-minerva-section attributes")


class UXPrototypeOutput(BaseModel):
    ux_summary: str
    design_principles: list[str]
    user_journeys: list[UserJourney]
    screens: list[ScreenSpec]
    screen_flow_mermaid: str
    prototypes: list[InteractivePrototype]


class Epic(BaseModel):
    id: str
    title: str
    objective: str
    priority: str = "Alta"
    phase: str = "MVP 1"


class UserStory(BaseModel):
    id: str
    epic_id: str
    title: str
    as_a: str
    i_want: str
    so_that: str
    acceptance_criteria: list[str]
    priority: str = "Must"
    story_points: int = 3
    dependencies: list[str] = Field(default_factory=list)
    status: str = "Backlog"


class BacklogOutput(BaseModel):
    backlog_summary: str
    epics: list[Epic]
    user_stories: list[UserStory]
    delivery_sequence_notes: list[str] = Field(default_factory=list)


class TechComponent(BaseModel):
    name: str
    layer: str
    technology: str
    responsibility: str
    scaling_notes: str = ""


class DataEntity(BaseModel):
    name: str
    description: str
    key_fields: list[str]
    relationships: list[str] = Field(default_factory=list)


class ADREntry(BaseModel):
    id: str
    title: str
    status: str = "Proposta"
    context: str
    decision: str
    consequences: list[str]


class MermaidDiagram(BaseModel):
    filename: str
    title: str
    diagram_type: str = "flowchart"
    code: str


class SequenceDiagramSpec(BaseModel):
    filename: str
    title: str
    description: str
    sequencediagram_org_syntax: str


class TrackingEvent(BaseModel):
    event_name: str
    trigger: str
    properties: list[str]
    kpi_linked: str


class TechSpecOutput(BaseModel):
    architecture_summary: str
    recommended_stack: dict[str, str]
    components: list[TechComponent]
    data_entities: list[DataEntity]
    api_contracts: list[str]
    security_and_nfrs: list[str]
    adrs: list[ADREntry]
    mermaid_diagrams: list[MermaidDiagram]
    sequence_diagrams: list[SequenceDiagramSpec]
    implementation_blueprint: list[str]
    # Onda 2 executable engineering contracts & specialist specs
    openapi_yaml: str = ""
    schema_sql: str = ""
    frontend_architecture: list[str] = Field(default_factory=list)
    devops_cicd_plan: list[str] = Field(default_factory=list)
    tracking_events: list[TrackingEvent] = Field(default_factory=list)
    mobile_notes: list[str] = Field(default_factory=list)


# --- Onda 2: Security (STRIDE/OWASP + Pentest), QA & LGPD ---
class ThreatItem(BaseModel):
    id: str
    stride_category: str  # Spoofing | Tampering | Repudiation | Information Disclosure | Denial of Service | Elevation of Privilege
    owasp_ref: str
    asset: str
    attack_vector: str
    severity: str = "Alta"  # Critica | Alta | Media | Baixa
    mitigation: str


class PentestScenario(BaseModel):
    id: str
    title: str
    target: str
    owasp_category: str
    severity: str = "Alta"
    preconditions: str
    test_steps: list[str]
    expected_defense: str
    pass_criteria: str


class QATestCase(BaseModel):
    id: str
    story_id: str
    title: str
    test_type: str = "E2E"  # Unit | Integration | E2E | Security | Performance
    priority: str = "Alta"
    preconditions: str
    steps: list[str]
    expected_result: str


class LGPDDataItem(BaseModel):
    data_element: str
    category: str  # Pessoal | Sensivel | Operacional
    purpose: str
    legal_basis: str
    retention_period: str
    protection_controls: str


class SecurityQAOutput(BaseModel):
    executive_summary: str
    attack_surface: list[str]
    threats: list[ThreatItem]
    pentest_scope: str
    pentest_scenarios: list[PentestScenario]
    security_stories: list[UserStory]
    qa_strategy: str
    qa_test_cases: list[QATestCase]
    lgpd_data_map: list[LGPDDataItem] = Field(default_factory=list)
    compliance_checklist: list[str] = Field(default_factory=list)


class AdvisorOption(BaseModel):
    name: str
    summary: str
    pros: list[str]
    cons: list[str]
    effort: str = "Medio"


class AdvisorOutput(BaseModel):
    question: str
    direct_answer: str
    options: list[AdvisorOption] = Field(default_factory=list)
    recommendation: str
    suggested_decision_title: str
    suggested_decision_summary: str
    risks_to_watch: list[str] = Field(default_factory=list)
