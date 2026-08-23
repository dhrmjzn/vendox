Write-Host "Starting VendoX Platform..." -ForegroundColor Cyan
Set-Location -Path "$PSScriptRoot\backend"

$venvPython = "$PSScriptRoot\.venv\Scripts\python.exe"
if (Test-Path $venvPython) {
    & $venvPython -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
} else {
    python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
}
