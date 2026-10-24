param([string]$TaskName='MahuratAnalysis-20261024')
$ErrorActionPreference='Stop'
$repoDir=Split-Path $PSScriptRoot -Parent
$runsDir=Join-Path $repoDir 'runs'
New-Item -ItemType Directory -Path $runsDir -Force | Out-Null
$marker=Join-Path $runsDir 'final-analysis.completed.json'
if (Test-Path -LiteralPath $marker) { Write-Output 'The verified analysis pipeline has already completed.'; exit 0 }
try { $analysisLock=[IO.File]::Open((Join-Path $runsDir '.final-analysis.lock'),[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None) }
catch { Write-Output 'Another process owns the final-analysis lock.'; exit 0 }
try {
    Start-Transcript -Path (Join-Path $runsDir 'final-analysis-pipeline.log') -Append | Out-Null
    $wslRepo='/mnt/c/Users/amrit/research-papers/mahurat/auspicious-research'
    $python='/home/amrit/.cache/auspicious-review-fixes-569c7f7/bin/python3'
    wsl -d Ubuntu --cd $wslRepo --exec $python -B scripts/analyze_validation_campaign.py --check-ready
    $readyExit=$LASTEXITCODE
    if ($readyExit -eq 2) { Write-Output 'Waiting for every fixed-roster terminal archive; no final analysis or manuscript has been generated.'; exit 0 }
    if ($readyExit -ne 0) { throw 'Readiness integrity check failed' }
    foreach ($script in @('verify_finqa_predictions.py','verify_original_recovery.py','analyze_validation_campaign.py',
                           'plot_validation_campaign.py','build_paper_assets.py','export_paired_examples.py','verify_paper_claims.py')) {
        Write-Output ('Running verified offline step: '+$script)
        wsl -d Ubuntu --cd $wslRepo --exec $python -B ('scripts/'+$script)
        if ($LASTEXITCODE -ne 0) { throw ('Offline final-analysis step failed: '+$script) }
    }
    $paths=@('research/tables/final','research/figures/final','research/paper/generated','research/validation')
    git -C $repoDir add -- $paths
    if ($LASTEXITCODE -ne 0) { throw 'Could not stage completed offline analyses' }
    git -C $repoDir diff --cached --quiet -- $paths
    if ($LASTEXITCODE -eq 1) {
        git -C $repoDir commit --only -m 'Complete verified computational analyses, figures and traceable paper tables' -- $paths
        if ($LASTEXITCODE -ne 0) { throw 'Could not commit completed offline analyses' }
    } elseif ($LASTEXITCODE -ne 0) { throw 'Could not inspect final-analysis changes' }
    $revision=((git -C $repoDir rev-parse HEAD) -join '').Trim()
    @{ completed_at_utc=(Get-Date).ToUniversalTime().ToString('o'); local_revision=$revision;
        analysis_manifest_sha256=(Get-FileHash -LiteralPath (Join-Path $repoDir 'research\tables\final\ANALYSIS_MANIFEST.json') -Algorithm SHA256).Hash.ToLowerInvariant();
        scope='All planned collections verified, offline analyses and figures committed. Detailed manuscript has not been authored by this pipeline.' } |
        ConvertTo-Json | Set-Content -LiteralPath $marker -Encoding UTF8
    if ($TaskName -eq 'MahuratAnalysis-20261024') { Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction SilentlyContinue }
    Write-Output 'Verified campaign analysis is complete and locally committed. No model calls or remote Git publication were performed.'
} finally { Stop-Transcript -ErrorAction SilentlyContinue | Out-Null; $analysisLock.Dispose() }
