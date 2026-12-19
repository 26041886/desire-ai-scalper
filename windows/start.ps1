Set-Location (Split-Path -Parent $PSScriptRoot)
if (!(Test-Path ".venv")) { py -m venv .venv }
. .venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
if (!(Test-Path ".env")) { Copy-Item .env.example .env; Write-Host "Edit .env before continuing." -ForegroundColor Yellow; exit }
uvicorn backend.main:app --host 127.0.0.1 --port 8000
