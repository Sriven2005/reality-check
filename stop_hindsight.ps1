$ErrorActionPreference = 'Stop'

$ProjectRoot = $PSScriptRoot
$DataRoot = Join-Path $ProjectRoot 'data'
$LogRoot = Join-Path $ProjectRoot 'logs'
$env:PG0_HOME = Join-Path $DataRoot 'hindsight-pg0\home'
$env:PG0_INSTALLATION_DIR = Join-Path $DataRoot 'hindsight-pg0\installation'
$Pg0 = Join-Path $ProjectRoot '.venv\Lib\site-packages\pg0\bin\pg0.exe'
$PidFile = Join-Path $DataRoot 'hindsight-api.pid'

if (-not (Test-Path -LiteralPath $Pg0)) {
    throw 'The bundled pg0 executable is missing from the project virtual environment.'
}

# Stop and checkpoint PostgreSQL first; the API then has no database connection.
$StopOutput = & $Pg0 stop --name hindsight --timeout 30 2>&1
$StopCode = $LASTEXITCODE
if ($StopCode -ne 0) {
    $Info = & $Pg0 info --name hindsight --output json 2>$null
    $Instance = $null
    try { $Instance = $Info | ConvertFrom-Json } catch { }
    if ($Instance -and $Instance.running) {
        throw 'pg0 did not stop cleanly. The API process was left untouched.'
    }
}

if (Test-Path -LiteralPath $PidFile) {
    $ApiPid = 0
    if ([int]::TryParse((Get-Content -LiteralPath $PidFile -Raw), [ref]$ApiPid)) {
        $ApiProcess = Get-Process -Id $ApiPid -ErrorAction SilentlyContinue
        if ($ApiProcess) {
            # The database is already cleanly stopped; terminate this saved API process tree.
            taskkill.exe /PID $ApiPid /T /F 2>$null | Out-Null
        }
    }
    Remove-Item -LiteralPath $PidFile -Force -ErrorAction SilentlyContinue
}

Start-Sleep -Seconds 1

# Mask the generated pg0 connection credential if a lower-level warning logged a URI.
foreach ($Log in Get-ChildItem -LiteralPath $LogRoot -File -Filter 'hindsight-api*.log' -ErrorAction SilentlyContinue) {
    $Text = Get-Content -LiteralPath $Log.FullName -Raw
    $Text = [regex]::Replace($Text, '(?i)(postgres(?:ql)?://[^:\s/]+:)[^@\s]+@', '$1<redacted>@')
    $Text = [regex]::Replace($Text, '(?i)(gsk_)[A-Za-z0-9_-]+', '$1<redacted>')
    [IO.File]::WriteAllText($Log.FullName, $Text)
}

$ApiListener = Get-NetTCPConnection -State Listen -LocalPort 8888 -ErrorAction SilentlyContinue
$DbListener = Get-NetTCPConnection -State Listen -LocalPort 5432 -ErrorAction SilentlyContinue
if ($ApiListener -or $DbListener) {
    throw 'A listener remains after stop. Inspect task-started processes before continuing.'
}

Write-Output 'Hindsight API process stopped; pg0 shutdown completed or was already stopped.'
