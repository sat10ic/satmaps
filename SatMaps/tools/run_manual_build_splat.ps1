<#
.SYNOPSIS
    SatMaps manual production build — splat-safe form of tools\run_manual_build.ps1.

.DESCRIPTION
    run_manual_build.ps1 binds its arguments with [Parameter(ValueFromRemainingArguments)]
    on a PowerShell script parameter. That binding runs BEFORE the value is forwarded,
    so builder flags that collide with PowerShell COMMON parameters are consumed by the
    wrapper and never reach build_theme_matrix.py:

        run_manual_build.ps1 --out X --file Y
          -> "parameter name 'out' is ambiguous. Possible matches include:
              -OutVariable -OutBuffer"                      (exit 1, nothing built)

    The same call with an array splat is worse: argparse then receives a truncated
    argv and exits with its usage banner (observed 2026-10-10, build_s14c_dec113c).

    This script takes NO parameters. The caller passes builder arguments through the
    environment variable SATMAPS_BUILD_ARGS (a JSON array of strings), so no argument
    ever passes through PowerShell's own parser on its way to the builder. The lease
    semantics are byte-for-byte the same as run_manual_build.ps1 (DEC-068):
    fail-closed on a held lease, automatic release on process exit.

.EXAMPLE
    SATMAPS_BUILD_ARGS='["--no-history","--no-persist","--out",
      "views/staging/x.html","--file","..\\data\\bhavcopy\\sec_bhavdata_full_07102026.csv"]'
    powershell -NoProfile -ExecutionPolicy Bypass -File tools\run_manual_build_splat.ps1

.NOTES
    Windows PowerShell 5.1 compatible.
    Attribution: attr-satmaps-s14c-dec113-20261010-001
#>
[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot

$LeasePath = Join-Path $RepoRoot 'logs\producer_lease.lock'
$MetaPath = Join-Path $RepoRoot 'logs\producer_lease.holder.json'
. (Join-Path $RepoRoot 'tools\producer_lease.ps1')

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

$raw = $env:SATMAPS_BUILD_ARGS
if (-not $raw) {
    Write-Host 'FATAL: SATMAPS_BUILD_ARGS is empty. Pass the builder arguments as a JSON array, e.g.'
    Write-Host '  SATMAPS_BUILD_ARGS=''["--no-persist","--out","views/staging/x.html"]'''
    exit 2
}
try {
    $BuildArgs = ConvertFrom-Json -InputObject $raw
} catch {
    Write-Host ("FATAL: SATMAPS_BUILD_ARGS is not valid JSON: " + $_.Exception.Message)
    exit 2
}
if (-not $BuildArgs -or $BuildArgs.Count -eq 0) {
    Write-Host 'FATAL: SATMAPS_BUILD_ARGS parsed to an empty argument list.'
    exit 2
}
# Every element must be a string; ConvertFrom-Json gives strings for JSON strings.
foreach ($a in $BuildArgs) {
    if ($a -isnot [string]) {
        Write-Host 'FATAL: every SATMAPS_BUILD_ARGS element must be a JSON string.'
        exit 2
    }
}

$lease = Open-SatMapsProducerLease -LeasePath $LeasePath -MetaPath $MetaPath -Label 'run_manual_build_splat'
if (-not $lease.Ok) {
    Write-Host "FATAL: producer lease is held by another process ($($lease.Reason))."
    Write-Host 'Fail-closed refusal (DEC-068): nothing was built.'
    exit 3
}
Write-Host "Producer lease acquired: $LeasePath (pid=$PID, label=run_manual_build_splat)"

$Builder = Join-Path $RepoRoot 'build_theme_matrix.py'
Write-Host ("cmd: `"$Py`" -u `"$Builder`" " + ($BuildArgs -join ' '))
& $Py -u $Builder @BuildArgs
$buildExit = $LASTEXITCODE

Close-SatMapsProducerLease -Lease $lease
Write-Host "Producer lease released. build exit=$buildExit"
exit $buildExit