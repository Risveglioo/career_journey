$ErrorActionPreference = "Stop"

$project = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location -LiteralPath $project

$port = 8501
$env:UV_CACHE_DIR = Join-Path $project ".uv-cache"
$python = Join-Path $project ".venv\Scripts\python.exe"
$entrypoint = Join-Path $project "app.py"

# Keep this script compatible with Windows PowerShell 5.1.
$listeners = @(Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue)
if ($listeners.Count -gt 0) {
    Write-Host "Career OS is already running at http://localhost:$port" -ForegroundColor Green
    Start-Process "http://localhost:$port"
    exit 0
}

try {
    $uv = (Get-Command uv -ErrorAction Stop).Source

    if (-not (Test-Path -LiteralPath $python)) {
        Write-Host "Creating the Python 3.12 environment..." -ForegroundColor Cyan
        & $uv venv --python 3.12
        if ($LASTEXITCODE -ne 0) {
            throw "Failed to create the Python environment."
        }
    }

    & $python -c "import streamlit, career_os_bridge" 2>$null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Installing or updating web dependencies..." -ForegroundColor Cyan
        & $uv pip install -e .
        if ($LASTEXITCODE -ne 0) {
            throw "Failed to install web dependencies."
        }
    }

    Write-Host "Starting Career OS web v0.2..." -ForegroundColor Cyan
    Write-Host "Open http://localhost:$port"
    & $python -m streamlit run $entrypoint --server.port=$port
}
catch {
    Write-Host "Startup failed: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "Keep this window open so the error can be inspected." -ForegroundColor Yellow
    Read-Host "Press Enter to exit"
    exit 1
}
