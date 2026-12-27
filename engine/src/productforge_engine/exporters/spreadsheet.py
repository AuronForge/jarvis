"""Deterministic Excel (.xlsx) and CSV generators with formulas, Gantt chart, and RACI matrix."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from ..models.artifacts import BacklogOutput, DiscoveryOutput, RiskItem, StrategyOutput
from ..models.project import DecisionLogEntry, ProjectState

_HEADER_FILL = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
_HEADER_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
_TITLE_FONT = Font(name="Calibri", size=14, bold=True, color="0F172A")
_ZEBRA_FILL = PatternFill(start_color="F8FAFC", end_color="F8FAFC", fill_type="solid")
_ACCENT_FILL = PatternFill(start_color="EFF6FF", end_color="EFF6FF", fill_type="solid")
_GANTT_FILL = PatternFill(start_color="4F46E5", end_color="4F46E5", fill_type="solid")
_THIN_BORDER = Border(
    left=Side(style="thin", color="CBD5E1"),
    right=Side(style="thin", color="CBD5E1"),
    top=Side(style="thin", color="CBD5E1"),
    bottom=Side(style="thin", color="CBD5E1"),
)

_PRIORITY_FILLS = {
    "must": PatternFill(start_color="FEE2E2", end_color="FEE2E2", fill_type="solid"),
    "alta": PatternFill(start_color="FEE2E2", end_color="FEE2E2", fill_type="solid"),
    "alto": PatternFill(start_color="FEE2E2", end_color="FEE2E2", fill_type="solid"),
    "should": PatternFill(start_color="FEF3C7", end_color="FEF3C7", fill_type="solid"),
    "media": PatternFill(start_color="FEF3C7", end_color="FEF3C7", fill_type="solid"),
    "média": PatternFill(start_color="FEF3C7", end_color="FEF3C7", fill_type="solid"),
    "medio": PatternFill(start_color="FEF3C7", end_color="FEF3C7", fill_type="solid"),
    "could": PatternFill(start_color="DCFCE7", end_color="DCFCE7", fill_type="solid"),
    "baixa": PatternFill(start_color="DCFCE7", end_color="DCFCE7", fill_type="solid"),
    "baixo": PatternFill(start_color="DCFCE7", end_color="DCFCE7", fill_type="solid"),
    "wont": PatternFill(start_color="E2E8F0", end_color="E2E8F0", fill_type="solid"),
    "r": PatternFill(start_color="DBEAFE", end_color="DBEAFE", fill_type="solid"),
    "a": PatternFill(start_color="FEE2E2", end_color="FEE2E2", fill_type="solid"),
    "c": PatternFill(start_color="FEF3C7", end_color="FEF3C7", fill_type="solid"),
    "i": PatternFill(start_color="E2E8F0", end_color="E2E8F0", fill_type="solid"),
}


def _style_table(ws, headers: list[str], rows: list[list[Any]], badge_cols: set[int] | None = None) -> None:
    badge_cols = badge_cols or set()
    ws.append(headers)
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = _HEADER_FILL
        cell.font = _HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = _THIN_BORDER
    ws.row_dimensions[1].height = 26

    for r_idx, row_vals in enumerate(rows, start=2):
        ws.append(row_vals)
        for c_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=r_idx, column=c_idx)
            cell.font = Font(name="Calibri", size=10, color="0F172A")
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            cell.border = _THIN_BORDER
            if r_idx % 2 == 1:
                cell.fill = _ZEBRA_FILL
            if c_idx in badge_cols and isinstance(cell.value, str):
                fill = _PRIORITY_FILLS.get(cell.value.strip().lower())
                if fill:
                    cell.fill = fill
                    cell.alignment = Alignment(horizontal="center", vertical="top", wrap_text=True)

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{max(len(rows) + 1, 1)}"

    for col_idx in range(1, len(headers) + 1):
        col_letter = get_column_letter(col_idx)
        max_len = len(str(headers[col_idx - 1]))
        for row_idx in range(2, len(rows) + 2):
            val = ws.cell(row=row_idx, column=col_idx).value
            if val is not None and not str(val).startswith("="):
                max_len = max(max_len, min(len(str(val)), 55))
        ws.column_dimensions[col_letter].width = max(10, min(max_len + 4, 52))


def _append_gantt_sheet(wb: Workbook, data: StrategyOutput) -> None:
    """Create a visual 12-week Cronograma / Gantt tab derived deterministically from milestones."""
    ws = wb.create_sheet("Cronograma Gantt")
    weeks = [f"S{i}" for i in range(1, 13)]
    headers = ["Fase", "Marco / Entregável", "Início (Sem)", "Duração (Sem)", *weeks]
    rows: list[list[Any]] = []
    span = max(2, 12 // max(len(data.milestones), 1))
    current_week = 1
    for m in data.milestones:
        end_week = min(12, current_week + span - 1)
        week_cells = ["█" if current_week <= w <= end_week else "" for w in range(1, 13)]
        rows.append([m.phase, m.name, current_week, end_week - current_week + 1, *week_cells])
        current_week = min(12, end_week + 1)

    _style_table(ws, headers, rows)
    for r_idx in range(2, len(rows) + 2):
        for c_idx in range(5, 17):
            cell = ws.cell(row=r_idx, column=c_idx)
            if cell.value == "█":
                cell.fill = _GANTT_FILL
                cell.font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
                cell.alignment = Alignment(horizontal="center", vertical="center")
            ws.column_dimensions[get_column_letter(c_idx)].width = 5.5


def _append_raci_sheet(wb: Workbook, state: ProjectState) -> None:
    """Create a color-coded Matriz RACI tab aligned with the project's Hybrid Squad."""
    ws = wb.create_sheet("Matriz RACI")
    headers = ["Cerimônia / Entregável", "Humano (Sponsor)", "PM", "PO", "Designer", "Architect", "QA", "AppSec", "PMO"]
    rows = [
        ["Discovery & Radar de Lacunas", "A", "R", "C", "C", "C", "I", "C", "I"],
        ["Roadmap, MoSCoW & Recorte MVP", "A", "R", "R", "C", "C", "I", "I", "C"],
        ["Backlog, Épicos & Stories BDD", "A", "C", "R", "C", "C", "C", "C", "I"],
        ["Arquitetura, OpenAPI & Diagramas", "A", "I", "C", "C", "R", "C", "C", "I"],
        ["Segurança (STRIDE/OWASP) & Pentest", "A", "I", "C", "I", "C", "C", "R", "I"],
        ["Cronograma Gantt, Riscos & Mudanças", "A", "C", "C", "I", "C", "I", "I", "R"],
        ["Publicação Minerva & Go-Live", "A", "C", "R", "C", "C", "C", "C", "R"],
    ]
    _style_table(ws, headers, rows, badge_cols={2, 3, 4, 5, 6, 7, 8, 9})


def _write_csv(path: Path, headers: list[str], rows: list[list[Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)


def export_risks_workbook(target_xlsx: Path, target_csv: Path, risks: list[RiskItem]) -> None:
    headers = ["ID", "Risco", "Categoria", "Probabilidade", "Impacto", "Mitigação"]
    rows = [[r.id, r.title, r.category, r.probability, r.impact, r.mitigation] for r in risks]

    wb = Workbook()
    ws = wb.active
    ws.title = "Matriz de Riscos"
    _style_table(ws, headers, rows, badge_cols={4, 5})
    target_xlsx.parent.mkdir(parents=True, exist_ok=True)
    wb.save(target_xlsx)
    _write_csv(target_csv, headers, rows)


def export_roadmap_workbook(target_xlsx: Path, data: StrategyOutput) -> None:
    wb = Workbook()

    ws_scope = wb.active
    ws_scope.title = "Priorizacao MoSCoW RICE"
    scope_headers = ["ID", "Funcionalidade", "MoSCoW", "Reach", "Impact", "Confidence", "Effort", "RICE Score", "Justificativa"]
    scope_rows: list[list[Any]] = []
    for idx, item in enumerate(data.scope_items, start=2):
        scope_rows.append(
            [
                item.id,
                item.feature,
                item.moscow,
                item.rice_reach,
                item.rice_impact,
                item.rice_confidence,
                item.rice_effort,
                f"=ROUND((D{idx}*E{idx}*F{idx})/MAX(G{idx},0.5),2)",
                item.rationale,
            ]
        )
    _style_table(ws_scope, scope_headers, scope_rows, badge_cols={3})

    ws_ms = wb.create_sheet("Fases e Marcos")
    ms_headers = ["Fase", "Marco", "Objetivo", "Público-Alvo", "Entregáveis", "Critérios de Saída"]
    ms_rows = [
        [
            m.phase,
            m.name,
            m.objective,
            m.target_audience,
            "\n".join(f"• {d}" for d in m.deliverables),
            "\n".join(f"• {c}" for c in m.exit_criteria),
        ]
        for m in data.milestones
    ]
    _style_table(ws_ms, ms_headers, ms_rows)

    _append_gantt_sheet(wb, data)

    target_xlsx.parent.mkdir(parents=True, exist_ok=True)
    wb.save(target_xlsx)


def export_backlog_workbooks(
    target_xlsx: Path,
    target_csv: Path,
    state: ProjectState,
    data: BacklogOutput,
    risks: list[RiskItem] | None = None,
) -> None:
    wb = Workbook()

    ws_sum = wb.active
    ws_sum.title = "Resumo"
    ws_sum["A1"] = f"{state.name} — Painel de Backlog"
    ws_sum["A1"].font = _TITLE_FONT
    summary_rows = [
        ["Indicador", "Valor"],
        ["Total de Épicos", '=COUNTA(Epicos!A2:A500)'],
        ["Total de User Stories", "=COUNTA('User Stories'!A2:A1000)"],
        ["Total de Story Points", "=SUM('User Stories'!I2:I1000)"],
        ["Stories Must Have", '=COUNTIF(\'User Stories\'!H2:H1000,"Must")'],
        ["Stories Should Have", '=COUNTIF(\'User Stories\'!H2:H1000,"Should")'],
        ["Stories Could Have", '=COUNTIF(\'User Stories\'!H2:H1000,"Could")'],
    ]
    for r_idx, row in enumerate(summary_rows, start=3):
        for c_idx, val in enumerate(row, start=1):
            cell = ws_sum.cell(row=r_idx, column=c_idx, value=val)
            cell.border = _THIN_BORDER
            if r_idx == 3:
                cell.fill = _HEADER_FILL
                cell.font = _HEADER_FONT
            else:
                cell.fill = _ACCENT_FILL if c_idx == 2 else _ZEBRA_FILL
                cell.font = Font(name="Calibri", size=11, bold=(c_idx == 2))
    ws_sum.column_dimensions["A"].width = 30
    ws_sum.column_dimensions["B"].width = 20

    ws_epics = wb.create_sheet("Epicos")
    epic_headers = ["ID", "Título", "Objetivo", "Prioridade", "Fase"]
    epic_rows = [[e.id, e.title, e.objective, e.priority, e.phase] for e in data.epics]
    _style_table(ws_epics, epic_headers, epic_rows, badge_cols={4})

    ws_stories = wb.create_sheet("User Stories")
    story_headers = [
        "ID",
        "Épico",
        "Título",
        "Como (Persona)",
        "Quero (Ação)",
        "Para que (Valor)",
        "Critérios de Aceite",
        "Prioridade",
        "Story Points",
        "Dependências",
        "Status",
    ]
    story_rows = [
        [
            s.id,
            s.epic_id,
            s.title,
            s.as_a,
            s.i_want,
            s.so_that,
            "\n".join(f"• {ac}" for ac in s.acceptance_criteria),
            s.priority,
            s.story_points,
            ", ".join(s.dependencies),
            s.status,
        ]
        for s in data.user_stories
    ]
    _style_table(ws_stories, story_headers, story_rows, badge_cols={8})

    if risks:
        ws_risks = wb.create_sheet("Matriz de Riscos")
        r_headers = ["ID", "Risco", "Categoria", "Probabilidade", "Impacto", "Mitigação"]
        r_rows = [[r.id, r.title, r.category, r.probability, r.impact, r.mitigation] for r in risks]
        _style_table(ws_risks, r_headers, r_rows, badge_cols={4, 5})

    _append_raci_sheet(wb, state)

    target_xlsx.parent.mkdir(parents=True, exist_ok=True)
    wb.save(target_xlsx)
    _write_csv(target_csv, story_headers, story_rows)


def export_master_management_workbook(
    target_xlsx: Path,
    state: ProjectState,
    discovery: DiscoveryOutput | None,
    strategy: StrategyOutput | None,
    backlog: BacklogOutput | None,
    decisions: list[DecisionLogEntry],
) -> None:
    wb = Workbook()
    ws_dash = wb.active
    ws_dash.title = "Visao Geral"
    ws_dash["A1"] = f"{state.name} — Pasta de Gestão Consolidada (Jarvis)"
    ws_dash["A1"].font = _TITLE_FONT
    ws_dash["A2"] = f"ID: {state.id} | Atualizado: {state.updated_at}"

    info_rows = [
        ["Artefato", "Status"],
        ["Discovery", state.stages["discovery"].status.value],
        ["Roadmap & MVP", state.stages["strategy"].status.value],
        ["Backlog & Stories", state.stages["backlog"].status.value],
        ["Tech Spec", state.stages["architect"].status.value],
        ["Decisões Registradas", len(decisions)],
        ["Agentes Ativos na Squad", len(state.squad.active_ai_seats())],
    ]
    for r_idx, row in enumerate(info_rows, start=4):
        for c_idx, val in enumerate(row, start=1):
            c = ws_dash.cell(row=r_idx, column=c_idx, value=val)
            c.border = _THIN_BORDER
            if r_idx == 4:
                c.fill = _HEADER_FILL
                c.font = _HEADER_FONT
    ws_dash.column_dimensions["A"].width = 28
    ws_dash.column_dimensions["B"].width = 26

    if strategy:
        ws_s = wb.create_sheet("Roadmap MoSCoW")
        headers = ["ID", "Funcionalidade", "MoSCoW", "Reach", "Impact", "Confidence", "Effort", "RICE Score", "Justificativa"]
        rows = [
            [
                it.id,
                it.feature,
                it.moscow,
                it.rice_reach,
                it.rice_impact,
                it.rice_confidence,
                it.rice_effort,
                f"=ROUND((D{i}*E{i}*F{i})/MAX(G{i},0.5),2)",
                it.rationale,
            ]
            for i, it in enumerate(strategy.scope_items, start=2)
        ]
        _style_table(ws_s, headers, rows, badge_cols={3})
        _append_gantt_sheet(wb, strategy)

    if backlog:
        ws_b = wb.create_sheet("Backlog Stories")
        b_headers = ["ID", "Épico", "Título", "Prioridade", "Story Points", "Dependências", "Status", "Critérios de Aceite"]
        b_rows = [
            [
                s.id,
                s.epic_id,
                s.title,
                s.priority,
                s.story_points,
                ", ".join(s.dependencies),
                s.status,
                "\n".join(f"• {ac}" for ac in s.acceptance_criteria),
            ]
            for s in backlog.user_stories
        ]
        _style_table(ws_b, b_headers, b_rows, badge_cols={4})

    if discovery and discovery.risks:
        ws_r = wb.create_sheet("Matriz de Riscos")
        r_headers = ["ID", "Risco", "Categoria", "Probabilidade", "Impacto", "Mitigação"]
        r_rows = [[r.id, r.title, r.category, r.probability, r.impact, r.mitigation] for r in discovery.risks]
        _style_table(ws_r, r_headers, r_rows, badge_cols={4, 5})

    _append_raci_sheet(wb, state)

    ws_d = wb.create_sheet("Decision Log")
    d_headers = ["ID", "Etapa", "Origem", "Título", "Decisão", "Justificativa", "Data"]
    d_rows = [[d.id, d.stage, d.source, d.title, d.decision, d.rationale, d.created_at[:19]] for d in decisions]
    _style_table(ws_d, d_headers, d_rows)

    target_xlsx.parent.mkdir(parents=True, exist_ok=True)
    wb.save(target_xlsx)
