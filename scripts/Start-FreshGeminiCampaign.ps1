param([switch]$Smoke, [switch]$BaseOnly, [switch]$PermissionOnly)
$ErrorActionPreference = 'Stop'
$repoDir = Split-Path $PSScriptRoot -Parent
$resultDir = Join-Path $repoDir 'V2 results\fresh-gemini-20261105'
$outputDir = Join-Path $repoDir 'V2 outputs\fresh-gemini-20261105'
$campaign = Get-Content -LiteralPath (Join-Path $resultDir 'CAMPAIGN.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$runs = if ($Smoke) { $campaign.smoke_runs } else { $campaign.runs }
if ($BaseOnly -and $PermissionOnly) { throw 'Select base cohorts or permission, not both' }
if ($BaseOnly) { $runs = @($runs | Where-Object { $_.kind -ne 'permission' }) }
if ($PermissionOnly) { $runs = @($runs | Where-Object { $_.kind -eq 'permission' }) }
if (-not $runs) { throw 'No frozen run specifications selected' }
$deployDir = Join-Path $outputDir 'deployments'
New-Item -ItemType Directory -Path $deployDir -Force | Out-Null
foreach ($run in $runs) {
    $runId = $run.run_id
    if ($runId -notmatch '^(check-)?v2-[a-z0-9-]+-20261105$' -or $run.job_name -ne ('mahurat-' + $runId)) { throw 'Unexpected fresh run identity' }
    if ($run.container_image -notmatch '@sha256:[a-f0-9]{64}$') { throw 'Immutable image digest required' }
    $relativeSpec = if ($run.specification_path) { $run.specification_path } else { 'specifications\' + $runId + '\run.json' }
    $specPath = Join-Path $resultDir $relativeSpec
    if ((Get-FileHash -LiteralPath $specPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $run.spec_sha256) { throw 'Frozen specification changed' }
    $destination = 'gs://' + $campaign.bucket + '/runs/' + $runId + '/run.json'
    gcloud storage cp $specPath $destination --if-generation-match=0 --project=$($campaign.project)
    if ($LASTEXITCODE -ne 0) { throw ('Immutable specification upload failed: ' + $runId) }
    $createArgs = @('run','jobs','create',$run.job_name,('--image=' + $run.container_image),
        ('--region=' + $campaign.region),('--project=' + $campaign.project),'--tasks=1','--parallelism=1',
        '--max-retries=0',('--task-timeout=' + $run.task_timeout),('--memory=' + $run.memory),('--cpu=' + $run.cpu),
        '--service-account=mahurat-runner@mahurat-research-20261022.iam.gserviceaccount.com','--quiet')
    if ($run.kind -eq 'finqa') {
        $createArgs += '--command=python'
        $createArgs += ('--args=-m,auspicious.finqa_cloud,--bucket,' + $campaign.bucket + ',--run-id,' + $runId)
    } else {
        $createArgs += ('--args=--bucket,' + $campaign.bucket + ',--run-id,' + $runId)
    }
    & gcloud @createArgs
    if ($LASTEXITCODE -ne 0) { throw ('Job creation failed: ' + $runId) }
    $jobText = gcloud run jobs describe $run.job_name --region=$($campaign.region) --project=$($campaign.project) --format=json
    if ($LASTEXITCODE -ne 0) { throw 'Cannot verify job configuration' }
    $job = ($jobText -join "`n") | ConvertFrom-Json
    $container = $job.spec.template.spec.template.spec.containers[0]
    $expectedCount = if ($run.kind -eq 'finqa') { 6 } else { 4 }
    if ($container.image -ne $run.container_image -or $container.args.Count -ne $expectedCount -or $container.args[-1] -ne $runId) { throw 'Created job differs from the frozen invocation' }
    $execution = gcloud run jobs execute $run.job_name --region=$($campaign.region) --project=$($campaign.project) --async --format=json
    if ($LASTEXITCODE -ne 0) { throw ('Execution submission failed: ' + $runId) }
    [IO.File]::WriteAllText((Join-Path $deployDir ($runId + '.json')), ($execution -join "`n"), (New-Object Text.UTF8Encoding $false))
    Write-Output ('Submitted fresh Gemini collection: ' + $runId + ' (' + $run.expected_trials + ' trials)')
}
