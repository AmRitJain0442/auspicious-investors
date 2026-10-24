param(
    [switch]$SkipFigures,
    [string]$WslPython = '/home/amrit/.cache/auspicious-review-fixes-569c7f7/bin/python3',
    [string]$WslDistro = 'Ubuntu'
)
$ErrorActionPreference = 'Stop'
$repoDir = Split-Path $PSScriptRoot -Parent
$python = $WslPython
$wslRepo = (& wsl -d $WslDistro --exec wslpath -a $repoDir).Trim()
if ($LASTEXITCODE -ne 0) { throw 'Could not resolve repository path in WSL' }
$tex = Join-Path $env:LOCALAPPDATA 'Programs\MiKTeX\miktex\bin\x64\pdflatex.exe'
Push-Location $repoDir
try {
    if (-not $SkipFigures) {
        & (Join-Path $PSScriptRoot 'Build-PublicationVisuals.ps1') -WslPython $WslPython -WslDistro $WslDistro
    }
    wsl -d $WslDistro --cd $wslRepo --exec $python -B scripts/verify_paper_claims.py
    if ($LASTEXITCODE -ne 0) { throw 'Numeric claim verification failed' }
    Push-Location (Join-Path $repoDir 'research\paper')
    try {
        foreach ($pass in 1..2) {
            $log = Join-Path $repoDir ('runs\two-column-compile-' + $pass + '.txt')
            & $tex --disable-installer -interaction=nonstopmode -halt-on-error -file-line-error -jobname=Mahurat_Paper paper.tex *> $log
            if ($LASTEXITCODE -ne 0) {
                Get-Content -LiteralPath $log -Tail 30
                throw 'Manuscript compilation failed'
            }
        }
        $warnings = Select-String -LiteralPath Mahurat_Paper.log -CaseSensitive -Pattern 'Overfull|undefined|Missing character|Warning|^!'
        if ($warnings) { $warnings; throw 'Resolve TeX layout or reference warnings before delivery' }
    } finally { Pop-Location }
    Write-Host 'Built the two-column manuscript. Inspect current pages and record visual review before final validation.'
} finally { Pop-Location }
