$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

# Keep pip cache and temporary files inside the project directory.
$env:PIP_CONFIG_FILE = Join-Path $PSScriptRoot "pip.ini"
$env:PIP_CACHE_DIR = Join-Path $PSScriptRoot ".pip-cache"
$env:TMP = Join-Path $PSScriptRoot ".tmp"
$env:TEMP = Join-Path $PSScriptRoot ".tmp"

New-Item -ItemType Directory -Force -Path ".pip-cache" | Out-Null
New-Item -ItemType Directory -Force -Path ".tmp" | Out-Null

function Test-PythonRuntime {
    param([string]$PythonPath)

    if (-not $PythonPath -or -not (Test-Path -LiteralPath $PythonPath)) {
        return $false
    }
    try {
        & $PythonPath -c "import sys" 2>$null
        return $LASTEXITCODE -eq 0
    } catch {
        return $false
    }
}

function Test-AppDependencies {
    param([string]$PythonPath)

    if (-not (Test-PythonRuntime $PythonPath)) {
        return $false
    }
    try {
        & $PythonPath -c "import flask, flask_sqlalchemy, pymysql, PIL" 2>$null
        return $LASTEXITCODE -eq 0
    } catch {
        return $false
    }
}

$existingVenvs = @(
    (Join-Path $PSScriptRoot ".venv"),
    (Join-Path $PSScriptRoot ".venv-local")
)
$venv = $existingVenvs | Where-Object {
    Test-AppDependencies (Join-Path $_ "Scripts\python.exe")
} | Select-Object -First 1

if (-not $venv) {
    $baseCandidates = @(
        (Join-Path (Split-Path $PSScriptRoot -Parent) "nyist_python_secondmall-master\.venv\Scripts\python.exe"),
        (Get-Command python -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -ErrorAction SilentlyContinue)
    )
    $baseCandidates += Get-ChildItem "$env:LOCALAPPDATA\Programs\Python\Python*\python.exe" -ErrorAction SilentlyContinue |
        Select-Object -ExpandProperty FullName
    $basePython = $baseCandidates |
        Where-Object { Test-PythonRuntime $_ } |
        Select-Object -First 1
    if (-not $basePython) {
        throw "Python was not found. Install Python 3.12 or 3.13 and enable Add Python to PATH."
    }

    $venv = if (Test-Path -LiteralPath (Join-Path $PSScriptRoot ".venv")) {
        Join-Path $PSScriptRoot ".venv-local"
    } else {
        Join-Path $PSScriptRoot ".venv"
    }
    Write-Host "Creating local virtual environment at $venv..."
    & $basePython -m venv $venv
}

$python = Join-Path $venv "Scripts\python.exe"
Write-Host "Installing requirements into the local virtual environment..."
& $python -m pip install --upgrade pip
& $python -m pip install -r requirements.txt

Write-Host ""
Write-Host "Done. Start the app with: .\start.ps1"
