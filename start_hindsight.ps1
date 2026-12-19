$ErrorActionPreference = 'Stop'

$ProjectRoot = $PSScriptRoot
$DataRoot = Join-Path $ProjectRoot 'data'
$LogRoot = Join-Path $ProjectRoot 'logs'
$Pg0Home = Join-Path $DataRoot 'hindsight-pg0\home'
$Pg0Installation = Join-Path $DataRoot 'hindsight-pg0\installation'
$Python = Join-Path $ProjectRoot '.venv\Scripts\python.exe'
$Api = Join-Path $ProjectRoot '.venv\Scripts\hindsight-api.exe'
$PidFile = Join-Path $DataRoot 'hindsight-api.pid'

foreach ($Directory in @(
    $DataRoot,
    $LogRoot,
    $Pg0Home,
    $Pg0Installation,
    (Join-Path $DataRoot 'hf-cache'),
    (Join-Path $DataRoot 'torch-cache'),
    (Join-Path $DataRoot 'xdg-cache'),
    'E:\pip-temp',
    'E:\pip-cache'
)) {
    New-Item -ItemType Directory -Force -Path $Directory | Out-Null
}

if (-not (Test-Path -LiteralPath $Python) -or -not (Test-Path -LiteralPath $Api)) {
    throw 'The project virtual environment is missing. Install requirements.txt first.'
}

$ExistingListener = Get-NetTCPConnection -State Listen -LocalPort 8888 -ErrorAction SilentlyContinue
if ($ExistingListener) {
    throw 'Port 8888 is already listening. Stop the existing Hindsight service before starting another.'
}

$env:TEMP = 'E:\pip-temp'
$env:TMP = 'E:\pip-temp'
$env:PIP_CACHE_DIR = 'E:\pip-cache'
$env:HF_HOME = Join-Path $DataRoot 'hf-cache'
$env:TORCH_HOME = Join-Path $DataRoot 'torch-cache'
$env:XDG_CACHE_HOME = Join-Path $DataRoot 'xdg-cache'
$env:PG0_HOME = $Pg0Home
$env:PG0_INSTALLATION_DIR = $Pg0Installation
$env:HINDSIGHT_API_DATABASE_URL = 'pg0'
$env:HINDSIGHT_API_HOST = '127.0.0.1'
$env:HINDSIGHT_API_PORT = '8888'
$env:HINDSIGHT_API_LOG_LEVEL = 'warning'
$env:PYTHONUTF8 = '1'
$env:PYTHONIOENCODING = 'utf-8'

# In the absence of a local .env, real Hindsight retain/recall still works in
# chunk mode. A configured .env is loaded by Hindsight and can override this.
if (-not (Test-Path -LiteralPath (Join-Path $ProjectRoot '.env'))) {
    $env:HINDSIGHT_API_LLM_PROVIDER = 'none'
}

$StdoutLog = Join-Path $LogRoot 'hindsight-api.stdout.log'
$StderrLog = Join-Path $LogRoot 'hindsight-api.stderr.log'
$Process = Start-Process `
    -FilePath $Api `
    -ArgumentList @('--host', '127.0.0.1', '--port', '8888', '--log-level', 'warning', '--no-access-log') `
    -WorkingDirectory $ProjectRoot `
    -PassThru `
    -WindowStyle Hidden `
    -RedirectStandardOutput $StdoutLog `
    -RedirectStandardError $StderrLog

Set-Content -LiteralPath $PidFile -Value $Process.Id -NoNewline

$Healthy = $false
for ($Attempt = 0; $Attempt -lt 90; $Attempt++) {
    if ($Process.HasExited) {
        Remove-Item -LiteralPath $PidFile -Force -ErrorAction SilentlyContinue
        throw "Hindsight exited during startup. Review the redacted logs in $LogRoot."
    }
    try {
        $Health = Invoke-RestMethod -Uri 'http://127.0.0.1:8888/health' -TimeoutSec 3
        if ($Health.status -eq 'healthy' -and $Health.database -eq 'connected') {
            $Healthy = $true
            break
        }
    } catch {
        Start-Sleep -Seconds 2
    }
}

if (-not $Healthy) {
    $Pg0 = Join-Path $ProjectRoot '.venv\Lib\site-packages\pg0\bin\pg0.exe'
    if (Test-Path -LiteralPath $Pg0) {
        & $Pg0 stop --name hindsight --timeout 30 2>$null | Out-Null
    }
    taskkill.exe /PID $Process.Id /T /F 2>$null | Out-Null
    Remove-Item -LiteralPath $PidFile -Force -ErrorAction SilentlyContinue
    throw "Hindsight did not become healthy within 180 seconds. Review logs in $LogRoot."
}

Write-Output "Hindsight is healthy at http://127.0.0.1:8888 (PID $($Process.Id))."
Write-Output "pg0 home: $Pg0Home"
Write-Output "pg0 installation: $Pg0Installation"
Write-Output "Logs: $LogRoot"
