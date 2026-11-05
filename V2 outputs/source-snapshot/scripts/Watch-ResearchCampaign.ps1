param([int]$MaximumChecks=180,[int]$PauseSeconds=30)
$ErrorActionPreference='Stop'
if ($PauseSeconds -lt 1 -or $PauseSeconds -gt 60) { throw 'Use a polling pause between 1 and 60 seconds.' }
$repoDir=Split-Path $PSScriptRoot -Parent
for ($check=0;$check -lt $MaximumChecks;$check++) {
    & (Join-Path $PSScriptRoot 'Get-ResearchStatus.ps1') -Save
    $state=Get-Content -LiteralPath (Join-Path $repoDir 'research\STATUS.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    $failed=@($state.runs | Where-Object { $_.cloud_state -in @('failed','budget_exhausted') })
    if ($failed.Count) { throw ('A fixed-roster run needs investigation: ' + ($failed.run_id -join ', ')) }
    $terminal=@($state.runs | Where-Object { $_.cloud_state -in @('completed','completed_with_errors') })
    $allArchived=$true
    foreach ($run in $state.runs) {
        $evidence=Join-Path $repoDir ('research\evidence\'+$run.run_id)
        $done=Join-Path $evidence 'download-complete.json'
        $snapshot=Join-Path $evidence 'snapshot.json'
        if (-not (Test-Path -LiteralPath $done) -or -not (Test-Path -LiteralPath $snapshot)) { $allArchived=$false; continue }
        $download=Get-Content -LiteralPath $done -Raw -Encoding UTF8 | ConvertFrom-Json
        $raw=Get-Content -LiteralPath $snapshot -Raw -Encoding UTF8 | ConvertFrom-Json
        if (-not $download.checksums_verified -or -not $raw.roster_complete -or $raw.recorded_trials -ne $run.planned) { $allArchived=$false }
    }
    if ($terminal.Count -eq $state.runs.Count -and $allArchived) {
        Write-Output 'All planned datasets are terminal and their local archives are complete and verified.'
        exit 0
    }
    # Trigger only the existing local downloader; never launch or modify a model run.
    $sync=Get-ScheduledTask -TaskName 'MahuratResearch-20261024' -ErrorAction SilentlyContinue
    if ($terminal.Count -gt 3 -and -not $allArchived -and $sync.State -eq 'Ready') {
        Start-ScheduledTask -TaskName $sync.TaskName
    }
    Start-Sleep -Seconds $PauseSeconds
}
Write-Output 'Watch interval finished; cloud jobs and the existing local sync task continue independently.'
exit 2
