param([string[]]$Kind = @('replication','timing','finqa'))
$ErrorActionPreference = 'Stop'
$repoDir = Split-Path $PSScriptRoot -Parent
$workspaceDir = Split-Path $repoDir -Parent
$campaign = Get-Content -LiteralPath (Join-Path $repoDir 'research\campaign.json') -Raw | ConvertFrom-Json
$proofs = @()
foreach ($run in $campaign.runs) {
    if ($run.kind -notin $Kind) { continue }
    $runId = $run.smoke_run_id
    $raw = gcloud storage cat ('gs://' + $campaign.bucket + '/runs/' + $runId + '/status.json') --project=$($campaign.project)
    if ($LASTEXITCODE -ne 0) { throw ('Preflight status missing: ' + $runId) }
    $state = ($raw -join "`n") | ConvertFrom-Json
    $expected = if ($run.kind -eq 'timing') { 8 } else { 2 }
    $recorded = if ($run.kind -eq 'finqa') { $state.summary.recorded } else { $state.summary.stored }
    if ($state.state -ne 'completed' -or $recorded -ne $expected -or $state.summary.counts.ok -ne $expected -or $state.source_revision -ne $run.source_revision) {
        throw ('Preflight not complete with valid response contract: ' + $runId)
    }
    $destination = Join-Path $workspaceDir ('auspicious-investors\results\' + $runId)
    & (Join-Path $PSScriptRoot 'Sync-CloudResults.ps1') -RunId $runId -Project $campaign.project -Bucket $campaign.bucket -Destination $destination
    $verified = Get-Content -LiteralPath (Join-Path $destination 'download-complete.json') -Raw | ConvertFrom-Json
    if (-not $verified.checksums_verified) { throw 'Preflight archive checksums not verified' }
    $proofs += [PSCustomObject]@{run_id=$runId; source_revision=$state.source_revision; spec_sha256=$state.spec_sha256;
        recorded=$recorded; state=$state.state; archive_checksums_verified=$true; execution=$state.execution;
        scientific_accuracy_not_a_launch_criterion=$true}
    Write-Output ('Verified cloud response/archive contract: ' + $runId)
}
$name = 'preflight-' + ($Kind -join '-') + '-verification.json'
$proofs | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $repoDir ('research\logs\' + $name)) -Encoding UTF8
