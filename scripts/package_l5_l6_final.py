from __future__ import annotations

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(r"C:\Users\16999\ddl-radar")
KIT = Path(r"C:\Users\16999\ddl-dev-kit")


def add(z: ZipFile, src: Path, arc: str) -> None:
    if src.exists() and src.is_file():
        z.write(src, arc)


def add_tree(z: ZipFile, root: Path, arc_root: str, skip_dirs=(".git", "__pycache__", ".pytest_cache")) -> None:
    for p in sorted(root.rglob("*")):
        if p.is_dir():
            continue
        if any(part in skip_dirs or part == ".git" for part in p.relative_to(root).parts):
            continue
        z.write(p, f"{arc_root}/{p.relative_to(root).as_posix()}")


l5 = ROOT / "DDL-Radar-L5-submission-final.zip"
with ZipFile(l5, "w", ZIP_DEFLATED) as z:
    for name in ("DDL-Radar-L5提交材料.docx", "DDL-Radar-L5提交材料.pdf"):
        add(z, ROOT / name, name)
    for name in (
        "screenshots/l5-kit-install.png",
        "screenshots/l5-worktree-merge.png",
        "screenshots/l5-stats-page.png",
    ):
        add(z, ROOT / name, name)
    for name in (
        "artifacts/l5-final-pytest.txt",
        "artifacts/l5-final-tree.txt",
        "artifacts/l5-final-kit-tree.txt",
        "artifacts/l5-final-trigger-build.jsonl",
    ):
        add(z, ROOT / name, "evidence/" + Path(name).name)
    for name in (
        "docs/L5-REFLECTION.md",
        "docs/HOMEWORK-COMPLIANCE.md",
        "docs/evidence/l5-kit-install-trigger.jsonl",
        "docs/evidence/l5-kit-reinstall.txt",
        "docs/evidence/pytest-output.txt",
        "docs/evidence/browser-e2e-output.txt",
    ):
        add(z, ROOT / name, name)
    add_tree(z, KIT, "toolkit")
    z.writestr(
        "README.txt",
        "DDL Radar L5 提交材料\n"
        "===================\n"
        "1. DDL-Radar-L5提交材料.docx / .pdf：作业报告。\n"
        "2. toolkit/：可分享的 ddl-dev-kit 工具包（不含 .git）。\n"
        "3. evidence/：干净项目安装、155 项测试、目录和本次 Skill 触发证据。\n"
        "4. docs/：反思、对照表和历史 Skill 触发证据。\n\n"
        "说明：最新安装验收环境是 C:\\Users\\16999\\ddl-kit-final，"
        "不是真人同学；本次自动触发证据见 evidence/l5-final-trigger-build.jsonl，"
        "历史证据见 docs/evidence/l5-kit-install-trigger.jsonl。\n",
    )

l6 = ROOT / "DDL-Radar-L6-submission-final.zip"
with ZipFile(l6, "w", ZIP_DEFLATED) as z:
    for name in ("DDL-Radar-L6提交材料.docx", "DDL-Radar-L6提交材料.pdf"):
        add(z, ROOT / name, name)
    add(z, ROOT / "screenshots/l6-pr-check.png", "screenshots/l6-pr-check.png")
    for name in (
        "artifacts/l6-final-pr-check.txt",
        "artifacts/l6-final-remote.txt",
        "artifacts/l6-final-branch.txt",
        "artifacts/l6-github-evidence.txt",
        "artifacts/l6-github-evidence.json",
    ):
        add(z, ROOT / name, "evidence/" + Path(name).name)
    for name in (
        "docs/L6-SUMMARY.md",
        "docs/PROJECT-INTRODUCTION.md",
        "docs/HOMEWORK-COMPLIANCE.md",
        "docs/evidence/pr-check-failed.txt",
        "docs/evidence/pr-check.txt",
        "docs/evidence/pytest-output.txt",
        "docs/evidence/browser-e2e-output.txt",
    ):
        add(z, ROOT / name, name)
    for name in (
        ".github/workflows/ci.yml",
        "scripts/pr-check.ps1",
        "opencode.json",
        "AGENTS.md",
        "RULES.md",
    ):
        add(z, ROOT / name, "source/" + name)
    z.writestr(
        "README.txt",
        "DDL Radar L6 提交材料\n"
        "===================\n"
        "1. DDL-Radar-L6提交材料.docx / .pdf：作业报告。\n"
        "2. evidence/l6-github-evidence.txt / .json：GitHub 仓库、PR 和 Actions 结果。\n"
        "3. evidence/l6-final-pr-check.txt：本地 PR 检查输出，155 passed，PR CHECK PASSED。\n"
        "4. evidence/l6-final-remote.txt、l6-final-branch.txt：远程和分支记录。\n"
        "5. source/：CI 定义、PR 检查脚本和项目规则。\n\n"
        "真实平台链接：https://github.com/anzhihaha/ddl-radar\n"
        "Pull Request：https://github.com/anzhihaha/ddl-radar/pull/1\n"
        "Actions：https://github.com/anzhihaha/ddl-radar/actions/runs/47644259597\n",
    )

for p in (l5, l6):
    print(p, p.stat().st_size)
