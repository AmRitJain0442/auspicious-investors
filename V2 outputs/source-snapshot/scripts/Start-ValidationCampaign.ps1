param([switch]$Smoke, [string[]]$Kind = @('replication','timing','finqa','transfer'))
$ErrorActionPreference = 'Stop'
$repoDir = Split-Path $PSScriptRoot -Parent
$campaign = Get-Content -LiteralPath (Join-Path $repoDir 'research\campaign.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$deployDir = Join-Path $repoDir 'research\logs\deployments'
New-Item -ItemType Directory -Path $deployDir -Force | Out-Null
foreach ($run in $campaign.runs) {
    if ($run.kind -notin $Kind) { continue }
    if ($Smoke -and -not $run.smoke_run_id) { Write-Output ('Preflight reused as documented: ' + $run.run_id); continue }
    $runId = if ($Smoke) { $run.smoke_run_id } else { $run.run_id }
    $jobName = if ($Smoke) { $run.smoke_job_name } else { $run.job_name }
    if ($runId -notmatch '^[a-zA-Z0-9_-]+$' -or $jobName -notmatch '^mahurat-[a-zA-Z0-9-]+$') { throw 'Unexpected campaign identifier' }
    $specPath = Join-Path $repoDir ('research\protocols\runs\' + $runId + '.json')
    $destination = 'gs://' + $campaign.bucket + '/runs/' + $runId + '/run.json'
    gcloud storage cp $specPath $destination --if-generation-match=0 --project=$($campaign.project)
    if ($LASTEXITCODE -ne 0) { throw ('Cannot publish immutable specification: ' + $runId) }
    $argToken = '--args=--bucket,' + $campaign.bucket + ',--run-id,' + $runId
    $memory = if ($run.kind -eq 'timing') { '16Gi' } else { '8Gi' }
    $cpu = if ($run.kind -eq 'timing') { '4' } else { '2' }
    $createArgs = @('run','jobs','create',$jobName,('--image=' + $run.container_image),('--region=' + $campaign.region),
        ('--project=' + $campaign.project),'--tasks=1','--parallelism=1','--max-retries=0','--task-timeout=12h',
        ('--memory=' + $memory),('--cpu=' + $cpu),
        '--service-account=mahurat-runner@mahurat-research-20261022.iam.gserviceaccount.com','--quiet')
    if ($run.kind -eq 'finqa') {
        $createArgs += '--command=python'
        $argToken = '--args=-m,auspicious.finqa_cloud,--bucket,' + $campaign.bucket + ',--run-id,' + $runId
    }
    $createArgs += $argToken
    & gcloud @createArgs
    if ($LASTEXITCODE -ne 0) { throw ('Job creation failed: ' + $jobName) }
    $description = gcloud run jobs describe $jobName --region=$($campaign.region) --project=$($campaign.project) --format=json | ConvertFrom-Json
    if ($LASTEXITCODE -ne 0) { throw 'Cannot verify created job' }
    $container = $description.spec.template.spec.template.spec.containers[0]
    $expectedCount = if ($run.kind -eq 'finqa') { 6 } else { 4 }
    if ($container.args.Count -ne $expectedCount -or $container.args[-1] -ne $runId -or $container.image -ne $run.container_image) {
        throw ('Created job argument or immutable image mismatch: ' + $jobName)
    }
    gcloud run jobs execute $jobName --region=$($campaign.region) --project=$($campaign.project) --async --format=json |
        Set-Content -LiteralPath (Join-Path $deployDir ($runId + '.json')) -Encoding UTF8
    if ($LASTEXITCODE -ne 0) { throw ('Execution submission failed: ' + $jobName) }
    Write-Output ('Submitted ' + $runId + ' on ' + $jobName)
}
