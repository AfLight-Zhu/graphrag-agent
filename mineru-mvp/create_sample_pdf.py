"""生成 MVP 测试用示例 PDF。"""

from __future__ import annotations

from pathlib import Path

from fpdf import FPDF
from fpdf.enums import XPos, YPos

from config import DEFAULT_INPUT_PDF


def create_sample_pdf(output_path: Path | None = None) -> Path:
    output_path = (output_path or DEFAULT_INPUT_PDF).resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", size=16)
    pdf.cell(0, 10, "MinerU MVP Test Document", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.set_font("Helvetica", size=12)
    pdf.multi_cell(
        0,
        8,
        "This sample PDF is used to validate the MinerU cloud parsing pipeline. "
        "It includes plain text and a simple table for structure extraction testing.",
    )

    pdf.ln(4)
    pdf.set_font("Helvetica", style="B", size=12)
    pdf.cell(0, 8, "1. Introduction", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("Helvetica", size=12)
    pdf.multi_cell(
        0,
        8,
        "GraphRAG uses MinerU as the document parsing front-end layer. "
        "The parser converts PDF into Markdown and structured JSON outputs.",
    )

    pdf.ln(4)
    pdf.set_font("Helvetica", style="B", size=12)
    pdf.cell(0, 8, "2. Sample Table", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("Helvetica", size=11)
    pdf.cell(60, 8, "Item", border=1)
    pdf.cell(60, 8, "Value", border=1, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.cell(60, 8, "Model", border=1)
    pdf.cell(60, 8, "vlm", border=1, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.cell(60, 8, "Language", border=1)
    pdf.cell(60, 8, "ch", border=1, new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.ln(4)
    pdf.set_font("Helvetica", style="B", size=12)
    pdf.cell(0, 8, "3. Formula Example", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("Helvetica", size=12)
    pdf.cell(0, 8, "E = mc^2", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.output(str(output_path))
    return output_path


if __name__ == "__main__":
    path = create_sample_pdf()
    print(f"Sample PDF created: {path}")
