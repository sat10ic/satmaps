<#
.SYNOPSIS
    SatMaps manual production-build wrapper - runs build_theme_matrix.py UNDER the
    shared producer lease (DEC-068), so a manual build can never collide with the
    scheduled nightly or another manual producer.

.DESCRIPTION
    The documented nightly route (run_nightly.ps1) holds the shared lease itself.
    Manual DIRECT builds of the market map (build_theme_matrix.py invoked by hand)
    are the second producer class DEC-068 found unprotected: this wrapper is the
    leased entry point for them.

    Usage:
      powershell -NoProfile -ExecutionPolicy Bypass -File tools\run_manual_build.ps1 [build_theme_matrix.py args...]
      e.g.  ... run_manual_build.ps1 --no-history --no-persist
      e.g.  ... run_manual_build.ps1 --file ..\data\bhavcopy\sec_bhavdata_full_DDMMYYYY.csv --out views\staging\x.html

    Semantics:
      * lease conflict  -> exit 3, NOTHING is built (fail-closed);
      * build failure   -> exit = build's exit code;
      * release is automatic on process exit (OS handle close); the explicit
        close only removes the holder metadata.

.NOTES
    Windows PowerShell 5.1 compatible. Attribution: attr-satmaps-s26-nightly-20261004-sub01
#>
[CmdletBinding()]
param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$BuildArgs
)

$ErrorActionPreference = 'Stop'
$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot

$LeasePath = Join-Path $RepoRoot 'logs\producer_lease.lock'
$MetaPath = Join-Path $RepoRoot 'logs\producer_lease.holder.json'
. (Join-Path $RepoRoot 'tools\producer_lease.ps1')

# Interpreter resolution mirrors run_nightly.ps1: Python314 preferred, and a
# candidate is rejected unless pandas + pyarrow import (Python312 lacks pyarrow
# and silently drops parquet history).
$PyCandidates = @(
    'C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe',
    'C:\Users\satta\AppData\Local\Programs\Python\Python312\python.exe'
)
function Test-PyDeps {
    param([string]$PyExe)
    if (-not (Test-Path $PyExe)) { return $false }
    & $PyExe -c "import pandas, pyarrow" 2>$null 1>$null
    return ($LASTEXITCODE -eq 0)
}
$Py = $null
foreach ($cand in $PyCandidates) {
    if (Test-PyDeps $cand) { $Py = $cand; break }
}
if (-not $Py) {
    Write-Host 'FATAL: no candidate Python interpreter has both pandas and pyarrow.'
    exit 1
}
$env:PYTHONIOENCODING = 'utf-8'

$lease = Open-SatMapsProducerLease -LeasePath $LeasePath -MetaPath $MetaPath -Label 'run_manual_build'
if (-not $lease.Ok) {
    Write-Host "FATAL: producer lease is held by another process ($($lease.Reason))."
    Write-Host 'Fail-closed refusal (DEC-068): nothing was built.'
    exit 3
}
Write-Host "Producer lease acquired: $LeasePath (pid=$PID, label=run_manual_build)"

$Builder = Join-Path $RepoRoot 'build_theme_matrix.py'
Write-Host ("cmd: `"$Py`" -u `"$Builder`" " + ($BuildArgs -join ' '))
& $Py -u $Builder @BuildArgs
$buildExit = $LASTEXITCODE

Close-SatMapsProducerLease -Lease $lease
Write-Host "Producer lease released. build exit=$buildExit"
exit $buildExit
