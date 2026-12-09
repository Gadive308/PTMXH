$ErrorActionPreference = 'Stop'
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) { throw 'Local Python environment is missing. Run Setup.ps1.' }
& $python (Join-Path $PSScriptRoot 'scripts\launcher.py') stop
exit $LASTEXITCODE
