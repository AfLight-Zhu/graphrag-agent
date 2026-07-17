"""生成包含多表格、公式、列表的复杂测试 PDF。"""

from __future__ import annotations

from pathlib import Path

from fpdf import FPDF
from fpdf.enums import XPos, YPos

from config import BASE_DIR

COMPLEX_PDF = BASE_DIR / "samples" / "complex_sample.pdf"


class ComplexTestPDF(FPDF):
    def section_title(self, title: str) -> None:
        self.ln(4)
        self.set_font("Helvetica", style="B", size=13)
        self.cell(0, 9, title, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_font("Helvetica", size=11)

    def draw_table(self, headers: list[str], rows: list[list[str]], col_widths: list[int]) -> None:
        self.set_font("Helvetica", style="B", size=10)
        for width, header in zip(col_widths, headers):
            self.cell(width, 8, header, border=1, align="C")
        self.ln()

        self.set_font("Helvetica", size=10)
        for row in rows:
            for width, value in zip(col_widths, row):
                self.cell(width, 8, value, border=1, align="C")
            self.ln()
        self.set_x(self.l_margin)


def create_complex_pdf(output_path: Path | None = None) -> Path:
    output_path = (output_path or COMPLEX_PDF).resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    pdf = ComplexTestPDF()
    pdf.set_auto_page_break(auto=True, margin=15)

    # Page 1: overview + quarterly sales table
    pdf.add_page()
    pdf.set_font("Helvetica", style="B", size=18)
    pdf.cell(0, 12, "GraphRAG Document Parsing Benchmark", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("Helvetica", size=11)
    pdf.set_x(pdf.l_margin)
    pdf.multi_cell(
        pdf.epw,
        7,
        "This complex sample document is designed to stress-test MinerU table extraction, "
        "formula recognition, multi-section layout parsing, and structured JSON output quality.",
    )

    pdf.section_title("1. Quarterly Revenue Summary")
    pdf.draw_table(
        headers=["Quarter", "Product A", "Product B", "Product C", "Total (M USD)"],
        rows=[
            ["Q1 2025", "12.4", "8.7", "5.2", "26.3"],
            ["Q2 2025", "14.1", "9.3", "6.0", "29.4"],
            ["Q3 2025", "15.8", "10.5", "6.8", "33.1"],
            ["Q4 2025", "17.2", "11.2", "7.5", "35.9"],
        ],
        col_widths=[28, 32, 32, 32, 36],
    )

    pdf.section_title("2. Model Comparison Matrix")
    pdf.draw_table(
        headers=["Model", "Accuracy", "Speed", "Table Support", "Formula Support"],
        rows=[
            ["pipeline", "High", "Fast", "Yes", "Yes"],
            ["vlm", "Very High", "Medium", "Yes", "Partial inline"],
            ["MinerU-HTML", "HTML only", "Fast", "Limited", "No"],
        ],
        col_widths=[34, 30, 28, 34, 34],
    )

    pdf.section_title("3. Key Metrics Formula")
    pdf.set_x(pdf.l_margin)
    pdf.multi_cell(
        pdf.epw,
        7,
        "Growth rate: R = (V_end - V_start) / V_start * 100%\n"
        "Average revenue: Avg = (Q1 + Q2 + Q3 + Q4) / 4\n"
        "Compound metric: Score = 0.6 * Accuracy + 0.4 * Speed",
    )

    # Page 2: employee roster + checklist
    pdf.add_page()
    pdf.section_title("4. Team Assignment Table")
    pdf.draw_table(
        headers=["Member", "Role", "Module", "Status"],
        rows=[
            ["Alice Chen", "Backend", "MinerU Pipeline", "Done"],
            ["Bob Wang", "NLP", "LangExtract", "In Progress"],
            ["Carol Li", "Frontend", "GraphRAG UI", "Planned"],
            ["David Zhang", "QA", "Integration Test", "In Progress"],
            ["Eve Liu", "DevOps", "API Gateway", "Done"],
        ],
        col_widths=[38, 30, 52, 30],
    )

    pdf.section_title("5. Parsing Checklist")
    pdf.set_font("Helvetica", size=11)
    pdf.set_x(pdf.l_margin)
    checklist = [
        "Extract all table headers and numeric cells correctly.",
        "Preserve section hierarchy (H1/H2) in full.md output.",
        "Generate content_list.json blocks with type/page_idx/bbox.",
        "Export content_list_v2.json grouped by page index.",
        "Include layout.json (middle structure) with pdf_info metadata.",
    ]
    for item in checklist:
        pdf.set_x(pdf.l_margin)
        pdf.multi_cell(pdf.epw, 7, f"- {item}")

    pdf.section_title("6. Risk Register")
    pdf.draw_table(
        headers=["Risk ID", "Description", "Impact", "Mitigation"],
        rows=[
            ["R-01", "Token expiration", "High", "Rotate token in .env"],
            ["R-02", "Large PDF timeout", "Medium", "Increase poll timeout"],
            ["R-03", "Scanned PDF OCR miss", "Medium", "Set is_ocr=true"],
            ["R-04", "Table merge cell error", "Low", "Post-process HTML table"],
        ],
        col_widths=[22, 58, 24, 46],
    )

    pdf.section_title("7. Appendix Notes")
    pdf.set_x(pdf.l_margin)
    pdf.multi_cell(
        pdf.epw,
        7,
        "Expected parser behavior: at least 4 tables, 2 pages, multiple headings, "
        "and formula-like expressions should appear in Markdown/JSON outputs.",
    )

    pdf.output(str(output_path))
    return output_path


if __name__ == "__main__":
    path = create_complex_pdf()
    print(f"Complex sample PDF created: {path}")
