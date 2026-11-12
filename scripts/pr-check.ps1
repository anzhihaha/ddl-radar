param(
    [string]$Base = "master",
    [string]$Head = "HEAD"
)

$ErrorActionPreference = "Stop"
$range = "$Base...$Head"

Write-Host "=== DDL Radar local PR check ==="
Write-Host "range: $range"
Write-Host ""

Write-Host "[1/3] changed files"
git diff --stat $range

Write-Host ""
Write-Host "[2/3] whitespace check"
git diff --check $range
if ($LASTEXITCODE -ne 0) {
    throw "PR check failed: whitespace errors"
}

Write-Host ""
Write-Host "[3/3] full test suite"
python -m pytest -q
if ($LASTEXITCODE -ne 0) {
    throw "PR check failed: tests did not pass"
}

Write-Host ""
Write-Host "PR CHECK PASSED"
