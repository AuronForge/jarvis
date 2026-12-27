"""Zero-native-dependency PDF generator (fpdf2) for Markdown artifacts on Windows/Linux/macOS."""

from __future__ import annotations

import re
from pathlib import Path

from fpdf import FPDF


def _latin1_safe(text: str) -> str:
    """Normalize Unicode punctuation to clean Latin-1 characters for built-in PDF fonts."""
    replacements = {
        "—": "-",
        "–": "-",
        "•": "*",
        "“": '"',
        "”": '"',
        "‘": "'",
        "’": "'",
        "→": "->",
        "←": "<-",
        "≥": ">=",
        "≤": "<=",
        "…": "...",
        "\u00a0": " ",
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)
    return text.encode("latin-1", errors="replace").decode("latin-1")


class _ExecutivePDF(FPDF):
    def __init__(self, doc_title: str) -> None:
        super().__init__()
        self.doc_title = _latin1_safe(doc_title)
        self.set_auto_page_break(auto=True, margin=16)

    def header(self) -> None:
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(100, 116, 139)
        self.cell(0, 6, f"ProductForge | {self.doc_title}", align="R", new_x="LMARGIN", new_y="NEXT")
        self.ln(2)

    def footer(self) -> None:
        self.set_y(-12)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(100, 116, 139)
        self.cell(0, 8, f"Pagina {self.page_no()}", align="C")


def export_markdown_to_pdf(markdown_text: str, output_pdf: Path, title: str = "Documento") -> Path:
    """Render structured Markdown cleanly into a styled executive PDF."""
    pdf = _ExecutivePDF(title)
    pdf.add_page()

    in_code_block = False
    for raw_line in markdown_text.splitlines():
        line = raw_line.rstrip()

        if line.strip().startswith("```"):
            in_code_block = not in_code_block
            pdf.ln(2)
            continue

        if in_code_block:
            pdf.set_font("Courier", "", 8)
            pdf.set_text_color(30, 41, 59)
            pdf.set_fill_color(241, 245, 249)
            pdf.multi_cell(0, 4.5, _latin1_safe(line or " "), fill=True, new_x="LMARGIN", new_y="NEXT")
            continue

        if not line.strip():
            pdf.ln(3)
            continue

        if line.startswith("# "):
            pdf.set_font("Helvetica", "B", 16)
            pdf.set_text_color(15, 23, 42)
            pdf.multi_cell(0, 8, _latin1_safe(line[2:].strip()), new_x="LMARGIN", new_y="NEXT")
            pdf.ln(2)
        elif line.startswith("## "):
            pdf.ln(2)
            pdf.set_font("Helvetica", "B", 13)
            pdf.set_text_color(30, 58, 138)
            pdf.multi_cell(0, 7, _latin1_safe(line[3:].strip()), new_x="LMARGIN", new_y="NEXT")
            pdf.ln(1)
        elif line.startswith("### "):
            pdf.ln(1)
            pdf.set_font("Helvetica", "B", 11)
            pdf.set_text_color(51, 65, 85)
            pdf.multi_cell(0, 6, _latin1_safe(line[4:].strip()), new_x="LMARGIN", new_y="NEXT")
        elif line.startswith("> "):
            pdf.set_font("Helvetica", "I", 10)
            pdf.set_text_color(51, 65, 85)
            pdf.set_fill_color(239, 246, 255)
            clean = re.sub(r"\*\*(.*?)\*\*", r"\1", line[2:].strip())
            pdf.multi_cell(0, 5.5, _latin1_safe(clean), fill=True, new_x="LMARGIN", new_y="NEXT")
        elif re.match(r"^\|\s*:?---", line):
            continue
        elif line.startswith("|") and line.endswith("|"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            clean_row = " | ".join(re.sub(r"\*\*(.*?)\*\*", r"\1", c) for c in cells)
            pdf.set_font("Helvetica", "", 8.5)
            pdf.set_text_color(30, 41, 59)
            pdf.multi_cell(0, 4.8, _latin1_safe(clean_row), new_x="LMARGIN", new_y="NEXT")
        else:
            clean = re.sub(r"\*\*(.*?)\*\*", r"\1", line)
            clean = re.sub(r"`([^`]+)`", r"\1", clean)
            pdf.set_font("Helvetica", "", 10)
            pdf.set_text_color(15, 23, 42)
            pdf.multi_cell(0, 5.5, _latin1_safe(clean), new_x="LMARGIN", new_y="NEXT")

    output_pdf.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(output_pdf))
    return output_pdf
