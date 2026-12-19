$ErrorActionPreference = 'Stop'

$ProjectRoot = $PSScriptRoot
$Python = Join-Path $ProjectRoot '.venv\Scripts\python.exe'
$Streamlit = Join-Path $ProjectRoot '.venv\Scripts\streamlit.exe'
$DataRoot = Join-Path $ProjectRoot 'data'

if (-not (Test-Path -LiteralPath $Streamlit) -or -not (Test-Path -LiteralPath $Python)) {
    throw 'The project virtual environment is missing. Install requirements.txt first.'
}

foreach ($Directory in @('E:\pip-temp', 'E:\pip-cache', $DataRoot, (Join-Path $DataRoot 'hf-cache'), (Join-Path $DataRoot 'torch-cache'), (Join-Path $DataRoot 'xdg-cache'))) {
    New-Item -ItemType Directory -Force -Path $Directory | Out-Null
}
$env:TEMP = 'E:\pip-temp'
$env:TMP = 'E:\pip-temp'
$env:PIP_CACHE_DIR = 'E:\pip-cache'
$env:HF_HOME = Join-Path $DataRoot 'hf-cache'
$env:TORCH_HOME = Join-Path $DataRoot 'torch-cache'
$env:XDG_CACHE_HOME = Join-Path $DataRoot 'xdg-cache'
$env:PYTHONUTF8 = '1'

$AppPort = if ($env:APP_PORT) { $env:APP_PORT } else { '8501' }
$AppHost = if ($env:APP_HOST) { $env:APP_HOST } else { '127.0.0.1' }
$LocalEnv = Join-Path $ProjectRoot '.env'
if ((Test-Path -LiteralPath $LocalEnv) -and (-not $env:APP_PORT -or -not $env:APP_HOST)) {
    foreach ($Line in Get-Content -LiteralPath $LocalEnv) {
        if ($Line -match '^\s*APP_PORT\s*=\s*["'']?([^"''#\s]+)' -and -not $env:APP_PORT) { $AppPort = $Matches[1] }
        if ($Line -match '^\s*APP_HOST\s*=\s*["'']?([^"''#\s]+)' -and -not $env:APP_HOST) { $AppHost = $Matches[1] }
    }
}
if ($AppHost -notin @('localhost', '127.0.0.1', '::1')) {
    throw 'Reality Check is restricted to loopback; APP_HOST must be localhost, 127.0.0.1, or ::1.'
}
Write-Output "Starting Reality Check at http://${AppHost}:${AppPort}"
Write-Output 'This script starts only Streamlit; it does not start or modify Hindsight.'
& $Streamlit run (Join-Path $ProjectRoot 'app.py') --server.address $AppHost --server.port $AppPort --server.headless true --browser.gatherUsageStats false
