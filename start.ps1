$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$env:PIP_CONFIG_FILE = Join-Path $PSScriptRoot "pip.ini"
$env:PIP_CACHE_DIR = Join-Path $PSScriptRoot ".pip-cache"
$env:TMP = Join-Path $PSScriptRoot ".tmp"
$env:TEMP = Join-Path $PSScriptRoot ".tmp"

New-Item -ItemType Directory -Force -Path ".pip-cache" | Out-Null
New-Item -ItemType Directory -Force -Path ".tmp" | Out-Null

$pythonCandidates = @(
    (Join-Path $PSScriptRoot ".venv\Scripts\python.exe"),
    (Join-Path $PSScriptRoot ".venv-local\Scripts\python.exe"),
    (Join-Path (Split-Path $PSScriptRoot -Parent) "nyist_python_secondmall-master\.venv\Scripts\python.exe")
)
$python = $null
foreach ($candidate in $pythonCandidates) {
    if (-not (Test-Path -LiteralPath $candidate)) {
        continue
    }
    $runtimeWorks = $false
    try {
        & $candidate -c "import flask, flask_sqlalchemy, pymysql, PIL" 2>$null
        $runtimeWorks = $LASTEXITCODE -eq 0
    } catch {
        $runtimeWorks = $false
    }
    if ($runtimeWorks) {
        $python = $candidate
        break
    }
}

if (-not $python) {
    throw "No working Python environment was found. Run .\setup.ps1 first."
}

$port = if ($env:FLASK_RUN_PORT) { $env:FLASK_RUN_PORT } else { "5000" }
Write-Host "Starting Second Mall at http://127.0.0.1:$port"
Write-Host "Press Ctrl+C to stop."
& $python app.py
