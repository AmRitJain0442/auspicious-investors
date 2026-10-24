param([string]$TaskName = 'MahuratResearch-20261024')
$ErrorActionPreference = 'Stop'
$repoDir = Split-Path $PSScriptRoot -Parent
$workspaceDir = Split-Path $repoDir -Parent
$resultsDir = Join-Path $workspaceDir 'auspicious-investors\results'
$cacheDir = Join-Path $repoDir 'runs\live-cache'
New-Item -ItemType Directory -Path $cacheDir -Force | Out-Null
$lockPath = Join-Path $cacheDir '.research-sync.lock'
try { $syncLock = [IO.File]::Open($lockPath,[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None) }
catch { Write-Output 'Another research sync owns the local lock.'; exit 0 }
try {
    Start-Transcript -Path (Join-Path $repoDir 'runs\research-sync.log') -Append | Out-Null
    $campaign = Get-Content -LiteralPath (Join-Path $repoDir 'research\campaign.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    $runIds = @($campaign.original_run_id) + @($campaign.runs | ForEach-Object { $_.run_id })
    foreach ($runId in $runIds) {
        if ($runId -notmatch '^[a-zA-Z0-9][a-zA-Z0-9_-]{0,100}$') { throw 'Unsafe campaign run ID' }
        $runCache = Join-Path $cacheDir $runId
        New-Item -ItemType Directory -Path $runCache -Force | Out-Null
        $prefix = 'gs://' + $campaign.bucket + '/runs/' + $runId
        try { $statusText = gcloud storage cat ($prefix + '/status.json') --project=$($campaign.project) 2>$null }
        catch { Write-Output ($runId + ': status not published yet'); continue }
        if ($LASTEXITCODE -ne 0) { Write-Output ($runId + ': not started or status unavailable'); continue }
        $status = ($statusText -join "`n") | ConvertFrom-Json
        $statusText | Set-Content -LiteralPath (Join-Path $runCache 'status.json') -Encoding UTF8
        $runDir = Join-Path $resultsDir $runId
        $donePath = Join-Path $runDir 'download-complete.json'
        if ($status.state -in @('completed','completed_with_errors','budget_exhausted','failed')) {
            if (-not (Test-Path -LiteralPath $donePath)) {
                $originalTask = Get-ScheduledTask -TaskName ('MahuratResults-' + $runId) -ErrorAction SilentlyContinue
                if ($originalTask) {
                    if ($originalTask.State -eq 'Ready') { Start-ScheduledTask -TaskName $originalTask.TaskName }
                    Write-Output ($runId + ': terminal download handled by existing task')
                } else {
                    & (Join-Path $PSScriptRoot 'Sync-CloudResults.ps1') -RunId $runId -Project $campaign.project -Bucket $campaign.bucket -Destination $runDir
                    if ($LASTEXITCODE -ne 0) { throw ('Terminal result sync failed: ' + $runId) }
                }
            }
            if (Test-Path -LiteralPath $donePath) { Write-Output ($runId + ': verified terminal export available'); continue }
        }
        try { $progressText = gcloud storage cat ($prefix + '/progress.json') --project=$($campaign.project) 2>$null }
        catch { Write-Output ($runId + ': progress not published yet'); continue }
        if ($LASTEXITCODE -ne 0) { Write-Output ($runId + ': checkpoint not published yet'); continue }
        $progress = ($progressText -join "`n") | ConvertFrom-Json
        $progressText | Set-Content -LiteralPath (Join-Path $runCache 'progress.json') -Encoding UTF8
        $oldPath = Join-Path $repoDir ('research\evidence\' + $runId + '\snapshot.json')
        $oldCount = if (Test-Path -LiteralPath $oldPath) { (Get-Content -LiteralPath $oldPath -Raw | ConvertFrom-Json).recorded_trials } else { 0 }
        if ($progress.stored -le $oldCount) { continue }
        $localRoster = Join-Path $runDir 'inputs\trials.jsonl'
        if (-not (Test-Path -LiteralPath $localRoster) -and -not (Test-Path -LiteralPath (Join-Path $runCache 'trials.jsonl'))) {
            gcloud storage cp ($prefix + '/inputs/trials.jsonl') (Join-Path $runCache 'trials.jsonl') --project=$($campaign.project)
            if ($LASTEXITCODE -ne 0) { throw ('Cannot retrieve immutable roster: ' + $runId) }
        }
        gcloud storage cp ($prefix + '/checkpoint.sqlite') (Join-Path $runCache 'checkpoint.sqlite') --project=$($campaign.project)
        if ($LASTEXITCODE -ne 0) { throw ('Cannot retrieve checkpoint: ' + $runId) }
        Write-Output ($runId + ': downloaded checkpoint after ' + $progress.stored + ' recorded trials')
    }
    wsl -d Ubuntu --cd /mnt/c/Users/amrit/research-papers/mahurat/auspicious-research --exec /home/amrit/.cache/auspicious-review-fixes-569c7f7/bin/python3 -B scripts/archive_research_evidence.py --results-root /mnt/c/Users/amrit/research-papers/mahurat/auspicious-investors/results --output-root research/evidence --cache-root runs/live-cache
    if ($LASTEXITCODE -ne 0) { throw 'Raw checkpoint integrity/roster verification failed' }
    git -C $repoDir add -- research/evidence
    if ($LASTEXITCODE -ne 0) { throw 'Could not stage local research evidence' }
    git -C $repoDir diff --cached --quiet -- research/evidence
    if ($LASTEXITCODE -eq 1) {
        git -C $repoDir commit --only -m ('Checkpoint verified research generations ' + (Get-Date).ToUniversalTime().ToString('yyyy-MM-dd HH:mm') + ' UTC') -- research/evidence
        if ($LASTEXITCODE -ne 0) { throw 'Local evidence commit failed' }
    } elseif ($LASTEXITCODE -ne 0) { throw 'Could not inspect local evidence changes' }
    Write-Output 'Research checkpoint sync finished. No remote Git push was performed.'
} finally { Stop-Transcript -ErrorAction SilentlyContinue | Out-Null; $syncLock.Dispose() }
