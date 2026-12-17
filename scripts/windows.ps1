$ErrorActionPreference="Stop"
Set-Location (Split-Path $PSScriptRoot)
if (-not (Test-Path .venv\Scripts\python.exe)) { python -m venv .venv }
$py=".\.venv\Scripts\python.exe"
& $py -m pip install -r requirements.txt requests zstandard
if ($LASTEXITCODE) {throw 'pip failed'}
& $py scripts/get.py
if ($LASTEXITCODE) {throw 'CCX install failed'}
& $py -m src.beam
if ($LASTEXITCODE) {throw 'CCX validation failed'}
& $py -m src.pipeline all coarse
