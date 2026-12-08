# Runs run_mahurat.py for the GLM-5.3 Flash (Sarvam) package with the DPAPI-encrypted key.
# Usage:  .\run_glm.ps1 smoke     |   .\run_glm.ps1 run --cohort boundary   |   .\run_glm.ps1 status
$keyFile = Join-Path $env:USERPROFILE '.mahurat\sarvam_key.dpapi'
if (-not (Test-Path $keyFile)) { throw "No stored key at $keyFile" }
$secure = Get-Content $keyFile | ConvertTo-SecureString
$env:SARVAM_API_KEY = [System.Net.NetworkCredential]::new('', $secure).Password
$env:PYTHONIOENCODING = 'utf-8'
try {
    $folder = Join-Path $PSScriptRoot 'MAHURAT_Handoff_GLM_Sarvam'
    Push-Location $folder
    & (Join-Path $folder '.venv\Scripts\python.exe') -u run_mahurat.py @args
} finally {
    Pop-Location
    Remove-Item Env:\SARVAM_API_KEY -ErrorAction SilentlyContinue
}
