param([string]$Python = 'python')
$ErrorActionPreference = 'Stop'
function Invoke-Checked([string]$Program, [string[]]$Arguments) {
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Program failed (exit $LASTEXITCODE)." }
}
$venv = Join-Path $PSScriptRoot '.venv'
$exe = Join-Path $venv 'Scripts\python.exe'
Write-Host 'Checking Python 3.14 x64 and Node.js 24.15+ (24.x).'
$probe = 'import sys; sys.exit(int(sys.version_info[:2] != (3, 14) or sys.maxsize <= 2**32))'
if (-not (Test-Path -LiteralPath $exe)) {
    Invoke-Checked $Python @('-c', $probe)
    Invoke-Checked $Python @('-m', 'venv', $venv)
}
Invoke-Checked $exe @('-c', $probe)
$lock = Join-Path $PSScriptRoot 'requirements.lock.txt'
Write-Host 'Checking pinned Python packages; pip downloads missing packages into .venv.'
Invoke-Checked $exe @('-m', 'pip', 'install', '--disable-pip-version-check', '-r', $lock)
Invoke-Checked $exe @('-m', 'pip', 'check')
if (-not (Get-Command node -ErrorAction SilentlyContinue) -or -not (Get-Command npm.cmd -ErrorAction SilentlyContinue)) {
    throw 'Install Node.js 24 LTS with npm, then reopen PowerShell.'
}
Invoke-Checked 'node' @('-e', 'const [m,n]=process.versions.node.split(String.fromCharCode(46)).map(Number); process.exit(m>24 || (m===24 && n>=15) ? 0 : 1)')
Invoke-Checked 'npm.cmd' @('--version')
Push-Location -LiteralPath (Join-Path $PSScriptRoot 'frontend')
try {
    $stamp = 'node_modules/.vnbizgraph-lock'
    $hash = (Get-FileHash -LiteralPath 'package-lock.json').Hash
    if (-not (Test-Path -LiteralPath $stamp) -or (Get-Content -LiteralPath $stamp -Raw).Trim() -ne $hash -or -not (Test-Path 'node_modules/.bin/vite.cmd')) {
        Write-Host 'Installing frontend dependencies from package-lock.json (npm ci).'
        Invoke-Checked 'npm.cmd' @('ci', '--no-audit', '--no-fund')
        Set-Content -LiteralPath $stamp -Value $hash
    }
    Invoke-Checked 'npm.cmd' @('run', 'build')
} finally { Pop-Location }
Invoke-Checked $exe @((Join-Path $PSScriptRoot 'scripts\launcher.py'), 'setup')
