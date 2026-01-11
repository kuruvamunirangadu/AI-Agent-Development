Param(
    [switch]$NoOpenBrowser
)

$ErrorActionPreference = 'Stop'

Write-Host "Checking for Python..."
$py = Get-Command python -ErrorAction SilentlyContinue
if (-not $py) {
    Write-Error "Python is not installed or not on PATH. Install Python 3.11+ and try again."
    exit 1
}

$envFile = Join-Path $PSScriptRoot "..\.env"
$envExample = Join-Path $PSScriptRoot "..\.env.example"
Set-Location (Join-Path $PSScriptRoot "..")

if (-not (Test-Path $envFile)) {
    if (Test-Path $envExample) {
        Copy-Item $envExample $envFile
        Write-Host ".env created from .env.example. Edit the file to add real secrets before deploying to Azure."
    } else {
        New-Item -Path $envFile -ItemType File -Force | Out-Null
        Write-Host "Created empty .env file. Please populate required variables."
    }
}

$venvPath = Join-Path $PWD ".venv"
if (-not (Test-Path $venvPath)) {
    Write-Host "Creating virtual environment (.venv)..."
    python -m venv .venv
}

$pip = Join-Path $venvPath "Scripts\pip.exe"
if (-not (Test-Path $pip)) {
    Write-Host "pip not found in venv; falling back to system pip."
    $pip = "pip"
}

Write-Host "Installing Python dependencies from requirements.txt (this may take a minute)..."
& $pip install --upgrade pip
& $pip install -r requirements.txt

$pythonExe = Join-Path $venvPath "Scripts\python.exe"
if (-not (Test-Path $pythonExe)) {
    Write-Error "Python executable not found in venv. Aborting."
    exit 1
}

Write-Host "Starting FastAPI (uvicorn) on http://127.0.0.1:8000"
& $pythonExe -m uvicorn src.server:app --reload --port 8000
