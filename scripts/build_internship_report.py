from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from docx.shared import Cm, Inches, Pt, RGBColor
from docx.oxml.ns import qn
from docx.enum.table import WD_TABLE_ALIGNMENT

ROOT = Path(r"C:\Users\16999\ddl-radar")
SOURCE = ROOT / "docs" / "INTERNSHIP-REPORT.md"
OUT = ROOT / "DDL-Radar-实习报告.docx"


def set_east_asian(run, name="微软雅黑"):
    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)


def add_cover(doc: Document) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(80)
    r = p.add_run("软件工程课程项目实习报告")
    r.bold = True
    r.font.size = Pt(26)
    set_east_asian(r)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("DDL Radar：课程截止日期雷达")
    r.font.size = Pt(20)
    r.font.color.rgb = RGBColor(0x8B, 0x3A, 0x1F)
    set_east_asian(r)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Vibe Coding 实战 · OpenCode 版")
    r.font.size = Pt(13)
    set_east_asian(r)

    doc.add_paragraph()
    table = doc.add_table(rows=4, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    for index, label in enumerate(("姓名", "学号", "班级", "指导教师")):
        table.cell(index, 0).text = label
        table.cell(index, 1).text = "____________________"
    for row in table.rows:
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    set_east_asian(run)
                    run.font.size = Pt(11)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(80)
    r = p.add_run("2026 年 12 月 5 日")
    r.font.size = Pt(11)
    set_east_asian(r)
    doc.add_page_break()


def add_footer(doc: Document) -> None:
    section = doc.sections[0]
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = footer.add_run("DDL Radar · 软件工程课程项目实习报告")
    run.font.size = Pt(8)
    run.font.color.rgb = RGBColor(0x77, 0x7F, 0x88)
    set_east_asian(run)


def add_markdown(doc: Document) -> None:
    lines = SOURCE.read_text(encoding="utf-8").splitlines()
    table_lines: list[str] = []
    in_code = False
    code_buffer: list[str] = []

    def flush_table() -> None:
        nonlocal table_lines
        if not table_lines:
            return
        rows = []
        for line in table_lines:
            parts = [part.strip() for part in line.strip().strip("|").split("|")]
            if parts and all(re.fullmatch(r":?-{2,}:?", p or "") for p in parts):
                continue
            rows.append(parts)
        table_lines = []
        if not rows:
            return
        cols = max(len(row) for row in rows)
        table = doc.add_table(rows=len(rows), cols=cols)
        table.style = "Table Grid"
        for r_index, row in enumerate(rows):
            for c_index in range(cols):
                cell = table.cell(r_index, c_index)
                cell.text = row[c_index] if c_index < len(row) else ""
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        set_east_asian(run)
                        run.font.size = Pt(8.5)
                        if r_index == 0:
                            run.bold = True

    for line in lines:
        if line.startswith("```"):
            if in_code:
                p = doc.add_paragraph()
                p.style = doc.styles["Normal"]
                p.paragraph_format.left_indent = Cm(0.5)
                r = p.add_run("\n".join(code_buffer))
                r.font.name = "Consolas"
                r.font.size = Pt(8.5)
                r.font.color.rgb = RGBColor(0x33, 0x3A, 0x42)
                code_buffer = []
                in_code = False
            else:
                flush_table()
                in_code = True
            continue
        if in_code:
            code_buffer.append(line)
            continue

        if line.strip().startswith("|"):
            table_lines.append(line)
            continue
        flush_table()

        if not line.strip():
            continue
        if line.startswith("# "):
            continue  # title is on the cover
        if line.startswith("## "):
            doc.add_heading(line[3:].strip(), level=1)
            continue
        if line.startswith("### "):
            doc.add_heading(line[4:].strip(), level=2)
            continue
        if line.startswith("---"):
            continue
        if line.startswith("- "):
            p = doc.add_paragraph(style="List Bullet")
            p.add_run(line[2:].strip())
            for run in p.runs:
                set_east_asian(run)
            continue
        if re.match(r"^\d+\. ", line):
            p = doc.add_paragraph(style="List Number")
            p.add_run(re.sub(r"^\d+\.\s*", "", line))
            for run in p.runs:
                set_east_asian(run)
            continue
        p = doc.add_paragraph(line.strip())
        for run in p.runs:
            set_east_asian(run)
            run.font.size = Pt(10.5)

    if code_buffer:
        p = doc.add_paragraph("\n".join(code_buffer))
        for run in p.runs:
            run.font.name = "Consolas"
            run.font.size = Pt(8.5)


def main() -> None:
    doc = Document()
    section = doc.sections[0]
    section.top_margin = Cm(2.2)
    section.bottom_margin = Cm(1.9)
    section.left_margin = Cm(2.4)
    section.right_margin = Cm(2.1)

    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "宋体"
    normal.font.size = Pt(10.5)
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")

    for name, size, color in (
        ("Heading 1", 16, RGBColor(0x8B, 0x3A, 0x1F)),
        ("Heading 2", 13, RGBColor(0x39, 0x75, 0x7B)),
    ):
        style = styles[name]
        style.font.size = Pt(size)
        style.font.color.rgb = color
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")

    add_cover(doc)
    add_footer(doc)
    add_markdown(doc)

    # Add project screenshot after the first report table; it is a real project screenshot.
    image = ROOT / "screenshots" / "02-radar-search.png"
    if image.exists():
        doc.add_page_break()
        doc.add_heading("附录：页面截图", level=1)
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(str(image), width=Inches(5.6))
        caption = doc.add_paragraph("图：DDL Radar 首页的课程雷达与搜索筛选")
        caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for run in caption.runs:
            run.font.size = Pt(8.5)
            run.font.color.rgb = RGBColor(0x66, 0x6F, 0x78)
            set_east_asian(run)

    doc.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
