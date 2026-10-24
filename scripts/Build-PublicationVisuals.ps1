param(
    [switch]$SkipPlots,
    [string]$WslPython = '/home/amrit/.cache/auspicious-review-fixes-569c7f7/bin/python3',
    [string]$WslDistro = 'Ubuntu'
)
$ErrorActionPreference = 'Stop'
$repoDir = Split-Path $PSScriptRoot -Parent
$python = $WslPython
$wslRepo = (& wsl -d $WslDistro --exec wslpath -a $repoDir).Trim()
if ($LASTEXITCODE -ne 0) { throw 'Could not resolve repository path in WSL' }
$tex = Join-Path $env:LOCALAPPDATA 'Programs\MiKTeX\miktex\bin\x64\pdflatex.exe'
if (-not $SkipPlots) {
    wsl -d $WslDistro --cd $wslRepo --exec $python -B scripts/plot_validation_campaign.py
    if ($LASTEXITCODE -ne 0) { throw 'Scientific figure export failed' }
}
wsl -d $WslDistro --cd $wslRepo --exec $python -B scripts/build_publication_visuals.py
if ($LASTEXITCODE -ne 0) { throw 'Vector visual source generation failed' }
$outputDir = Join-Path $repoDir 'runs\publication-diagrams'
New-Item -ItemType Directory -Path $outputDir -Force | Out-Null
Push-Location (Join-Path $repoDir 'research\paper')
try {
    foreach ($name in @('13_study_design','14_baseline_comparison')) {
        $source = '..\figures\diagrams\' + $name + '.tex'
        $log = Join-Path $outputDir ($name + '-compile.txt')
        & $tex --disable-installer -interaction=nonstopmode -halt-on-error -file-line-error ('--output-directory=' + $outputDir) $source *> $log
        if ($LASTEXITCODE -ne 0) { Get-Content -LiteralPath $log -Tail 35; throw ('TeX diagram compilation failed: ' + $name) }
    }
} finally { Pop-Location }
wsl -d $WslDistro --cd $wslRepo --exec $python -B scripts/build_publication_visuals.py --finalize
if ($LASTEXITCODE -ne 0) { throw 'Compiled visual verification/book assembly failed' }
