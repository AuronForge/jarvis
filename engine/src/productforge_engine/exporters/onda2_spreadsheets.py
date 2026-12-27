"""Onda 2 deterministic Excel exporters: FinOps 12m, Tracking Plan, Pentest Checklist, QA Cases & LGPD ROPA."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Font

from ..models.artifacts import BusinessFinOpsOutput, SecurityQAOutput, TrackingEvent
from ..models.project import ProjectState
from .spreadsheet import (
    _ACCENT_FILL,
    _HEADER_FILL,
    _HEADER_FONT,
    _THIN_BORDER,
    _TITLE_FONT,
    _ZEBRA_FILL,
    _style_table,
)


def export_finops_workbook(target_xlsx: Path, state: ProjectState, data: BusinessFinOpsOutput) -> Path:
    wb = Workbook()

    # Sheet 1: Executive FinOps Summary with live Excel formulas
    ws_sum = wb.active
    ws_sum.title = "Resumo FinOps"
    ws_sum["A1"] = f"{state.name} — Viabilidade & FinOps"
    ws_sum["A1"].font = _TITLE_FONT
    rows = [
        ["Indicador Financeiro (BRL)", "Valor"],
        ["CapEx (Custos Únicos)", '=SUMIF(Custos!C2:C200,"unico",Custos!D2:D200)'],
        ["OpEx Mensal Recorrente", '=SUMIF(Custos!C2:C200,"mensal",Custos!D2:D200)'],
        ["MRR Projetado (Mês 6)", "=SUM(Planos!F2:F200)"],
        ["MRR Projetado (Mês 12)", "=SUM(Planos!G2:G200)"],
        ["Resultado Operacional Mensal (Mês 12)", "=B7-B5"],
        ["Receita Bruta Acumulada (12 Meses)", "=SUM('Projecao 12M'!B2:B13)"],
        ["Lucro Líquido Acumulado (Mês 12)", "='Projecao 12M'!E13"],
    ]
    for r_idx, row in enumerate(rows, start=3):
        for c_idx, val in enumerate(row, start=1):
            cell = ws_sum.cell(row=r_idx, column=c_idx, value=val)
            cell.border = _THIN_BORDER
            if r_idx == 3:
                cell.fill = _HEADER_FILL
                cell.font = _HEADER_FONT
            else:
                cell.fill = _ACCENT_FILL if c_idx == 2 else _ZEBRA_FILL
                cell.font = Font(name="Calibri", size=11, bold=(c_idx == 2))
                if c_idx == 2:
                    cell.number_format = 'R$ #,##0.00'
    ws_sum.column_dimensions["A"].width = 38
    ws_sum.column_dimensions["B"].width = 22

    # Sheet 2: Pricing Tiers & MRR formulas
    ws_tiers = wb.create_sheet("Planos")
    t_headers = ["Plano", "Segmento", "Ticket Mensal (BRL)", "Clientes M6", "Clientes M12", "MRR M6 (BRL)", "MRR M12 (BRL)", "Recursos-Chave"]
    t_rows = [
        [
            t.name,
            t.target_segment,
            t.monthly_price_brl,
            t.expected_customers_m6,
            t.expected_customers_m12,
            f"=C{i}*D{i}",
            f"=C{i}*E{i}",
            "\n".join(f"• {f}" for f in t.key_features),
        ]
        for i, t in enumerate(data.pricing_tiers, start=2)
    ]
    _style_table(ws_tiers, t_headers, t_rows)

    # Sheet 3: Cost items
    ws_costs = wb.create_sheet("Custos")
    c_headers = ["Categoria", "Item", "Recorrência", "Valor (BRL)", "Observações"]
    c_rows = [[c.category, c.item, c.recurrence.lower(), c.amount_brl, c.notes] for c in data.cost_items]
    _style_table(ws_costs, c_headers, c_rows)

    # Sheet 4: 12-Month Cashflow Projection (live Excel formulas!)
    ws_proj = wb.create_sheet("Projecao 12M")
    p_headers = ["Mês", "Receita Projetada (BRL)", "Custos (BRL)", "Resultado Mensal (BRL)", "Saldo Acumulado (BRL)"]
    p_rows: list[list[Any]] = []
    for month in range(1, 13):
        r = month + 1
        # Linear ramp from 10% of M6 in M1 -> M6 -> M12
        if month <= 6:
            rev_formula = f"=ROUND(('Resumo FinOps'!$B$6)*({month}/6),2)"
        else:
            rev_formula = f"=ROUND(('Resumo FinOps'!$B$6)+(('Resumo FinOps'!$B$7-'Resumo FinOps'!$B$6)*({month - 6}/6)),2)"
        cost_formula = "='Resumo FinOps'!$B$4+'Resumo FinOps'!$B$5" if month == 1 else "='Resumo FinOps'!$B$5"
        net_formula = f"=B{r}-C{r}"
        acc_formula = f"=D{r}" if month == 1 else f"=E{r - 1}+D{r}"
        p_rows.append([f"Mês {month:02d}", rev_formula, cost_formula, net_formula, acc_formula])
    _style_table(ws_proj, p_headers, p_rows)

    target_xlsx.parent.mkdir(parents=True, exist_ok=True)
    wb.save(target_xlsx)
    return target_xlsx


def export_tracking_plan_workbook(target_xlsx: Path, events: list[TrackingEvent]) -> Path | None:
    if not events:
        return None
    wb = Workbook()
    ws = wb.active
    ws.title = "Tracking Plan"
    headers = ["Evento", "Disparo (Trigger)", "Propriedades", "KPI Vinculado"]
    rows = [[e.event_name, e.trigger, ", ".join(e.properties), e.kpi_linked] for e in events]
    _style_table(ws, headers, rows)
    target_xlsx.parent.mkdir(parents=True, exist_ok=True)
    wb.save(target_xlsx)
    return target_xlsx


def export_security_qa_workbooks(
    out_dir: Path,
    data: SecurityQAOutput,
) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []

    # 1. Pentest Checklist Workbook
    wb_pt = Workbook()
    ws_pt = wb_pt.active
    ws_pt.title = "Plano de Pentest"
    pt_headers = [
        "ID",
        "Cenário Ofensivo",
        "Alvo",
        "OWASP",
        "Severidade",
        "Pré-condições",
        "Passos de Teste",
        "Defesa Esperada",
        "Critério de Aprovação",
        "Status",
    ]
    pt_rows = [
        [
            p.id,
            p.title,
            p.target,
            p.owasp_category,
            p.severity,
            p.preconditions,
            "\n".join(f"• {s}" for s in p.test_steps),
            p.expected_defense,
            p.pass_criteria,
            "Pendente",
        ]
        for p in data.pentest_scenarios
    ]
    _style_table(ws_pt, pt_headers, pt_rows, badge_cols={5})

    ws_thr = wb_pt.create_sheet("Threat Model STRIDE")
    thr_headers = ["ID", "STRIDE", "OWASP", "Ativo", "Vetor de Ataque", "Severidade", "Mitigação"]
    thr_rows = [
        [t.id, t.stride_category, t.owasp_ref, t.asset, t.attack_vector, t.severity, t.mitigation]
        for t in data.threats
    ]
    _style_table(ws_thr, thr_headers, thr_rows, badge_cols={6})

    pt_path = out_dir / "pentest-checklist.xlsx"
    wb_pt.save(pt_path)
    paths.append(pt_path)

    # 2. QA Test Cases Workbook
    wb_qa = Workbook()
    ws_qa = wb_qa.active
    ws_qa.title = "Casos de Teste QA"
    qa_headers = ["ID", "User Story", "Título", "Tipo", "Prioridade", "Pré-condições", "Passos", "Resultado Esperado", "Status"]
    qa_rows = [
        [
            q.id,
            q.story_id,
            q.title,
            q.test_type,
            q.priority,
            q.preconditions,
            "\n".join(f"• {s}" for s in q.steps),
            q.expected_result,
            "Pendente",
        ]
        for q in data.qa_test_cases
    ]
    _style_table(ws_qa, qa_headers, qa_rows, badge_cols={5})
    qa_path = out_dir / "qa-test-cases.xlsx"
    wb_qa.save(qa_path)
    paths.append(qa_path)

    # 3. LGPD ROPA Workbook (when mapped)
    if data.lgpd_data_map:
        wb_lgpd = Workbook()
        ws_lgpd = wb_lgpd.active
        ws_lgpd.title = "Mapa Dados LGPD"
        lg_headers = ["Dado / Elemento", "Categoria", "Finalidade", "Base Legal", "Retenção", "Controles de Proteção"]
        lg_rows = [
            [i.data_element, i.category, i.purpose, i.legal_basis, i.retention_period, i.protection_controls]
            for i in data.lgpd_data_map
        ]
        _style_table(ws_lgpd, lg_headers, lg_rows)
        lgpd_path = out_dir / "mapa-dados-lgpd.xlsx"
        wb_lgpd.save(lgpd_path)
        paths.append(lgpd_path)

    return paths
