from __future__ import annotations

from datetime import datetime
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Inches, Pt, RGBColor
from docx.oxml.ns import qn
from docx.enum.table import WD_TABLE_ALIGNMENT

ROOT = Path(r"C:\Users\16999\ddl-radar")
KIT = Path(r"C:\Users\16999\ddl-dev-kit")
SC = ROOT / "screenshots"


def east_asian(run, name="微软雅黑"):
    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)


def cover(doc, lesson, title, subtitle):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(100)
    r = p.add_run("VIBE CODING 实战 · OPENCODE 版")
    r.bold = True
    r.font.size = Pt(15)
    r.font.color.rgb = RGBColor(0x8B, 0x3A, 0x1F)
    east_asian(r)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(lesson)
    r.bold = True
    r.font.size = Pt(28)
    east_asian(r)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(title)
    r.font.size = Pt(21)
    east_asian(r)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(subtitle)
    r.font.size = Pt(11)
    r.font.color.rgb = RGBColor(0x55, 0x5F, 0x68)
    east_asian(r)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(80)
    r = p.add_run("DDL Radar · 课程作业提交材料")
    r.font.size = Pt(12)
    east_asian(r)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(datetime.now().strftime("%Y 年 %m 月 %d 日"))
    r.font.size = Pt(10)
    r.font.color.rgb = RGBColor(0x77, 0x7F, 0x88)
    east_asian(r)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(30)
    r = p.add_run("姓名：____________    学号：____________    班级：____________")
    r.font.size = Pt(10)
    r.font.color.rgb = RGBColor(0x55, 0x5F, 0x68)
    east_asian(r)
    doc.add_page_break()


def h(doc, text, level=1):
    p = doc.add_heading(text, level=level)
    for r in p.runs:
        east_asian(r)
    return p


def para(doc, text, bold=False, size=10.5, color=None):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.bold = bold
    r.font.size = Pt(size)
    if color:
        r.font.color.rgb = color
    east_asian(r)
    return p


def code(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.45)
    r = p.add_run(text)
    r.font.name = "Consolas"
    r.font.size = Pt(8)
    r.font.color.rgb = RGBColor(0x22, 0x2A, 0x32)
    return p


def table(doc, rows):
    t = doc.add_table(rows=len(rows), cols=2)
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, (a, b) in enumerate(rows):
        t.cell(i, 0).text = str(a)
        t.cell(i, 1).text = str(b)
        for cell in t.rows[i].cells:
            for p in cell.paragraphs:
                for r in p.runs:
                    r.font.size = Pt(9)
                    east_asian(r)
    return t


def image(doc, path, caption, width=5.6):
    if path.exists():
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(str(path), width=Inches(width))
        c = doc.add_paragraph(caption)
        c.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for r in c.runs:
            r.font.size = Pt(8.5)
            r.font.color.rgb = RGBColor(0x66, 0x6F, 0x78)
            east_asian(r)


def base_doc():
    doc = Document()
    section = doc.sections[0]
    section.top_margin = Cm(2)
    section.bottom_margin = Cm(1.8)
    section.left_margin = Cm(2.2)
    section.right_margin = Cm(2.0)
    normal = doc.styles["Normal"]
    normal.font.name = "宋体"
    normal.font.size = Pt(10.5)
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    for name, size, color in (
        ("Heading 1", 16, RGBColor(0x8B, 0x3A, 0x1F)),
        ("Heading 2", 13, RGBColor(0x39, 0x75, 0x7B)),
    ):
        style = doc.styles[name]
        style.font.size = Pt(size)
        style.font.color.rgb = color
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = footer.add_run("DDL Radar · 课程作业")
    r.font.size = Pt(8)
    r.font.color.rgb = RGBColor(0x77, 0x7F, 0x88)
    east_asian(r)
    return doc


def build_l5():
    doc = base_doc()
    cover(doc, "L5", "Plugin 与多 Agent", "把配置变成可分享工具包，用 worktree 并行开发并合并")
    h(doc, "一、作业要求与完成情况")
    table(doc, [
        ("工具包", "C:\\Users\\16999\\ddl-dev-kit（独立 Git 仓库，tag v1.0.3）"),
        ("干净项目安装", "C:\\Users\\16999\\ddl-kit-final"),
        ("安装后测试", "python -m pytest -q：155 passed"),
        ("Skill 触发", "2026-12-06 在 ddl-kit-final 的 build 会话中自动加载 add-feature"),
        ("并行开发", "feat/ics、feat/stats 两个 worktree，合并提交 a174dd8、7343de2"),
        ("当前主项目", "155 passed；浏览器 E2E 9/9 复跑通过"),
    ])
    para(doc, "说明：本机没有第二位同学的真实 OpenCode 账号。本材料使用干净项目 ddl-kit-final 作为安装验收环境，不把模拟环境说成真人同学；2026-12-06 已在该干净项目中重新安装并触发 add-feature，证据为 artifacts/l5-final-trigger-build.jsonl。")

    h(doc, "二、ddl-dev-kit 工具包")
    code(doc, """ddl-dev-kit/
├── README.md
├── opencode.json          # permissions / formatter / MCP
├── AGENTS.md
├── RULES.md
├── requirements-mcp.txt
├── skills/add-feature/SKILL.md
├── agents/code-reviewer.md
├── commands/review-last.md
└── plugins/
    ├── guard.ts
    └── stop-tests.js""")
    para(doc, "工具包通过 README 的复制命令安装到目标项目的 .opencode/，并保留安装说明、权限规则、Skill、Subagent、命令和插件。")
    para(doc, "本次干净项目安装命令（与 README 一致）：")
    code(doc, """New-Item -ItemType Directory -Force .opencode
Copy-Item .\\skills   .\\.opencode\\skills   -Recurse -Force
Copy-Item .\\agents   .\\.opencode\\agents   -Recurse -Force
Copy-Item .\\commands .\\.opencode\\commands -Recurse -Force
Copy-Item .\\plugins  .\\.opencode\\plugins  -Recurse -Force
Copy-Item .\\AGENTS.md, .\\RULES.md, .\\opencode.json .
python -m pytest -q""")
    para(doc, "实际输出：155 passed in 13.53s。")
    image(doc, SC / "l5-kit-install.png", "图 1：之前的干净项目安装 / Skill 触发证据（历史会话；当时 27 passed，最新安装验收为 155 passed）")

    h(doc, "三、Skill 自动触发")
    para(doc, "工具包中的 add-feature Skill 的 description 明确覆盖“新增或修改功能、加接口、改前端流程、增加字段、调整筛选或排序”等需求。2026-12-06 在 ddl-kit-final 的 build 会话中提出“本周截止筛选快捷项”，没有点名 Skill，会话仍自动调用了 skill:add-feature，Base directory 指向 C:\\Users\\16999\\ddl-kit-final\\.opencode\\skills\\add-feature。原始事件见 artifacts/l5-final-trigger-build.jsonl（随包 evidence/l5-final-trigger-build.jsonl）。")

    h(doc, "四、两个 worktree 并行开发与合并")
    table(doc, [
        ("worktree A", "C:\\Users\\16999\\ddl-ics · feat/ics · 62a2c14"),
        ("worktree B", "C:\\Users\\16999\\ddl-stats · feat/stats · eb622f2"),
        ("功能 A", "GET /api/export.ics：iCalendar 导出"),
        ("功能 B", "GET /api/stats + /stats：学期统计"),
        ("合并", "a174dd8（ics）→ 7343de2（stats）；解决 main.py/tests 冲突"),
        ("合并后", "全量测试通过；当前主项目 155 passed"),
    ])
    image(doc, SC / "l5-worktree-merge.png", "图 2：两个 worktree、分支提交与合并记录（历史证据；合并时 52 passed，当前 155 passed）", 5.3)
    image(doc, SC / "l5-stats-page.png", "图 3：合并后的学期统计页面", 5.5)
    para(doc, "合并时 backend/main.py 和 tests/test_api.py 出现冲突，人工保留两边路由和测试后重新跑全量测试。")

    h(doc, "五、100 字反思")
    reflection = (ROOT / "docs" / "L5-REFLECTION.md").read_text(encoding="utf-8")
    reflection = "\n".join(reflection.splitlines()[1:]).strip()
    para(doc, reflection)
    para(doc, "并行开发节省了等待时间，但合并冲突和合并后重新验证是必须付出的成本。", size=9.5, color=RGBColor(0x55, 0x5F, 0x68))

    h(doc, "六、测试、提交记录与交付清单")
    code(doc, "python -m pytest -q\n155 passed\n\npython -m pytest -q tests/e2e\n3 passed\n\nnode tests/e2e/overdue.e2e.spec.js\nE2E browser suite passed (9 tests)")
    table(doc, [
        ("Word / PDF", "DDL-Radar-L5提交材料.docx / .pdf"),
        ("工具包", "ddl-dev-kit/（README、opencode.json、skills、agents、commands、plugins）"),
        ("安装截图", "screenshots/l5-kit-install.png"),
        ("工作树截图", "screenshots/l5-worktree-merge.png"),
        ("统计页截图", "screenshots/l5-stats-page.png"),
        ("验证证据", "docs/evidence/pytest-output.txt、docs/evidence/l5-kit-install-trigger.jsonl"),
    ])
    doc.save(ROOT / "DDL-Radar-L5提交材料.docx")
    return doc


def build_l6():
    doc = base_doc()
    cover(doc, "L6", "上线自动化与总复盘", "把项目推送到远程，配置 PR 检查，并复盘完整开发周期")
    h(doc, "一、作业要求与完成情况")
    table(doc, [
        ("远程仓库", "https://github.com/anzhihaha/ddl-radar（Public）"),
        ("PR 分支", "demo/pr-check-final"),
        ("Pull Request", "https://github.com/anzhihaha/ddl-radar/pull/1"),
        ("GitHub Actions", "PR Check：completed / success"),
        ("本地检查", "scripts/pr-check.ps1：空白检查 + 155 项测试"),
        ("课程总结", "docs/L6-SUMMARY.md"),
        ("项目说明", "docs/PROJECT-INTRODUCTION.md"),
    ])
    para(doc, "2026-12-06 已将项目推送到公开 GitHub 仓库，并用分支 demo/pr-check-final 创建了真实 Pull Request。GitHub Actions 的 PR Check 在提交 8754e99 上完成并通过；本地 scripts/pr-check.ps1 也复跑通过。")

    h(doc, "二、远程仓库与 PR 检查")
    para(doc, "实际操作：")
    code(doc, """git remote add origin https://github.com/anzhihaha/ddl-radar.git
git push -u origin master
git checkout -b demo/pr-check-final
git add docs/PR-CHECK-FINAL.md
git commit -m "docs: add final PR check note"
git push -u origin demo/pr-check-final
# GitHub: 创建 Pull Request #1（demo/pr-check-final → master）
powershell -File .\\scripts\\pr-check.ps1 -Base master -Head demo/pr-check-final""")
    para(doc, "GitHub Actions 的 PR 检查结果：")
    code(doc, """Workflow: PR Check
Commit: 8754e99
Status: completed
Conclusion: success
Run: https://github.com/anzhihaha/ddl-radar/actions/runs/47644259597""")
    para(doc, "本地 PR 检查结果（节选）：")
    code(doc, """[1/3] changed files
 ... docs/PR-CHECK-FINAL.md
[2/3] whitespace check
[3/3] full test suite
155 passed in 15.41s
PR CHECK PASSED""")
    image(doc, SC / "l6-pr-check.png", "图 1：历史本地 PR 检查从空白错误到通过（当时 32 passed；本次本地 155 passed、GitHub Actions 通过）", 5.0)

    h(doc, "三、约 300 字课程总结")
    summary = (ROOT / "docs" / "L6-SUMMARY.md").read_text(encoding="utf-8")
    summary = "\n".join(summary.splitlines()[1:]).strip()
    for paragraph in [p.strip() for p in summary.split("\n\n") if p.strip()]:
        para(doc, paragraph, size=10)

    h(doc, "四、可选：项目说明")
    intro = (ROOT / "docs" / "PROJECT-INTRODUCTION.md").read_text(encoding="utf-8")
    for line in intro.splitlines()[:52]:
        if line.strip():
            para(doc, line.replace("```text", "").replace("```", ""), size=9)

    h(doc, "五、测试、提交记录与交付清单")
    code(doc, "python -m pytest -q\n155 passed in 15.41s\n\nGitHub Actions PR Check\ncompleted / success")
    para(doc, "当前完整测试为 155 passed；浏览器 E2E 9/9 复跑通过。")
    table(doc, [
        ("Word / PDF", "DDL-Radar-L6提交材料.docx / .pdf"),
        ("GitHub 仓库", "https://github.com/anzhihaha/ddl-radar"),
        ("Pull Request", "https://github.com/anzhihaha/ddl-radar/pull/1"),
        ("Actions 运行", "https://github.com/anzhihaha/ddl-radar/actions/runs/47644259597"),
        ("PR 分支", "demo/pr-check-final"),
        ("PR 检查截图", "screenshots/l6-pr-check.png"),
        ("课程总结", "docs/L6-SUMMARY.md"),
        ("项目说明", "docs/PROJECT-INTRODUCTION.md"),
        ("流水线/脚本", ".github/workflows/ci.yml、scripts/pr-check.ps1"),
    ])
    doc.save(ROOT / "DDL-Radar-L6提交材料.docx")
    return doc


if __name__ == "__main__":
    build_l5()
    build_l6()
    print("built L5/L6 docx")
