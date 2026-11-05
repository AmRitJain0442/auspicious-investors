param([switch]$Publish)
$ErrorActionPreference = 'Stop'
$repoDir = Split-Path $PSScriptRoot -Parent
$freshResults = Join-Path $repoDir 'V2 results\fresh-gemini-20261105'
$freshOutputs = Join-Path $repoDir 'V2 outputs\fresh-gemini-20261105'
$workingDir = Join-Path $repoDir 'runs\fresh-gemini-20261105'
$lockPath = Join-Path $workingDir 'sync.lock'
try { $syncLock = [IO.File]::Open($lockPath, 'OpenOrCreate', 'ReadWrite', 'None') }
catch { Write-Output 'A V2 sync already owns the lock.'; exit 0 }
$utf8 = New-Object Text.UTF8Encoding $false
Start-Transcript -LiteralPath (Join-Path $workingDir ('sync-' + (Get-Date).ToUniversalTime().ToString('yyyyMMddTHHmmssfff') + '.log')) | Out-Null
try {
    $campaign = Get-Content -LiteralPath (Join-Path $freshResults 'CAMPAIGN.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    python -B (Join-Path $PSScriptRoot 'fresh_gemini_status.py')
    if ($LASTEXITCODE -ne 0) { throw 'Cannot read the fresh campaign status batch' }
    $statusBatch = Get-Content -LiteralPath (Join-Path $freshOutputs 'latest-status-batch.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    $rows = @()
    $allRuns = @($campaign.runs) + @($campaign.smoke_runs)
    foreach ($run in $allRuns) {
        $runId = $run.run_id
        if ($runId -notmatch '^(check-)?v2-[a-z0-9-]+-20261105$') { throw 'Invalid V2 run identity' }
        $prefix = 'gs://' + $campaign.bucket + '/runs/' + $runId
        $cached = @($statusBatch.runs | Where-Object { $_.run_id -eq $runId })[0]
        $status = $cached.status
        if (-not $status) { $rows += @{run_id=$runId; state='not_yet_published'; planned=$run.expected_trials; recorded=$null}; continue }
        $observed = $null
        if ($status.summary) {
            $observed = if ($null -ne $status.summary.stored) { $status.summary.stored } else { $status.summary.recorded }
        } elseif ($cached.progress) { $observed = $cached.progress.stored }
        $isSmoke = $runId -match 'check'
        $rows += @{run_id=$runId; state=$status.state; planned=$run.expected_trials; recorded=$observed; engineering_smoke=$isSmoke}
        if ($status.state -notin @('completed','completed_with_errors','budget_exhausted','failed')) { continue }
        $localRun = Join-Path $workingDir ('collected\' + $runId)
        if (-not (Test-Path -LiteralPath (Join-Path $localRun 'download-complete.json'))) {
            & (Join-Path $PSScriptRoot 'Sync-CloudResults.ps1') -RunId $runId -Project $campaign.project -Bucket $campaign.bucket -Destination $localRun
            if ($LASTEXITCODE -ne 0) { throw ('Terminal download failed: ' + $runId) }
        }
        $cache = Join-Path $workingDir ('cache\' + $runId)
        New-Item -ItemType Directory -Path $cache -Force | Out-Null
        if (Test-Path -LiteralPath (Join-Path $localRun 'checkpoint.sqlite')) { Copy-Item -LiteralPath (Join-Path $localRun 'checkpoint.sqlite') -Destination (Join-Path $cache 'checkpoint.sqlite') -Force }
        python -B (Join-Path $PSScriptRoot 'archive_research_evidence.py') --results-root (Join-Path $workingDir 'collected') --output-root (Join-Path $freshResults 'evidence') --cache-root (Join-Path $workingDir 'cache') --run-id $runId
        if ($LASTEXITCODE -ne 0) { throw ('Fresh observation archive failed verification: ' + $runId) }
        foreach ($name in @('analysis','analysis-all-splits-exploratory','permission-analysis')) {
            $source = Join-Path $localRun $name
            if (Test-Path -LiteralPath $source) {
                $target = Join-Path $freshResults ('per-run-analysis\' + $runId + '\' + $name)
                New-Item -ItemType Directory -Path $target -Force | Out-Null
                Copy-Item -Path (Join-Path $source '*') -Destination $target -Recurse -Force
            }
        }
    }
    $scientific = @($rows | Where-Object { $_.run_id -notmatch 'check' })
    $complete = $scientific.Count -eq $campaign.runs.Count -and @($scientific | Where-Object { $_.state -notin @('completed','completed_with_errors') -or $_.recorded -ne $_.planned }).Count -eq 0
    $summary = @{updated_at_utc=(Get-Date).ToUniversalTime().ToString('o'); complete=$complete;
        planned_scientific_observations=$campaign.scientific_trials;
        known_recorded_scientific_observations=($scientific | ForEach-Object { if ($null -ne $_.recorded) { [long]$_.recorded } else { 0 } } | Measure-Object -Sum).Sum;
        runs=$rows; scope='Fresh Gemini observations only; engineering smoke excluded. Prior retained-data V2 replay is separate.'}
    [IO.File]::WriteAllText((Join-Path $freshResults 'COLLECTION_STATUS.json'), ($summary | ConvertTo-Json -Depth 15), $utf8)
    if ($complete -and -not (Test-Path -LiteralPath (Join-Path $freshResults 'tables\ANALYSIS_MANIFEST.json'))) {
        $wslRepo = (& wsl -d Ubuntu --exec wslpath -a $repoDir).Trim()
        & wsl -d Ubuntu --cd $wslRepo --exec /home/amrit/.cache/auspicious-review-fixes-569c7f7/bin/python3 -B scripts/analyze_validation_campaign.py --campaign 'V2 results/fresh-gemini-20261105/ANALYSIS_CAMPAIGN.json' --evidence-root 'V2 results/fresh-gemini-20261105/evidence' --out 'V2 results/fresh-gemini-20261105/tables'
        if ($LASTEXITCODE -ne 0) { throw 'Fresh complete-campaign analysis failed; raw observations remain preserved' }
    }
    foreach ($folder in @($freshResults,$freshOutputs)) {
        $mirror = Join-Path (Split-Path $repoDir -Parent) ((Split-Path (Split-Path $folder -Parent) -Leaf) + '\fresh-gemini-20261105')
        New-Item -ItemType Directory -Path $mirror -Force | Out-Null
        Copy-Item -Path (Join-Path $folder '*') -Destination $mirror -Recurse -Force
    }
    if ($Publish) {
        $activeBranch = (git -C $repoDir branch --show-current).Trim()
        if ($activeBranch -ne 'main') { throw 'Fresh data preserved; automatic publication requires the research main branch' }
        git -C $repoDir add -- 'V2 results/fresh-gemini-20261105' 'V2 outputs/fresh-gemini-20261105'
        if ($LASTEXITCODE -ne 0) { throw 'Cannot stage fresh collection artifacts' }
        git -C $repoDir diff --cached --quiet -- 'V2 results/fresh-gemini-20261105' 'V2 outputs/fresh-gemini-20261105'
        if ($LASTEXITCODE -eq 1) {
            git -C $repoDir commit --only -m ('Retain fresh Gemini collection progress ' + (Get-Date).ToUniversalTime().ToString('yyyy-MM-dd HH:mm') + ' UTC') -- 'V2 results/fresh-gemini-20261105' 'V2 outputs/fresh-gemini-20261105'
            if ($LASTEXITCODE -ne 0) { throw 'Cannot commit fresh observations' }
        } elseif ($LASTEXITCODE -ne 0) { throw 'Cannot inspect staged fresh observations' }
        git -C $repoDir push origin main
        if ($LASTEXITCODE -ne 0) { throw 'Fresh data committed locally; remote push needs reconciliation' }
    }
    if ($complete) { Unregister-ScheduledTask -TaskName 'MahuratV2Fresh-20261105' -Confirm:$false -ErrorAction SilentlyContinue }
    Write-Output ($summary | ConvertTo-Json -Depth 15)
} finally { Stop-Transcript -ErrorAction SilentlyContinue | Out-Null; $syncLock.Dispose() }
