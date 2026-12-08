# Runs all seven cohorts in order via run_glm.ps1, then prints status. Safe to re-run: finished trials are skipped.
$ErrorActionPreference = 'Stop'
$cohorts = 'boundary', 'languages', 'rep', 'omission', 'permission', 'timing', 'transfer'
foreach ($c in $cohorts) {
    Write-Output "===== $c  start $(Get-Date -Format s) ====="
    & (Join-Path $PSScriptRoot 'run_glm.ps1') run --cohort $c
    if ($LASTEXITCODE -ne 0) { Write-Output "===== $c FAILED (exit $LASTEXITCODE) - stopping ====="; exit $LASTEXITCODE }
    Write-Output "===== $c  done  $(Get-Date -Format s) ====="
}
& (Join-Path $PSScriptRoot 'run_glm.ps1') status
