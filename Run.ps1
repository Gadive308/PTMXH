param([switch]$NoBrowser)
$ErrorActionPreference = 'Stop'
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) { throw 'Run Setup.ps1 first.' }
$options = @()
if ($NoBrowser) { $options += '--no-browser' }
& $python (Join-Path $PSScriptRoot 'scripts\launcher.py') run @options
exit $LASTEXITCODE
