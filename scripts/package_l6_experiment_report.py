from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(r"C:\Users\16999\ddl-radar")
OUT = ROOT / "DDL-Radar-L6实验报告.zip"


def add(z: ZipFile, src: Path, arc: str) -> None:
    if src.exists() and src.is_file():
        z.write(src, arc)


with ZipFile(OUT, "w", ZIP_DEFLATED) as z:
    for name in ("DDL-Radar-L6实验报告.docx", "DDL-Radar-L6实验报告.pdf"):
        add(z, ROOT / name, name)
    for name in ("screenshots/l6-github-badge.png", "screenshots/l6-pr-check.png"):
        add(z, ROOT / name, name)
    for name in (
        "artifacts/l6-github-evidence.txt",
        "artifacts/l6-github-evidence.json",
        "artifacts/l6-final-pr-check.txt",
        "docs/evidence/pr-check-failed.txt",
        "docs/evidence/pr-check.txt",
        "docs/L6-SUMMARY.md",
        "docs/PROJECT-INTRODUCTION.md",
    ):
        add(z, ROOT / name, "evidence/" + Path(name).name if name.startswith("artifacts/") else name)
    for name in (
        ".github/workflows/ci.yml",
        "scripts/pr-check.ps1",
        "scripts/build_l6_experiment_report.py",
    ):
        add(z, ROOT / name, "source/" + name)
    z.writestr(
        "README.txt",
        "DDL Radar L6 实验报告\n"
        "===================\n"
        "1. DDL-Radar-L6实验报告.docx / .pdf：详细实验报告。\n"
        "2. evidence/：GitHub 仓库、PR、Actions、测试和失败/通过记录。\n"
        "3. source/：CI 工作流、本地 PR 检查脚本、报告生成脚本。\n\n"
        "GitHub 仓库：https://github.com/anzhihaha/ddl-radar\n"
        "Pull Request：https://github.com/anzhihaha/ddl-radar/pull/1\n"
        "PR Actions：https://github.com/anzhihaha/ddl-radar/actions/runs/47644259597\n"
        "master Actions：https://github.com/anzhihaha/ddl-radar/actions/runs/47644851655\n\n"
        "说明：PR #1 保持 open；本地失败/通过记录与云端成功运行均保留，未把历史截图冒充为最新运行。\n",
    )

print(OUT, OUT.stat().st_size)
