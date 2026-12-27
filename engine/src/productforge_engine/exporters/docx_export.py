"""Deterministic Microsoft Word (.docx) exporter for Jarvis Markdown artifacts."""

from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.shared import Pt, RGBColor


def _strip_md(text: str) -> str:
    text = re.sub(r"\*\*(.*?)\*\*", r"\1", text)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = re.sub(r"\*(.*?)\*", r"\1", text)
    return text.strip()


def export_markdown_to_docx(markdown_text: str, output_docx: Path, title: str = "Documento") -> Path:
    """Convert structured Markdown into a cleanly styled Word (.docx) document."""
    doc = Document()

    header = doc.sections[0].header
    hp = header.paragraphs[0]
    hp.text = f"Jarvis · Time de Criação Híbrido | {title}"
    if hp.runs:
        hp.runs[0].font.size = Pt(8)
        hp.runs[0].font.color.rgb = RGBColor(0, 107, 149)  # Jarvis Petrol Action (#006B95)

    lines = markdown_text.splitlines()
    idx = 0
    in_code = False
    code_buf: list[str] = []

    while idx < len(lines):
        raw = lines[idx].rstrip()
        idx += 1

        if raw.strip().startswith("```"):
            if in_code:
                p = doc.add_paragraph()
                run = p.add_run("\n".join(code_buf))
                run.font.name = "Consolas"
                run.font.size = Pt(8.5)
                code_buf = []
                in_code = False
            else:
                in_code = True
            continue

        if in_code:
            code_buf.append(raw)
            continue

        if not raw.strip():
            continue

        # Markdown table block
        if raw.startswith("|") and raw.endswith("|"):
            table_rows = [raw]
            while idx < len(lines) and lines[idx].strip().startswith("|") and lines[idx].strip().endswith("|"):
                table_rows.append(lines[idx].strip())
                idx += 1
            parsed_rows = []
            for tr in table_rows:
                if re.match(r"^\|\s*:?---", tr):
                    continue
                parsed_rows.append([_strip_md(c) for c in tr.strip("|").split("|")])
            if parsed_rows:
                cols = max(len(r) for r in parsed_rows)
                tbl = doc.add_table(rows=len(parsed_rows), cols=cols)
                tbl.style = "Table Grid"
                for r_i, row_vals in enumerate(parsed_rows):
                    for c_i, val in enumerate(row_vals):
                        cell = tbl.cell(r_i, c_i)
                        cell.text = val
                        if r_i == 0 and cell.paragraphs and cell.paragraphs[0].runs:
                            cell.paragraphs[0].runs[0].bold = True
            continue

        if raw.startswith("# "):
            doc.add_heading(_strip_md(raw[2:]), level=1)
        elif raw.startswith("## "):
            doc.add_heading(_strip_md(raw[3:]), level=2)
        elif raw.startswith("### "):
            doc.add_heading(_strip_md(raw[4:]), level=3)
        elif raw.startswith("- [ ] ") or raw.startswith("- [x] "):
            doc.add_paragraph(_strip_md(raw[6:]), style="List Bullet")
        elif raw.startswith("- ") or raw.startswith("* "):
            doc.add_paragraph(_strip_md(raw[2:]), style="List Bullet")
        elif raw.startswith("> "):
            p = doc.add_paragraph()
            run = p.add_run(_strip_md(raw[2:]))
            run.italic = True
            run.font.color.rgb = RGBColor(51, 65, 85)
        else:
            doc.add_paragraph(_strip_md(raw))

    output_docx.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output_docx))
    return output_docx
