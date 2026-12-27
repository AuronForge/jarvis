"""Master exporter orchestrating all 8 Onda 2 stages: MD, PDF, DOCX, XLSX, OpenAPI, SQL, JSON Schemas, HTML Prototypes & ZIP."""

from __future__ import annotations

import zipfile
from pathlib import Path
from typing import Any

from ..models.artifacts import (
    BacklogOutput,
    BusinessFinOpsOutput,
    DiscoveryOutput,
    MermaidDiagram,
    SecurityQAOutput,
    StrategyOutput,
    TechSpecOutput,
    UXPrototypeOutput,
)
from ..models.project import ProjectState, StageName
from .contracts import (
    export_html_prototypes,
    export_json_schemas,
    export_openapi_yaml,
    export_schema_sql,
)
from .diagrams import export_mermaid_file, export_sequence_diagram_file
from .docx_export import export_markdown_to_docx
from .markdown import (
    render_adrs_md,
    render_backlog_md,
    render_business_md,
    render_decision_log_md,
    render_discovery_md,
    render_security_qa_md,
    render_strategy_md,
    render_tech_spec_md,
    render_ux_md,
)
from .onda2_spreadsheets import (
    export_finops_workbook,
    export_security_qa_workbooks,
    export_tracking_plan_workbook,
)
from .pdf_export import export_markdown_to_pdf
from .spreadsheet import (
    export_backlog_workbooks,
    export_master_management_workbook,
    export_risks_workbook,
    export_roadmap_workbook,
)


def _rel(project_dir: Path, file_path: Path) -> str:
    return file_path.resolve().relative_to(project_dir.resolve()).as_posix()


def export_stage_artifacts(
    project_dir: Path,
    state: ProjectState,
    stage: StageName,
    payload: dict[str, Any],
) -> list[str]:
    generated: list[Path] = []

    if stage == StageName.DISCOVERY:
        data = DiscoveryOutput.model_validate(payload)
        out_dir = project_dir / "01-discovery"
        out_dir.mkdir(parents=True, exist_ok=True)
        md_text = render_discovery_md(state, data)
        md_path = out_dir / "discovery.md"
        md_path.write_text(md_text, encoding="utf-8")
        generated.append(md_path)
        generated.append(export_markdown_to_pdf(md_text, out_dir / "discovery.pdf", f"{state.name} - Discovery"))
        generated.append(export_markdown_to_docx(md_text, out_dir / "discovery.docx", f"{state.name} - Discovery"))
        xlsx_path = out_dir / "riscos.xlsx"
        csv_path = out_dir / "riscos.csv"
        export_risks_workbook(xlsx_path, csv_path, data.risks)
        generated.extend([xlsx_path, csv_path])

    elif stage == StageName.BUSINESS:
        data = BusinessFinOpsOutput.model_validate(payload)
        out_dir = project_dir / "02-business"
        out_dir.mkdir(parents=True, exist_ok=True)
        md_text = render_business_md(state, data)
        md_path = out_dir / "lean-canvas-finops.md"
        md_path.write_text(md_text, encoding="utf-8")
        generated.append(md_path)
        generated.append(export_markdown_to_pdf(md_text, out_dir / "lean-canvas-finops.pdf", f"{state.name} - Negocio e FinOps"))
        generated.append(export_markdown_to_docx(md_text, out_dir / "lean-canvas-finops.docx", f"{state.name} - Negocio e FinOps"))
        generated.append(export_finops_workbook(out_dir / "viabilidade-custos.xlsx", state, data))

    elif stage == StageName.STRATEGY:
        data = StrategyOutput.model_validate(payload)
        out_dir = project_dir / "03-roadmap-mvp"
        out_dir.mkdir(parents=True, exist_ok=True)
        md_text = render_strategy_md(state, data)
        md_path = out_dir / "roadmap-mvp.md"
        md_path.write_text(md_text, encoding="utf-8")
        generated.append(md_path)
        generated.append(export_markdown_to_pdf(md_text, out_dir / "roadmap-mvp.pdf", f"{state.name} - Roadmap e MVP"))
        generated.append(export_markdown_to_docx(md_text, out_dir / "roadmap-mvp.docx", f"{state.name} - Roadmap e MVP"))
        xlsx_path = out_dir / "roadmap.xlsx"
        export_roadmap_workbook(xlsx_path, data)
        generated.append(xlsx_path)
        generated.append(
            export_mermaid_file(
                out_dir,
                MermaidDiagram(filename="roadmap.mmd", title="Roadmap", code=data.roadmap_mermaid),
            )
        )

    elif stage == StageName.UX:
        data = UXPrototypeOutput.model_validate(payload)
        out_dir = project_dir / "04-ux"
        out_dir.mkdir(parents=True, exist_ok=True)
        md_text = render_ux_md(state, data)
        md_path = out_dir / "ux-jornadas.md"
        md_path.write_text(md_text, encoding="utf-8")
        generated.append(md_path)
        generated.append(export_markdown_to_pdf(md_text, out_dir / "ux-jornadas.pdf", f"{state.name} - UX e Prototipos"))
        generated.append(export_markdown_to_docx(md_text, out_dir / "ux-jornadas.docx", f"{state.name} - UX e Prototipos"))
        generated.append(
            export_mermaid_file(
                out_dir,
                MermaidDiagram(filename="mapa-telas.mmd", title="Mapa de Telas", code=data.screen_flow_mermaid),
            )
        )
        generated.extend(export_html_prototypes(out_dir / "prototypes", data.prototypes))

    elif stage == StageName.BACKLOG:
        data = BacklogOutput.model_validate(payload)
        out_dir = project_dir / "05-backlog"
        out_dir.mkdir(parents=True, exist_ok=True)
        md_text = render_backlog_md(state, data)
        md_path = out_dir / "backlog.md"
        md_path.write_text(md_text, encoding="utf-8")
        generated.append(md_path)
        generated.append(export_markdown_to_pdf(md_text, out_dir / "backlog.pdf", f"{state.name} - Backlog"))
        generated.append(export_markdown_to_docx(md_text, out_dir / "backlog.docx", f"{state.name} - Backlog"))

        disc_raw = state.stages["discovery"].approved_output or state.stages["discovery"].draft_output
        risks = DiscoveryOutput.model_validate(disc_raw).risks if disc_raw else None
        xlsx_path = out_dir / "backlog.xlsx"
        csv_path = out_dir / "backlog.csv"
        export_backlog_workbooks(xlsx_path, csv_path, state, data, risks=risks)
        generated.extend([xlsx_path, csv_path])

    elif stage == StageName.ARCHITECT:
        data = TechSpecOutput.model_validate(payload)
        out_dir = project_dir / "06-tech-spec"
        diag_dir = out_dir / "diagrams"
        diag_dir.mkdir(parents=True, exist_ok=True)

        spec_md = render_tech_spec_md(state, data)
        spec_path = out_dir / "tech-spec.md"
        spec_path.write_text(spec_md, encoding="utf-8")
        generated.append(spec_path)
        generated.append(export_markdown_to_pdf(spec_md, out_dir / "tech-spec.pdf", f"{state.name} - Tech Spec"))
        generated.append(export_markdown_to_docx(spec_md, out_dir / "tech-spec.docx", f"{state.name} - Tech Spec"))

        adrs_md = render_adrs_md(state, data)
        adrs_path = out_dir / "adrs.md"
        adrs_path.write_text(adrs_md, encoding="utf-8")
        generated.append(adrs_path)

        openapi_path = export_openapi_yaml(out_dir, data.openapi_yaml)
        if openapi_path:
            generated.append(openapi_path)
        sql_path = export_schema_sql(out_dir, data.schema_sql)
        if sql_path:
            generated.append(sql_path)
        generated.extend(export_json_schemas(out_dir / "json-schemas", data.data_entities))

        tp = export_tracking_plan_workbook(out_dir / "tracking-plan.xlsx", data.tracking_events)
        if tp:
            generated.append(tp)

        for mmd in data.mermaid_diagrams:
            generated.append(export_mermaid_file(diag_dir, mmd))
        for sd in data.sequence_diagrams:
            generated.append(export_sequence_diagram_file(diag_dir, sd))

    elif stage == StageName.SECURITY_QA:
        data = SecurityQAOutput.model_validate(payload)
        out_dir = project_dir / "07-security-qa"
        out_dir.mkdir(parents=True, exist_ok=True)
        md_text = render_security_qa_md(state, data)
        md_path = out_dir / "security-pentest-qa.md"
        md_path.write_text(md_text, encoding="utf-8")
        generated.append(md_path)
        generated.append(export_markdown_to_pdf(md_text, out_dir / "security-pentest-qa.pdf", f"{state.name} - Seguranca e QA"))
        generated.append(export_markdown_to_docx(md_text, out_dir / "security-pentest-qa.docx", f"{state.name} - Seguranca e QA"))
        generated.extend(export_security_qa_workbooks(out_dir, data))

    return [_rel(project_dir, p) for p in generated]


def export_project_bundle(project_dir: Path, state: ProjectState) -> list[str]:
    out_dir = project_dir / "08-export"
    out_dir.mkdir(parents=True, exist_ok=True)

    for stage in (
        StageName.DISCOVERY,
        StageName.BUSINESS,
        StageName.STRATEGY,
        StageName.UX,
        StageName.BACKLOG,
        StageName.ARCHITECT,
        StageName.SECURITY_QA,
    ):
        rec = state.stages.get(stage.value)
        if not rec:
            continue
        payload = rec.approved_output or rec.draft_output
        if payload:
            export_stage_artifacts(project_dir, state, stage, payload)

    generated: list[Path] = []
    dlog_md = render_decision_log_md(state, state.decision_log)
    dlog_md_path = out_dir / "decision-log.md"
    dlog_md_path.write_text(dlog_md, encoding="utf-8")
    generated.append(dlog_md_path)
    generated.append(export_markdown_to_pdf(dlog_md, out_dir / "decision-log.pdf", f"{state.name} - Decision Log"))
    generated.append(export_markdown_to_docx(dlog_md, out_dir / "decision-log.docx", f"{state.name} - Decision Log"))

    disc_raw = state.stages["discovery"].approved_output or state.stages["discovery"].draft_output
    strat_raw = state.stages["strategy"].approved_output or state.stages["strategy"].draft_output
    back_raw = state.stages["backlog"].approved_output or state.stages["backlog"].draft_output

    master_xlsx = out_dir / "gestao-completa.xlsx"
    export_master_management_workbook(
        target_xlsx=master_xlsx,
        state=state,
        discovery=DiscoveryOutput.model_validate(disc_raw) if disc_raw else None,
        strategy=StrategyOutput.model_validate(strat_raw) if strat_raw else None,
        backlog=BacklogOutput.model_validate(back_raw) if back_raw else None,
        decisions=state.decision_log,
    )
    generated.append(master_xlsx)

    zip_path = out_dir / f"{state.id}-pacote-completo.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for file_path in sorted(project_dir.rglob("*")):
            if not file_path.is_file():
                continue
            rel = file_path.relative_to(project_dir).as_posix()
            if rel.startswith(".productforge/") or file_path.resolve() == zip_path.resolve():
                continue
            zf.write(file_path, arcname=rel)
    generated.append(zip_path)

    return [_rel(project_dir, p) for p in generated]
