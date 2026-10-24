param([string]$Destination)
$ErrorActionPreference = 'Stop'
$repoDir = Split-Path $PSScriptRoot -Parent
if (-not $Destination) { $Destination = Join-Path $repoDir 'runs\collector-sources' }
New-Item -ItemType Directory -Path $Destination -Force | Out-Null
$campaign = Get-Content -LiteralPath (Join-Path $repoDir 'research\campaign.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$original = '231e0cc14c719cb860b8f7b1f01a7eca11fef9fe'
$pilot = Get-Content -LiteralPath (Join-Path $repoDir 'research\evidence\vertex-flash-pilot-20261023\status.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$revisions = @($pilot.source_revision,$original) + @($campaign.collector_images | ForEach-Object { $_.source_revision })
$entries = @()
foreach ($revision in $revisions) {
    if ($revision -notmatch '^[0-9a-f]{40}$') { throw 'Invalid pinned source revision' }
    $filename = 'collector-' + $revision + '.zip'
    $target = Join-Path $Destination $filename
    if (-not (Test-Path -LiteralPath $target)) {
        # The archived paths reproduce source/materials without duplicating live
        # evidence. Frozen FinQA data are supplied in the main final repository.
        git -C $repoDir archive --format=zip --output=$target $revision auspicious scripts tests data examples cloud Dockerfile pyproject.toml README.md
        if ($LASTEXITCODE -ne 0) { throw ('Cannot archive pinned collector: ' + $revision) }
    }
    $image = if ($revision -eq $original) {
        'us-central1-docker.pkg.dev/mahurat-research-20261022/experiments/runner@sha256:2eb9b55c320e2a1718883ba93142d48ca99dfb2e30e163ef526f7f137136b00c'
    } elseif ($revision -eq $pilot.source_revision) { $pilot.container_image }
    else { ($campaign.collector_images | Where-Object { $_.source_revision -eq $revision }).container_image }
    $entries += @{ revision = $revision; container_image = $image; filename = $filename;
        sha256 = (Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant() }
}
@{ archives = $entries; scope = 'Pinned source paths used for scientific collection; shared frozen FinQA dataset, exact run specs, raw prompts and runtime dependency metadata are in the main repository.' } |
    ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $Destination 'COLLECTOR_SOURCES.json') -Encoding UTF8
Write-Output ('Archived ' + $entries.Count + ' pinned collectors: ' + $Destination)
