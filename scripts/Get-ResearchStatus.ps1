param([switch]$Save)
$ErrorActionPreference = 'Stop'
$repoDir = Split-Path $PSScriptRoot -Parent
$campaign = Get-Content -LiteralPath (Join-Path $repoDir 'research\campaign.json') -Raw | ConvertFrom-Json
# Capture the token in memory only; never print it or write authentication files.
$accessToken = ((gcloud auth print-access-token) -join '').Trim()
if ($LASTEXITCODE -ne 0 -or -not $accessToken) { throw 'Could not authenticate the read-only status check.' }
$requestHeaders = @{Authorization=('Bearer ' + $accessToken)}
$runs = @([PSCustomObject]@{run_id=$campaign.original_run_id; expected_trials=28800}) + @($campaign.runs)
$rows = @()
foreach ($run in $runs) {
    $baseUrl = 'https://storage.googleapis.com/' + $campaign.bucket + '/runs/' + $run.run_id
    $state = $null; $progress = $null
    try { $state = Invoke-RestMethod -Uri ($baseUrl + '/status.json') -Headers $requestHeaders -Method Get } catch { }
    try { $progress = Invoke-RestMethod -Uri ($baseUrl + '/progress.json') -Headers $requestHeaders -Method Get } catch { }
    $localPath = Join-Path $repoDir ('research\evidence\' + $run.run_id + '\snapshot.json')
    $localCount = if (Test-Path -LiteralPath $localPath) { (Get-Content -LiteralPath $localPath -Raw | ConvertFrom-Json).recorded_trials } else { 0 }
    $rows += [PSCustomObject]@{run_id=$run.run_id; cloud_state=$state.state; recorded=$progress.stored; planned=$run.expected_trials;
        valid=$progress.counts.ok; invalid=$progress.counts.invalid; errors=$progress.counts.error; local_git_records=$localCount;
        updated_at=$progress.updated_at; execution=$state.execution}
}
$accessToken = $null; $requestHeaders = $null
if ($Save) {
    @{checked_at_utc=(Get-Date).ToUniversalTime().ToString('o'); runs=$rows; writing_gate='All planned datasets complete and verified before final manuscript'} |
        ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $repoDir 'research\STATUS.json') -Encoding UTF8
}
$rows | Format-Table run_id,cloud_state,recorded,planned,valid,errors,local_git_records -AutoSize
