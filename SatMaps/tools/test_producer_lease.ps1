<#
.SYNOPSIS
    S-26 producer-lease tests (DEC-068): fail-closed concurrent invocation +
    failure-safe release + sequential reacquire, against the REAL lease module and
    the REAL run_nightly.ps1 refusal path.

.DESCRIPTION
    Scenarios:
      T1 in-process acquire -> status held -> release -> status free
      T2 concurrent: a live holder blocks (a) a lease probe and (b) run_nightly.ps1
         -LeaseProbe, both with fail-closed exit 3 (the production refusal path)
      T3 failure-safe release: kill the holder -Force; the next probe acquires
         immediately (OS closed the handle; no stale-lock deadlock)
      T4 stale holder metadata after a kill is reported by -Status and cleaned by
         the next successful acquire
      T5 two simultaneous acquirers: exactly one wins, the loser fails closed
      T6 sequential reacquire after release works; run_nightly.ps1 -LeaseProbe
         exits 0 when the lease is free

    Prints one PASS/FAIL line per check; exit 1 if any check fails.
    Read-only toward product data: only logs\producer_lease.* and the nightly log
    are touched. Attribution: attr-satmaps-s26-nightly-20261004-sub01
#>
$ErrorActionPreference = 'Stop'
$RepoRoot = Split-Path -Parent $PSScriptRoot
$LeaseScript = Join-Path $RepoRoot 'tools\producer_lease.ps1'
$Nightly = Join-Path $RepoRoot 'run_nightly.ps1'
$LeasePath = Join-Path $RepoRoot 'logs\producer_lease.lock'
$MetaPath = Join-Path $RepoRoot 'logs\producer_lease.holder.json'
$OutDir = Join-Path $RepoRoot 'views\audit\s26'
if (-not (Test-Path $OutDir)) { New-Item -ItemType Directory -Path $OutDir -Force | Out-Null }

. $LeaseScript  # functions only

$script:Passed = 0
$script:Failed = 0
function Check([string]$name, [bool]$cond, [string]$detail = '') {
    if ($cond) {
        $script:Passed = $script:Passed + 1
        Write-Host ("PASS {0}" -f $name)
    } else {
        $script:Failed = $script:Failed + 1
        Write-Host ("FAIL {0}  [{1}]" -f $name, $detail)
    }
}
function Invoke-Cli([string]$file, [string[]]$argList, [string]$outFile) {
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $file @argList 2>&1 |
        Tee-Object -FilePath $outFile | Out-Null
    return $LASTEXITCODE
}
function Wait-LeaseHeld([int]$timeoutSec) {
    $deadline = (Get-Date).AddSeconds($timeoutSec)
    while ((Get-Date) -lt $deadline) {
        $st = Get-SatMapsProducerLeaseStatus -LeasePath $LeasePath -MetaPath $MetaPath
        if ($st.Held) { return $true }
        Start-Sleep -Milliseconds 400
    }
    return $false
}

Write-Host "=== S-26 producer-lease tests ==="
Write-Host "repo: $RepoRoot"
Write-Host "lease: $LeasePath"

# --- T1: in-process lifecycle -------------------------------------------------
$st0 = Get-SatMapsProducerLeaseStatus -LeasePath $LeasePath -MetaPath $MetaPath
Check 'T1.0 status free before any holder' (-not $st0.Held)
$lease1 = Open-SatMapsProducerLease -LeasePath $LeasePath -MetaPath $MetaPath -Label 'test_t1'
Check 'T1.1 acquire succeeds when free' ($lease1.Ok)
$st1 = Get-SatMapsProducerLeaseStatus -LeasePath $LeasePath -MetaPath $MetaPath
Check 'T1.2 status reports held while acquired' ($st1.Held)
Close-SatMapsProducerLease -Lease $lease1
$st2 = Get-SatMapsProducerLeaseStatus -LeasePath $LeasePath -MetaPath $MetaPath
Check 'T1.3 status free after release' (-not $st2.Held)

# --- T2: concurrent holder blocks probe + run_nightly -------------------------
$holderOut = Join-Path $OutDir 'lease_t2_holder_stdout.txt'
$holder = Start-Process -FilePath 'powershell.exe' `
    -ArgumentList @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $LeaseScript,
                    '-Acquire', '-HoldSeconds', '40', '-Label', 'test_t2_holder') `
    -PassThru -WindowStyle Hidden -RedirectStandardOutput $holderOut -RedirectStandardError ($holderOut + '.err')
$held = Wait-LeaseHeld 15
Check 'T2.1 holder acquired the lease' $held
$rcProbe = Invoke-Cli $LeaseScript @('-Probe') (Join-Path $OutDir 'lease_t2_probe_stdout.txt')
Check 'T2.2 lease probe fails closed (exit 3) while held' ($rcProbe -eq 3) "rc=$rcProbe"
$rcNightly = Invoke-Cli $Nightly @('-LeaseProbe') (Join-Path $OutDir 'lease_t2_nightly_stdout.txt')
Check 'T2.3 run_nightly.ps1 -LeaseProbe refuses (exit 3) while held' ($rcNightly -eq 3) "rc=$rcNightly"
$nightlyTxt = Get-Content (Join-Path $OutDir 'lease_t2_nightly_stdout.txt') -Raw
Check 'T2.4 refusal message names the lease + fail-closed' ($nightlyTxt -match 'producer lease is held' -and $nightlyTxt -match 'Fail-closed|fail-closed|ABORTED')

# --- T3: failure-safe release (kill -Force) -----------------------------------
Stop-Process -Id $holder.Id -Force
Start-Sleep -Seconds 1
$st3 = Get-SatMapsProducerLeaseStatus -LeasePath $LeasePath -MetaPath $MetaPath
Check 'T3.1 status free immediately after holder killed (OS released the handle)' (-not $st3.Held)
$st3b = Get-SatMapsProducerLeaseStatus -LeasePath $LeasePath -MetaPath $MetaPath
Check 'T3.2 stale holder metadata reported after the kill' ($st3b.MetaStale)
$rcProbe2 = Invoke-Cli $LeaseScript @('-Probe') (Join-Path $OutDir 'lease_t3_probe_stdout.txt')
Check 'T3.3 probe acquires immediately after the kill (no stale-lock deadlock)' ($rcProbe2 -eq 0) "rc=$rcProbe2"
$st3c = Get-SatMapsProducerLeaseStatus -LeasePath $LeasePath -MetaPath $MetaPath
Check 'T3.4 status free after T3 probe released' (-not $st3c.Held)

# --- T5: two simultaneous acquirers - exactly one wins ------------------------
$aOut = Join-Path $OutDir 'lease_t5_a_stdout.txt'
$bOut = Join-Path $OutDir 'lease_t5_b_stdout.txt'
$a = Start-Process -FilePath 'powershell.exe' `
    -ArgumentList @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $LeaseScript,
                    '-Acquire', '-HoldSeconds', '12', '-Label', 'test_t5_a') `
    -PassThru -WindowStyle Hidden -RedirectStandardOutput $aOut -RedirectStandardError ($aOut + '.err')
$b = Start-Process -FilePath 'powershell.exe' `
    -ArgumentList @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $LeaseScript,
                    '-Acquire', '-HoldSeconds', '12', '-Label', 'test_t5_b') `
    -PassThru -WindowStyle Hidden -RedirectStandardOutput $bOut -RedirectStandardError ($bOut + '.err')
$held5 = Wait-LeaseHeld 15
Check 'T5.1 one of the two racers acquired the lease' $held5
$rcProbe5 = Invoke-Cli $LeaseScript @('-Probe') (Join-Path $OutDir 'lease_t5_probe_stdout.txt')
Check 'T5.2 probe fails closed (exit 3) while a racer holds' ($rcProbe5 -eq 3) "rc=$rcProbe5"
# kill the winner via its metadata pid
$winnerPid = $null
try { $winnerPid = (Get-Content $MetaPath -Raw | ConvertFrom-Json).pid } catch { }
Check 'T5.3 holder metadata names a pid' ($null -ne $winnerPid)
if ($winnerPid) { Stop-Process -Id ([int]$winnerPid) -Force -ErrorAction SilentlyContinue }
Start-Sleep -Seconds 1
$a.WaitForExit(20000) | Out-Null
$b.WaitForExit(20000) | Out-Null
$aTxt = ''
$bTxt = ''
try { $aTxt = Get-Content $aOut -Raw } catch { }
try { $bTxt = Get-Content $bOut -Raw } catch { }
$acqCount = 0
if ($aTxt -match 'LEASE ACQUIRED') { $acqCount = $acqCount + 1 }
if ($bTxt -match 'LEASE ACQUIRED') { $acqCount = $acqCount + 1 }
$conCount = 0
if ($aTxt -match 'LEASE CONFLICT') { $conCount = $conCount + 1 }
if ($bTxt -match 'LEASE CONFLICT') { $conCount = $conCount + 1 }
Check 'T5.4 exactly one racer acquired' ($acqCount -eq 1) "acquired=$acqCount"
Check 'T5.5 exactly one racer failed closed' ($conCount -eq 1) "conflict=$conCount"

# --- T6: free lease -> run_nightly -LeaseProbe exits 0 ------------------------
$st6 = Get-SatMapsProducerLeaseStatus -LeasePath $LeasePath -MetaPath $MetaPath
Check 'T6.1 lease free before the clean probe' (-not $st6.Held)
$rcNightly6 = Invoke-Cli $Nightly @('-LeaseProbe') (Join-Path $OutDir 'lease_t6_nightly_stdout.txt')
Check 'T6.2 run_nightly.ps1 -LeaseProbe exits 0 when free' ($rcNightly6 -eq 0) "rc=$rcNightly6"
$st6b = Get-SatMapsProducerLeaseStatus -LeasePath $LeasePath -MetaPath $MetaPath
Check 'T6.3 lease free after the probe released' (-not $st6b.Held)

Write-Host ''
Write-Host ("=== lease tests: {0} passed / {1} failed ===" -f $script:Passed, $script:Failed)
if ($script:Failed -gt 0) { exit 1 }
exit 0
