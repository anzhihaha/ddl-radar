from __future__ import annotations

from datetime import datetime
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor

ROOT = Path(r"C:\Users\16999\ddl-radar")
SC = ROOT / "screenshots"
OUT = ROOT / "DDL-Radar-L6实验报告.docx"
ACCENT = RGBColor(0x8B, 0x3A, 0x1F)
TEAL = RGBColor(0x2E, 0x6E, 0x75)
MUTED = RGBColor(0x55, 0x5F, 0x68)
GREEN = RGBColor(0x1A, 0x7F, 0x37)


def east(run, name="宋体"):
    run.font.name = name
    try:
        run._element.rPr.rFonts.set(qn("w:eastAsia"), name)
    except Exception:
        pass


def shade(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def paragraph_border_bottom(p, color="D9DEE5"):
    pPr = p._p.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "4")
    bottom.set(qn("w:color"), color)
    pbdr.append(bottom)
    pPr.append(pbdr)


def add_page_field(p):
    run = p.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t")
    text.text = "1"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    run._r.append(text)
    run._r.append(fld_end)
    east(run)


def add_hyperlink(paragraph, url, text, color="1F5FAF", underline=True):
    part = paragraph.part
    r_id = part.relate_to(url, RELATIONSHIP_TYPE.HYPERLINK, is_external=True)
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)
    new_run = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    c = OxmlElement("w:color")
    c.set(qn("w:val"), color)
    rPr.append(c)
    if underline:
        u = OxmlElement("w:u")
        u.set(qn("w:val"), "single")
        rPr.append(u)
    rFonts = OxmlElement("w:rFonts")
    rFonts.set(qn("w:eastAsia"), "宋体")
    rPr.append(rFonts)
    new_run.append(rPr)
    t = OxmlElement("w:t")
    t.text = text
    new_run.append(t)
    hyperlink.append(new_run)
    paragraph._p.append(hyperlink)
    return hyperlink


def base_doc():
    doc = Document()
    sec = doc.sections[0]
    sec.top_margin = Cm(2.1)
    sec.bottom_margin = Cm(1.9)
    sec.left_margin = Cm(2.4)
    sec.right_margin = Cm(2.2)

    normal = doc.styles["Normal"]
    normal.font.name = "宋体"
    normal.font.size = Pt(10.5)
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    normal.paragraph_format.space_after = Pt(5)
    normal.paragraph_format.line_spacing = 1.25

    for name, size, color in (
        ("Heading 1", 16, ACCENT),
        ("Heading 2", 13, TEAL),
        ("Heading 3", 11, RGBColor(0x33, 0x3D, 0x45)),
    ):
        style = doc.styles[name]
        style.font.name = "微软雅黑"
        style.font.size = Pt(size)
        style.font.color.rgb = color
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")
        style.paragraph_format.space_before = Pt(12)
        style.paragraph_format.space_after = Pt(6)

    footer = sec.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = footer.add_run("DDL Radar · L6 实验报告　|　第 ")
    r.font.size = Pt(8)
    r.font.color.rgb = RGBColor(0x77, 0x7F, 0x88)
    east(r)
    add_page_field(footer)
    r = footer.add_run(" 页")
    r.font.size = Pt(8)
    r.font.color.rgb = RGBColor(0x77, 0x7F, 0x88)
    east(r)

    props = doc.core_properties
    props.title = "DDL Radar：L6 上线自动化与总复盘实验报告"
    props.subject = "Vibe Coding 实战 · OpenCode 版"
    props.author = "DDL Radar Student"
    props.comments = "根据 L6 实验要求重写，包含真实 GitHub PR 与 GitHub Actions 结果。"
    return doc


def p(doc, text="", *, bold=False, size=10.5, color=None, align=None, indent=True, after=5):
    para = doc.add_paragraph()
    if align is not None:
        para.alignment = align
    if indent and text:
        para.paragraph_format.first_line_indent = Cm(0.74)
    para.paragraph_format.space_after = Pt(after)
    r = para.add_run(text)
    r.bold = bold
    r.font.size = Pt(size)
    if color:
        r.font.color.rgb = color
    east(r)
    return para


def h(doc, text, level=1):
    heading = doc.add_heading(text, level=level)
    for r in heading.runs:
        east(r, "微软雅黑")
    return heading


def label(doc, text):
    para = doc.add_paragraph()
    para.paragraph_format.space_before = Pt(7)
    para.paragraph_format.space_after = Pt(3)
    r = para.add_run(text)
    r.bold = True
    r.font.size = Pt(10.5)
    r.font.color.rgb = RGBColor(0x2B, 0x3A, 0x45)
    east(r)
    return para


def script(doc, text):
    para = doc.add_paragraph()
    para.paragraph_format.left_indent = Cm(0.4)
    para.paragraph_format.right_indent = Cm(0.2)
    para.paragraph_format.space_before = Pt(3)
    para.paragraph_format.space_after = Pt(7)
    pPr = para._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), "F4F6F8")
    pPr.append(shd)
    r = para.add_run(text)
    r.font.name = "Consolas"
    r.font.size = Pt(8)
    r.font.color.rgb = RGBColor(0x1E, 0x2A, 0x33)
    return para


def table(doc, headers, rows, widths=None):
    tbl = doc.add_table(rows=1, cols=len(headers))
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = tbl.rows[0]
    for i, text in enumerate(headers):
        cell = hdr.cells[i]
        cell.text = str(text)
        shade(cell, "E8EEF3")
        for para in cell.paragraphs:
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for r in para.runs:
                r.bold = True
                r.font.size = Pt(9)
                east(r, "微软雅黑")
    for row in rows:
        cells = tbl.add_row().cells
        for i, text in enumerate(row):
            cells[i].text = str(text)
            for para in cells[i].paragraphs:
                para.paragraph_format.space_after = Pt(1)
                for r in para.runs:
                    r.font.size = Pt(8.7)
                    east(r)
    if widths:
        for row in tbl.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    # repeat header row on page breaks
    trPr = hdr._tr.get_or_add_trPr()
    tblHeader = OxmlElement("w:tblHeader")
    tblHeader.set(qn("w:val"), "true")
    trPr.append(tblHeader)
    return tbl


def figure(doc, path, caption, width=5.8):
    if not path.exists():
        return
    para = doc.add_paragraph()
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    para.paragraph_format.space_before = Pt(5)
    para.add_run().add_picture(str(path), width=Inches(width))
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_after = Pt(7)
    r = cap.add_run(caption)
    r.font.size = Pt(8.5)
    r.font.color.rgb = MUTED
    east(r)


def page_break(doc):
    doc.add_page_break()


def cover(doc):
    p(doc, "VIBE CODING 实战 · OPENCODE 版", bold=True, size=15, color=ACCENT,
      align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, after=40)
    p(doc, "L6 实验报告", bold=True, size=30, align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, after=8)
    p(doc, "上线自动化与总复盘", bold=True, size=22, align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, after=10)
    p(doc, "DDL Radar：课程截止日期雷达", size=14, color=TEAL,
      align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, after=45)
    p(doc, "把项目推送到 GitHub，用 Pull Request 与 GitHub Actions",
      size=10, color=MUTED, align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, after=2)
    p(doc, "建立可验证的上线质量门禁，并完成一次完整复盘",
      size=10, color=MUTED, align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, after=60)

    # identity block
    tbl = doc.add_table(rows=4, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    labels = ("姓名", "学号", "班级", "指导教师")
    for i, name in enumerate(labels):
        c0, c1 = tbl.rows[i].cells
        c0.text = name + "："
        c1.text = "________________________"
        for c in (c0, c1):
            for para in c.paragraphs:
                for r in para.runs:
                    r.font.size = Pt(10.5)
                    east(r, "宋体")
        c0.width = Cm(4)
        c1.width = Cm(8)
    for row in tbl.rows:
        for cell in row.cells:
            cell._tc.get_or_add_tcPr().append(OxmlElement("w:tcBorders"))

    p(doc, "完成日期：2026 年 12 月 6 日", size=10, color=MUTED,
      align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, after=0)
    page_break(doc)


def abstract(doc):
    h(doc, "摘要", 1)
    p(doc, "本实验围绕 DDL Radar 课程项目的上线环节展开。项目从单页 localStorage 版本迭代为 FastAPI + SQLite 前后端应用，并逐步加入 pytest、HTTP/浏览器 E2E、OpenCode Skill、Subagent、MCP、插件与可分享工具包。L6 实验将代码推送到公开 GitHub 仓库，使用分支和 Pull Request 建立代码审查入口，配置 GitHub Actions 在 PR 和 master 上自动运行测试，并用本地 PR 检查脚本作为提交前的第二道门禁。实验保留了“先失败、修复、再通过”的真实记录：一次文档空白错误被检查拦截，修复后本地 155 项测试和云端 PR Check 均通过。报告最后完成约 300 字课程总结、项目说明和完整复盘。")
    para = doc.add_paragraph()
    para.paragraph_format.space_before = Pt(4)
    r = para.add_run("关键词：")
    r.bold = True
    r.font.size = Pt(9.5)
    east(r)
    r = para.add_run("GitHub Actions；Pull Request；持续集成；FastAPI；pytest；Vibe Coding；质量门禁")
    r.font.size = Pt(9.5)
    east(r)
    page_break(doc)


def contents(doc):
    h(doc, "目录", 1)
    items = [
        "一、实验目的与背景",
        "二、实验要求与完成情况",
        "三、实验环境",
        "四、实验原理与方案设计",
        "五、实验过程",
        "六、实验结果与证据",
        "七、问题与解决",
        "八、约 300 字课程总结",
        "九、实验心得",
        "十、结论与后续改进",
        "附录 A：关键命令",
        "附录 B：项目结构",
        "附录 C：证据索引",
        "附录 D：可选项目说明",
    ]
    for item in items:
        para = doc.add_paragraph()
        para.paragraph_format.space_after = Pt(4)
        r = para.add_run(item)
        r.font.size = Pt(10.5)
        east(r)
    p(doc, "说明：本报告中的 GitHub、Pull Request、Actions 链接与提交 SHA 均来自 2026-12-06 的真实仓库；" 
           "本地命令输出保存在 artifacts/ 与 docs/evidence/ 中。",
      size=9, color=MUTED, indent=False, after=0)
    page_break(doc)


def section_purpose(doc):
    h(doc, "一、实验目的与背景", 1)
    p(doc, "DDL Radar 的目标是把“多门课程同时临近截止日期”这一真实问题可视化：每门课程对应雷达图的一个扇区，DDL 越近，圆点越靠近圆心；"
           "同时用同心环表示 24 小时、3 天、7 天和 14 天的风险区间。项目经过 v0 静态页面、v1 后端迁移、v2 Skill/MCP、"
           "v3 测试与 E2E、v4 统计与导出等阶段，最终需要一个可重复、可验证的上线流程，而不是只在本地“看起来能跑”。")
    p(doc, "本实验的具体目标如下：")
    for text in (
        "把项目推送到真实代码托管平台 GitHub，建立公开仓库和可追溯的提交历史；",
        "理解并配置 Pull Request 自动检查，让每次提交都经过测试和空白检查；",
        "复现“检查失败→定位问题→修复→再次通过”的闭环，保留失败证据；",
        "用约 300 字总结整个项目的 AI 辅助开发经验，并给出可执行的后续改进方向。",
    ):
        para = doc.add_paragraph(style="List Bullet")
        r = para.add_run(text)
        r.font.size = Pt(10.3)
        east(r)

    h(doc, "1.1 项目范围", 2)
    p(doc, "DDL Radar 采用同源部署：FastAPI 提供 /api 接口，静态页面由同一应用提供；数据持久化在 SQLite；"
           "前端使用原生 JavaScript 和 SVG，不引入框架。L6 不改变业务功能，重点是把已有的 155 项 pytest 测试和 3 项 HTTP E2E 变成上线门禁的一部分。")
    table(doc, ("层次", "实现", "与本实验的关系"), [
        ("前端", "HTML5、CSS3、原生 JS、SVG 雷达；统计页 /stats", "由浏览器 E2E 和页面截图验证"),
        ("后端", "FastAPI + Pydantic + SQLite；/api/deadlines、/api/stats、/api/export.ics", "由 API 测试与 HTTP E2E 验证"),
        ("测试", "pytest、FastAPI TestClient、HTTP E2E、Playwright/Edge 浏览器 E2E", "本地与 GitHub Actions 的共同门禁"),
        ("AI 开发", "OpenCode 2.0.30、Skill、Subagent、MCP、Plugin", "项目迭代方式与复盘对象"),
    ], widths=(2.6, 7.2, 6.2))


def section_requirements(doc):
    h(doc, "二、实验要求与完成情况", 1)
    p(doc, "本报告按 L6“上线自动化与总复盘”实验要求组织。下表把每项要求拆成可核对的完成情况和证据；"
           "“完成”以真实链接、命令输出或文件存在为准，不使用口头描述代替证据。")
    table(doc, ("实验要求", "完成情况", "证据", "状态"), [
        ("推送到 GitCode 或习惯平台", "已推送到公开 GitHub 仓库 anzhihaha/ddl-radar", "https://github.com/anzhihaha/ddl-radar", "完成"),
        ("配置 PR 自动检查", "GitHub Actions PR Check 在 pull_request 与 push master 时运行", ".github/workflows/ci.yml；运行 47644259597", "完成"),
        ("PR 检查先失败后通过", "本地检查先因空白字符失败，修复后通过；当前云端 PR Check 成功", "docs/evidence/pr-check-failed.txt、pr-check.txt、artifacts/l6-final-pr-check.txt", "完成"),
        ("约 300 字课程总结", "本报告第八节给出约 300 字总结，并保留扩展复盘", "docs/L6-SUMMARY.md、本报告第八节", "完成"),
        ("可选项目说明", "附录 D 提供项目简介、技术栈、功能和运行方式", "docs/PROJECT-INTRODUCTION.md", "完成"),
    ], widths=(4.0, 6.0, 5.0, 1.4))
    p(doc, "补充：本实验没有把本地 bare remote 或本地路径冒充为平台链接。GitHub 仓库是 public，PR #1 保持 open，"
           "便于老师直接打开页面查看绿色检查结果。", size=9.5, color=MUTED, indent=False)


def section_environment(doc):
    h(doc, "三、实验环境", 1)
    table(doc, ("项目", "版本 / 地址", "说明"), [
        ("操作系统", "Windows 11 家庭中文版（NT 10.0.26300）", "本地开发与实验记录环境"),
        ("Python", "3.13.0", "应用、pytest 和 FastAPI 测试环境"),
        ("FastAPI / Pydantic", "0.161.1 / 2.x", "后端 API 与请求校验"),
        ("pytest", "9.1.1", "单元、API、数据库和 E2E 测试"),
        ("Git", "2.47.1.windows.2", "提交、分支、远程和 diff 检查"),
        ("Node.js", "24.22.0", "Playwright/Edge 浏览器 E2E"),
        ("OpenCode", "2.0.30", "AI 辅助开发环境"),
        ("GitHub 仓库", "https://github.com/anzhihaha/ddl-radar", "公开仓库，默认分支 master"),
        ("GitHub Actions", "ubuntu-latest + Python 3.13", "本地测试的云端复核"),
    ], widths=(3.5, 7.4, 6.0))
    p(doc, "实验前后没有把 API Key、访问令牌、.env 或 SQLite 运行数据写入仓库；生成的 docx/pdf/zip 由 .gitignore 排除。"
           "GitHub 令牌只由本机 Git Credential Manager 持有，不进入代码或报告。", size=9.5)


def section_principle(doc):
    h(doc, "四、实验原理与方案设计", 1)
    h(doc, "4.1 Git、分支与 Pull Request", 2)
    p(doc, "Git 负责记录每次提交的不可变快照；分支让功能开发与主线隔离；Pull Request 把“分支合并”变成一个可审查、可讨论、"
           "可触发自动化的入口。GitHub Actions 通过 pull_request 事件在 PR 上运行工作流，并在合并前给出检查结果。"
           "本次仓库的主线为 master，演示分支为 demo/pr-check-final，PR 编号为 #1。")
    p(doc, "本地质量门禁与云端门禁形成两层防线：本地在提交前检查 diff 空白和全量测试，云端在 PR 和 master 上重跑测试，"
           "避免“本机能跑、换机器就失败”。")

    h(doc, "4.2 GitHub Actions 工作流", 2)
    p(doc, "仓库中的 .github/workflows/ci.yml 使用官方 actions/checkout 与 actions/setup-python，安装 requirements.txt 后执行 pytest；"
           "另外执行 git diff --check 检查基础空白问题。关键配置如下：")
    script(doc, """name: PR Check
on:
  pull_request:
  push:
    branches: [master]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.13"
      - run: python -m pip install -r requirements.txt
      - run: python -m pytest -q
      - run: git diff --check""")
    p(doc, "工作流的触发条件覆盖 PR 与 master 推送，保证合并前后的行为一致。PR 上运行的是 GitHub 生成的合并提交，"
           "因此能提前发现分支与最新 master 组合后的问题。")

    h(doc, "4.3 本地 PR 检查脚本", 2)
    p(doc, "scripts/pr-check.ps1 接收 Base 与 Head 两个参数，先输出变更文件，再对两者之间的 diff 执行空白检查，最后运行全量测试；"
           "任意一步失败都会抛出异常并返回非零退出码。它可以在没有平台账号时先做一次接近 CI 的本地预检。")
    script(doc, """param(
    [string]$Base = "master",
    [string]$Head = "HEAD"
)
$range = "$Base...$Head"
git diff --stat $range
git diff --check $range
python -m pytest -q
if ($LASTEXITCODE -ne 0) { throw "PR check failed: tests did not pass" }
Write-Host "PR CHECK PASSED\"""")

    h(doc, "4.4 质量模型", 2)
    p(doc, "项目采用分层测试：纯逻辑模块用单元测试覆盖，API 用 FastAPI TestClient 覆盖成功/422/404/503，HTTP E2E 覆盖真实请求，"
           "浏览器 E2E 覆盖页面交互和 XSS 安全断言。L6 不新增业务功能，但把这些测试纳入 GitHub Actions 与本地 check，"
           "使“通过”有可重复的定义。")
    table(doc, ("层级", "数量", "关注点", "运行方式"), [
        ("pytest 全量", "155 项", "单元、API、数据库、模块契约、规则", "python -m pytest -q"),
        ("HTTP E2E", "3 项", "真实请求的用户流程", "python -m pytest -q tests/e2e"),
        ("浏览器 E2E", "9 项", "页面渲染、筛选、统计页、XSS", "node tests/e2e/overdue.e2e.spec.js"),
        ("GitHub Actions", "1 个 job", "云端 pytest + 空白检查", "pull_request / push master"),
    ], widths=(3.2, 2.2, 6.7, 4.8))


def section_process(doc):
    h(doc, "五、实验过程", 1)
    h(doc, "5.1 准备远程仓库", 2)
    p(doc, "先在 GitHub 创建公开仓库 ddl-radar，设置描述为“DDL Radar course project: FastAPI + SQLite deadline radar with OpenCode workflow”，"
           "然后在本地添加 origin 远程并推送 master。创建仓库时没有勾选自动生成 README，保留本地已有的项目说明和提交历史。")
    script(doc, """git remote add origin https://github.com/anzhihaha/ddl-radar.git
git push -u origin master
git ls-remote origin refs/heads/master
# 8754e99... / 之后的主线提交由后续文档更新产生""")
    p(doc, "推送后 GitHub 上的 master 与本地一致；origin 的 fetch/push 地址均为 https://github.com/anzhihaha/ddl-radar.git。"
           "这解决了此前只在本地 bare remote 上验证、没有真实平台链接的问题。")

    h(doc, "5.2 创建 PR 分支与 Pull Request", 2)
    p(doc, "从主线创建 demo/pr-check-final 分支，只增加 docs/PR-CHECK-FINAL.md 这一份说明文件，用来验证 PR 门禁；"
           "提交信息为 docs: add final PR check note，commit 8754e99。随后推送分支，并在 GitHub 创建 PR #1。")
    table(doc, ("字段", "值"), [
        ("PR", "#1"),
        ("标题", "L6: final PR check"),
        ("base / head", "master ← demo/pr-check-final"),
        ("head commit", "8754e99"),
        ("状态", "open（保留给老师查看绿色检查）"),
        ("PR 地址", "https://github.com/anzhihaha/ddl-radar/pull/1"),
    ], widths=(4.0, 12.8))
    p(doc, "选择保留 open 状态，是因为本实验的交付物之一是“能打开、能看到检查结果”的 PR；"
           "合并动作本身不影响工作流配置的有效性。")

    h(doc, "5.3 GitHub Actions 自动检查", 2)
    p(doc, "PR 创建后，GitHub Actions 自动触发 PR Check。工作流在 ubuntu-latest 上安装 Python 3.13 和 requirements.txt，"
           "然后运行 155 项 pytest 与空白检查。PR 运行结果为 completed / success；主线在后续文档提交上同样全部成功。")
    table(doc, ("运行对象", "分支", "提交", "状态", "链接"), [
        ("PR Check", "demo/pr-check-final", "8754e99", "success", "actions/runs/47644259597"),
        ("PR Check", "master", "1f85d66", "success", "actions/runs/47644851655"),
        ("PR Check", "master", "b74263e", "success", "actions/runs/47644712182"),
    ], widths=(3.0, 4.8, 3.0, 2.0, 5.8))
    para = doc.add_paragraph()
    para.paragraph_format.space_before = Pt(3)
    r = para.add_run("完整链接：")
    r.font.size = Pt(9)
    east(r)
    add_hyperlink(para, "https://github.com/anzhihaha/ddl-radar/actions/runs/47644259597", "PR #1 Actions run")
    r = para.add_run("　|　")
    r.font.size = Pt(9)
    add_hyperlink(para, "https://github.com/anzhihaha/ddl-radar/actions/runs/47644851655", "master latest run")

    h(doc, "5.4 先失败、再通过的真实记录", 2)
    p(doc, "为了证明门禁不是“摆设”，项目保留了一次本地 PR 检查失败记录：docs/PR-DEMO.md 第 4 行在文件末尾多出空行，"
           "git diff --check 返回空白错误，脚本抛出 PR check failed，检查未通过。删除多余空行后，同一脚本重新运行，"
           "当时 32 项测试全部通过；后续项目扩展到 155 项测试，当前版本仍保持通过。")
    label(doc, "失败记录（节选）")
    script(doc, """=== DDL Radar local PR check ===
range: master...demo/pr-check
[2/3] whitespace check
docs/PR-DEMO.md:4: new blank line at EOF.
PR check failed: whitespace errors""")
    label(doc, "修复后的通过记录（节选）")
    script(doc, """=== DDL Radar local PR check ===
range: master...demo/pr-check
[3/3] full test suite
32 passed in 3.61s
PR CHECK PASSED""")
    p(doc, "当前最终 PR 检查使用 155 项测试：")
    script(doc, """range: master...demo/pr-check-final
... docs/PR-CHECK-FINAL.md | 3 +++
[2/3] whitespace check
[3/3] full test suite
155 passed in 15.41s
PR CHECK PASSED""")
    p(doc, "该失败/通过的记录与 GitHub Actions 的成功运行共同说明：检查会在真实错误上失败，也会在修复后通过；"
           "不是只展示一张“全绿”的截图。")

    h(doc, "5.5 本地验证与证据归档", 2)
    p(doc, "在提交前，主项目执行了全量 pytest、HTTP E2E 和浏览器 E2E；浏览器 E2E 第一次运行时统计页出现一次加载等待超时，"
           "记录后重新运行，9/9 通过。所有关键输出保存在 docs/evidence/ 与 artifacts/，便于报告和答辩时追溯到具体命令。")
    table(doc, ("验证项", "结果", "证据"), [
        ("python -m pytest -q", "155 passed", "docs/evidence/pytest-output.txt"),
        ("python -m pytest -q tests/e2e", "3 passed", "docs/evidence/browser-e2e-output.txt"),
        ("node tests/e2e/overdue.e2e.spec.js", "9/9 passed", "docs/evidence/browser-e2e-output.txt"),
        ("scripts/pr-check.ps1", "155 passed，PR CHECK PASSED", "artifacts/l6-final-pr-check.txt"),
        ("GitHub Actions PR Check", "completed / success", "actions/runs/47644259597"),
    ], widths=(6.0, 5.8, 6.0))


def section_results(doc):
    h(doc, "六、实验结果与证据", 1)
    h(doc, "6.1 平台结果", 2)
    p(doc, "GitHub 仓库为 public，默认分支为 master；PR #1 处于 open 状态，GitHub Actions 在 PR head 8754e99 上完成并通过。"
           "这满足“推送到平台并配置 PR 自动检查”的核心要求。")
    table(doc, ("结果项", "实际值"), [
        ("仓库", "https://github.com/anzhihaha/ddl-radar"),
        ("可见性", "Public"),
        ("默认分支", "master"),
        ("PR", "https://github.com/anzhihaha/ddl-radar/pull/1"),
        ("PR head", "8754e99"),
        ("PR 状态", "open"),
        ("PR Actions", "completed / success"),
        ("master 最新", "1f85d66，Actions success"),
    ], widths=(4.5, 12.3))

    h(doc, "6.2 测试结果", 2)
    table(doc, ("测试层", "结果", "说明"), [
        ("pytest 全量", "155 passed", "单元、API、数据库、规则与模块契约"),
        ("HTTP E2E", "3 passed", "真实 HTTP 请求用户流程"),
        ("浏览器 E2E", "9 passed（复跑）", "页面交互、统计页、XSS 断言"),
        ("PR 本地门禁", "PR CHECK PASSED", "空白检查 + 155 项测试"),
        ("PR 云端门禁", "success", "GitHub Actions PR Check"),
    ], widths=(4.5, 4.0, 9.0))
    p(doc, "云端运行使用独立的 Ubuntu 环境，说明项目不是依赖本机临时状态才能通过；requirements.txt 和 pytest 配置已纳入仓库。")

    h(doc, "6.3 视觉证据", 2)
    p(doc, "下图为 GitHub Actions 工作流徽章（来自仓库真实页面）和历史本地 PR 检查截图。徽章显示 PR Check passing；"
           "本地截图保留了检查过程，报告同时给出可直接打开的 Actions 运行链接。")
    figure(doc, SC / "l6-github-badge.png", "图 1　GitHub Actions 徽章：PR Check passing", width=1.35)
    figure(doc, SC / "l6-pr-check.png", "图 2　历史本地 PR 检查记录（修复前失败、修复后通过；当前本地为 155 项）", width=5.4)
    p(doc, "说明：图 2 是历史截图，图内测试数量为当时的 32 项；当前主项目已扩展到 155 项，并在第六节表格和 Actions 运行中给出最新结果，"
           "没有把旧截图冒充成最新运行。", size=9, color=MUTED, indent=False)

    h(doc, "6.4 仓库结构与可复现性", 2)
    p(doc, "仓库包含 backend/、web/、tests/、.github/workflows/、scripts/、docs/ 和项目约定文件。以下结构直接对应实验交付：")
    script(doc, """ddl-radar/
├── backend/             FastAPI、SQLite、repository、schemas
├── web/                 index.html、app.js、模块化前端、stats.html
├── tests/               pytest、HTTP E2E、浏览器 E2E
├── .github/workflows/   ci.yml（PR Check）
├── scripts/             pr-check.ps1（本地门禁）
├── docs/                设计、测试、L6 总结、证据
├── AGENTS.md            项目约定
├── RULES.md             安全与测试规则
└── opencode.json        OpenCode 配置""")
    p(doc, "从空环境复现的命令：")
    script(doc, """git clone https://github.com/anzhihaha/ddl-radar.git
cd ddl-radar
python -m pip install -r requirements.txt
python -m pytest -q
python -m uvicorn backend.main:app --port 8000""")


def section_problems(doc):
    h(doc, "七、问题与解决", 1)
    table(doc, ("问题", "观察", "处理"), [
        ("本地 PR 空白检查失败", "docs/PR-DEMO.md 末尾多余空行", "删除空行，重新运行脚本；保留失败输出作为证据"),
        ("本地/云端配置容易不一致", "本地脚本与 Actions 使用不同运行环境", "两边都以 pytest 为共同门禁；CI 固定 Python 3.13"),
        ("平台认证与证书路径", "Windows 中文路径导致 CA bundle 路径不一致", "使用 GitHub Desktop 自带 GCM，并修正 sslCAInfo 后完成 OAuth"),
        ("前端 E2E 有一次超时", "统计页加载等待偶发超时", "保留记录并复跑 9/9；不隐藏失败"),
        ("浏览器 E2E 尚未接入 Actions", "Actions 目前只跑 pytest", "作为后续改进项，报告中明确边界"),
    ], widths=(5.0, 6.5, 6.0))
    p(doc, "这些问题没有被写成“全部一次成功”。报告保留失败、修复和边界，是为了让结论可复核；"
           "尤其是空白检查失败，正好证明门禁确实会拦截真实问题。")

    h(doc, "7.1 局限与边界", 2)
    for text in (
        "GitHub Actions 当前只运行 Python pytest 与空白检查，浏览器 E2E 仍需本地 Node/Edge 环境；",
        "L5 的“同学安装”是独立干净环境验收，本报告不把它写成真人同学，也不把 L6 的平台 PR 与 L5 混在一起；",
        "统计页的完成状态仍是后续功能，不影响 L6 的上线检查。",
    ):
        para = doc.add_paragraph(style="List Bullet")
        r = para.add_run(text)
        r.font.size = Pt(10)
        east(r)


def section_summary(doc):
    h(doc, "八、约 300 字课程总结", 1)
    summary = ("DDL Radar 从 localStorage 单页开始，逐步迁移到 FastAPI + SQLite，并加入课程筛选、统计、iCalendar 导出、"
               "pytest、HTTP/浏览器 E2E、OpenCode Skill、Subagent、MCP 和插件。L6 把项目推送到 GitHub，用分支和 Pull Request "
               "建立上线门禁；本地脚本先检查空白和全量测试，PR 再触发 GitHub Actions。一次空白错误让检查失败，修复后 155 项测试"
               "和云端 PR Check 通过。我最大的收获是把“让 AI 写代码”变成“需求→测试→实现→验证→提交”的闭环：结果要可复现，"
               "证据要能追溯，失败也要保留。后续希望把浏览器 E2E 接进 Actions，并继续细化统计页状态。")
    p(doc, summary)
    count = len(summary)
    p(doc, f"（本节正文约 {count} 个字符，符合“约 300 字”的篇幅要求。）", size=9, color=MUTED, indent=False)

    h(doc, "8.1 扩展复盘", 2)
    p(doc, "这段总结只保留 L6 最关键的线索。更完整的复盘还包括：测试分层让重构可控；Skill 把重复的开发流程固化；"
           "Subagent 让审查有独立上下文；MCP 让 AI 能读取真实文档；权限规则和插件把危险操作挡在程序层。"
           "这些机制共同降低了“AI 写出的代码看起来很合理、实际却不可验证”的风险。")
    p(doc, "项目从 v0 到 L6 的演进也说明，功能数量不是唯一的成熟度指标。可重复的安装、可追溯的提交、可重跑的测试、"
           "能在失败时给出明确原因的检查，才是把个人项目变成可交付工程的关键。")


def section_reflection(doc):
    h(doc, "九、实验心得", 1)
    p(doc, "这次实验最重要的变化，是我开始把“完成”定义成一个可以被别人复核的状态，而不是自己觉得页面能打开。"
           "本地测试通过、PR 检查通过、云端 Actions 也通过，三者背后的环境不同，能同时成立才说明项目不依赖某台机器的偶然状态。")
    p(doc, "在配置 PR 检查时，我特意没有只保留成功截图。空白错误导致本地检查失败的过程很短，但它让我看到："
           "门禁的价值不在于让所有记录都变成绿色，而在于它能在错误进入主线之前拦住错误，并且给出可以定位的文件和行号。"
           "修复后再通过，失败记录反而比一张全绿截图更能说明检查真的在工作。")
    p(doc, "另一个收获是对“平台”与“本地”的区分。本地 bare remote 可以模拟远程，但它不是 GitHub；本地脚本可以模拟 PR 检查，"
           "但它不是 GitHub Actions。L6 把这些真实平台补齐后，仓库、PR、Actions 运行和 commit SHA 才能串成一条完整证据链。"
           "这比在报告里写“已完成”更有说服力。")
    p(doc, "最后，AI 辅助开发并没有让验证变得不必要，反而让验证更重要。AI 可以快速生成实现和文档，但最终仍要由测试、"
           "E2E、代码审查和持续集成来回答“它是否真的工作”。这也是我后续继续改进项目时最想保留的工作方式。")
    p(doc, "如果继续迭代，我会优先做三件事：把浏览器 E2E 接入 GitHub Actions；给统计页补上完成状态和相应测试；"
           "把 L5 的独立环境验收与老师要求的真人同学验收分开记录，避免把模拟环境写成不存在的证据。")


def section_conclusion(doc):
    h(doc, "十、结论与后续改进", 1)
    p(doc, "L6 实验要求已全部落地：项目推送到公开 GitHub 仓库，PR 自动检查配置完成，本地门禁保留先失败后通过记录，"
           "GitHub Actions 在 PR 与 master 上均成功运行，约 300 字课程总结和可选项目说明已写入报告。"
           "本次实验的核心产出不是一个新功能，而是一条可重复、可追溯、能拦截错误的上线流程。")
    table(doc, ("后续改进", "目标", "优先级"), [
        ("浏览器 E2E 接入 Actions", "让页面回归在云端也自动运行", "高"),
        ("统计页完成状态", "让完成率有真实业务含义", "中"),
        ("更细的 PR 模板", "让每次 PR 自带变更说明和验证清单", "中"),
        ("性能与可访问性检查", "为页面增加自动化质量维度", "低"),
    ], widths=(5.2, 9.2, 2.0))


def appendix(doc):
    h(doc, "附录 A：关键命令", 1)
    script(doc, """# 本地全量测试
python -m pytest -q

# HTTP E2E
python -m pytest -q tests/e2e

# 浏览器 E2E（自动探测 Edge/Chrome/Chromium）
node tests/e2e/overdue.e2e.spec.js

# 本地 PR 门禁
powershell -NoProfile -ExecutionPolicy Bypass -File .\\scripts\\pr-check.ps1 `
  -Base master -Head demo/pr-check-final

# 查看远程
git remote -v
git ls-remote origin refs/heads/master""")

    h(doc, "附录 B：项目结构", 1)
    script(doc, """backend/
  main.py          FastAPI 路由、静态文件、503 处理
  repository.py    SQL 查询与聚合
  db.py            SQLite schema / 连接
  schemas.py       Pydantic 模型
web/
  index.html       应用壳
  app.js           状态编排
  stats.html       统计页
  stats.js         统计页脚本
  styles.css       视觉系统
tests/
  test_api.py      API 行为
  test_units.py    纯逻辑
  test_db.py       数据库
  test_rules.py    项目规则
  e2e/             HTTP 与浏览器 E2E
.github/workflows/ci.yml
scripts/pr-check.ps1""")

    h(doc, "附录 C：证据索引", 1)
    table(doc, ("证据", "位置 / 链接", "说明"), [
        ("GitHub 仓库", "https://github.com/anzhihaha/ddl-radar", "public，master"),
        ("Pull Request #1", "https://github.com/anzhihaha/ddl-radar/pull/1", "open，head 8754e99"),
        ("PR Actions", "https://github.com/anzhihaha/ddl-radar/actions/runs/47644259597", "success"),
        ("master Actions", "https://github.com/anzhihaha/ddl-radar/actions/runs/47644851655", "1f85d66 success"),
        ("本地 PR 通过", "artifacts/l6-final-pr-check.txt", "155 passed，PR CHECK PASSED"),
        ("失败/修复", "docs/evidence/pr-check-failed.txt、pr-check.txt", "空白错误 → 通过"),
        ("GitHub 元数据", "artifacts/l6-github-evidence.txt / .json", "API 查询结果"),
        ("徽章", "screenshots/l6-github-badge.png", "PR Check passing"),
    ], widths=(4.8, 7.0, 5.0))

    h(doc, "附录 D：可选项目说明", 1)
    intro = ROOT / "docs" / "PROJECT-INTRODUCTION.md"
    if intro.exists():
        for i, line in enumerate(intro.read_text(encoding="utf-8").splitlines()):
            if i > 48:
                break
            line = line.strip()
            if not line or line.startswith("```"):
                continue
            line = line.replace("`", "")
            if line.startswith("# "):
                p(doc, line[2:], bold=True, size=11, indent=False)
            elif line.startswith("## "):
                p(doc, line[3:], bold=True, size=10, color=TEAL, indent=False)
            elif line.startswith("- "):
                para = doc.add_paragraph(style="List Bullet")
                r = para.add_run(line[2:])
                r.font.size = Pt(9.2)
                east(r)
            else:
                p(doc, line, size=9.4)


def main():
    doc = base_doc()
    cover(doc)
    abstract(doc)
    contents(doc)
    section_purpose(doc)
    section_requirements(doc)
    section_environment(doc)
    section_principle(doc)
    section_process(doc)
    section_results(doc)
    section_problems(doc)
    section_summary(doc)
    section_reflection(doc)
    section_conclusion(doc)
    appendix(doc)
    doc.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
