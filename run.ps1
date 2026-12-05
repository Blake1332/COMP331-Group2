# Activate venv if needed
if (-not $env:VIRTUAL_ENV) {
    Write-Host "Activating virtual enviroment..." -ForegroundColor Cyan
    . .\.venv\Scripts\Activate.ps1
}

# Run the detectors/imputors
Write-Host "Importing stream..." -ForegroundColor Cyan
python stream.py @args

# Display report
Write-Host " ===== Report ===== " -ForegroundColor Cyan
python report.py