# Create venv if needed
if (-not (Test-Path ".venv")) {
    Write-Host "Creating .venv..."
    python -m venv .\.venv
}

# Activate venv if needed

Write-Host "Activating virtual enviroment..." -ForegroundColor Cyan
. .\.venv\Scripts\Activate.ps1

# Install requirements if new
Write-Host "Checking for required packages..." -ForegroundColor Cyan
$output = pip install --dry-run -r requirements.txt 2>&1 | Out-String

if ( $output -match "Would install" ) {
    Write-Host "Installing missing packages..." -ForegroundColor Cyan
    pip install -r requirements.txt
} else {
    Write-Host "Packages already installed!" -ForegroundColor Green
    exit 0
}

$confirm = pip install --dry-run -r requirements.txt 2>&1 | Out-String

if ( $confirm -match "Would install" ) {
    Write-Host "Install failed, please check requirements." -ForegroundColor Red
    exit 1
} else {
    Write-Host "Packages installed sucessfully!" -ForegroundColor Green
    exit 0
}