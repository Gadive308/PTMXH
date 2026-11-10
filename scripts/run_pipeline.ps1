param([switch]$Collect, [switch]$StartDatabase, [string]$Snapshot)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
$python = Join-Path (Get-Location) '.venv\Scripts\python.exe'
if (!(Test-Path -LiteralPath $python)) { throw 'Create .venv and install requirements first; see README.md.' }
function Run-Step {
    param([Parameter(Mandatory,ValueFromRemainingArguments)][string[]]$Arguments)
    & $python @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Step failed: $Arguments" }
}
if ($Collect) {
    Run-Step @('-m','vnbizgraph.collect','pilot')
    Run-Step @('-m','vnbizgraph.extract','--pilot')
    Run-Step @('-m','vnbizgraph.collect','neighbors','--limit','1000')
    Run-Step @('-m','vnbizgraph.collect','expand','--depth','3','--limit','1500')
    Run-Step @('-m','vnbizgraph.extract')
    Run-Step @('-m','vnbizgraph.collect','neighbors','--limit','1500')
    Run-Step @('-m','vnbizgraph.collect','remainder')
    Run-Step @('scripts/target_expand.py','categories','--depth','5','--limit','4000')
    Run-Step @('scripts/target_expand.py','search','--per-query','150')
    Run-Step @('scripts/target_expand.py','neighbors','--limit','2500')
}
Run-Step @('-m','pytest','-q','--basetemp=.pytest_cache/workspace-tmp','--junitxml=results/tests.xml')
if ($Snapshot) { Run-Step @('scripts/finalize_dataset.py','--snapshot',$Snapshot) }
else { Run-Step @('scripts/finalize_dataset.py') }
Run-Step @('-m','vnbizgraph.audit')
Run-Step @('-m','vnbizgraph.evaluate')
if ($StartDatabase) { Run-Step @('scripts/bootstrap_neo4j.py') }
Run-Step @('-m','vnbizgraph.database')
Run-Step @('-m','vnbizgraph.analysis')
Run-Step @('scripts/build_report.py')
