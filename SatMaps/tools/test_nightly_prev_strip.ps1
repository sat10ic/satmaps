<#
.SYNOPSIS
    S-05 prev-strip resolution tests for run_nightly.ps1 (steps 4/7 --prev-strip wiring).

.DESCRIPTION
    Finding (2026-10-04): the documented nightly route ran its step-4 and step-7
    production builds as BARE builds (no --prev-strip), so each rebuild dropped
    DATA.discPrev and the Moves strip rendered NO new/moved arrows. run_nightly.ps1
    now resolves the LATEST design\data\discovery_prev_*.json (filename session
    order) and passes it to BOTH steps via --prev-strip, degrading gracefully
    (build without the flag + a clear WARN) when no strip exists.

    These tests drive the REAL run_nightly.ps1 with -DryRun (no network, no builds,
    no lease acquisition) and -StripDir pointed at temp mocked directories. The real
    design\data directory is only ever READ (T0/T1/T6); mocked dirs are built under
    %TEMP% and removed afterwards. No real file is deleted or modified.

      T0  the three known real strips exist (2026-09-25 / 2026-09-28 / 2026-10-01).
      T1  real design\data -> resolves discovery_prev_2026-10-01.json (the latest of
          the three); BOTH the step-4 and step-7 plan lines show --prev-strip + that
          exact file; exit 0.
      T2  mocked dir where LastWriteTime is deliberately WRONG (09-28 has the newest
          mtime) -> picks discovery_prev_2026-10-03.json: resolution is by FILENAME
          session order, not filesystem time.
      T3  mocked dir with NO strips -> exit 0, WARN "none found" logged, step-4/7
          lines contain NO --prev-strip (graceful degradation; build never fails).
      T4  mocked dir with only NON-matching names (discovery_prev_x.json,
          discovery_prev_2026-10-01.json.bak, discovery_prev_20261001.json) -> same
          graceful absence as T3 (strict discovery_prev_YYYY-MM-DD.json gate).
      T5  mocked dir with exactly one valid strip -> resolves exactly that file.
      T6  step-4 and step-7 resolved --prev-strip paths are IDENTICAL (same arg list).
      T7  -StripDir pointing at a NONEXISTENT dir -> graceful absence, exit 0.

    Prints one PASS/FAIL line per check; exits 1 if any check fails.
    Full transcript: views\audit\s27b\nightly_prev_strip_test_output.txt
    Attribution: attr-satmaps-s27b-nightly-prev-strip-20261004-sub01
#>
$ErrorActionPreference = 'Stop'
$RepoRoot = Split-Path -Parent $PSScriptRoot
$Nightly  = Join-Path $RepoRoot 'run_nightly.ps1'
$OutDir   = Join-Path $RepoRoot 'views\audit\s27b'
if (-not (Test-Path $OutDir)) { New-Item -ItemType Directory -Path $OutDir -Force | Out-Null }
$TranscriptPath = Join-Path $OutDir 'nightly_prev_strip_test_output.txt'
Start-Transcript -Path $TranscriptPath -Force | Out-Null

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

# Run the real nightly in DryRun mode with optional extra args; returns @{Exit; Lines}.
function Invoke-NightlyDryRun {
    param([string[]]$ExtraArgs = @())
    $oldEap = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        $out = & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $Nightly -DryRun @ExtraArgs 2>&1
        $code = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $oldEap
    }
    return @{ Exit = $code; Lines = @($out | ForEach-Object { $_.ToString() }) }
}

function Get-Line {
    param([object]$Result, [string]$Needle)
    return ($Result.Lines | Where-Object { $_.Contains($Needle) } | Select-Object -Last 1)
}
function Has-Line {
    param([object]$Result, [string]$Needle)
    return [bool]($Result.Lines | Where-Object { $_.Contains($Needle) })
}
function Get-Step4Line([object]$Result) { return (Get-Line $Result '4. production build') }
function Get-Step7Line([object]$Result) { return (Get-Line $Result '7. rebuild') }
function Get-ResolvedLine([object]$Result) { return (Get-Line $Result 'S-05 prev-strip resolved:') }

# Extract the quoted path after --prev-strip from a plan line (plain string ops).
function Get-StripArg([string]$Line) {
    if (-not $Line) { return $null }
    $i = $Line.IndexOf('--prev-strip')
    if ($i -lt 0) { return $null }
    $rest = $Line.Substring($i + '--prev-strip'.Length)
    $q1 = $rest.IndexOf('"')
    if ($q1 -lt 0) { return $null }
    $q2 = $rest.IndexOf('"', $q1 + 1)
    if ($q2 -lt 0) { return $null }
    return $rest.Substring($q1 + 1, $q2 - $q1 - 1)
}
function New-MockStrip {
    param([string]$Dir, [string]$Name, [string]$Mtime)
    $p = Join-Path $Dir $Name
    Set-Content -Path $p -Value '{}' -Encoding ASCII
    (Get-Item $p).LastWriteTime = [datetime]$Mtime
    return $p
}

Write-Host "=== S-27B nightly prev-strip resolution tests ==="
Write-Host "repo    : $RepoRoot"
Write-Host "nightly : $Nightly"
Write-Host ("started : " + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'))
Write-Host ""

$RealData = Join-Path $RepoRoot 'design\data'
$TmpRoot  = Join-Path $env:TEMP ('satmaps_s27b_prev_strip_' + $PID)

# ---- T0: known real strips present ------------------------------------------
Check 'T0.1 real design\data has discovery_prev_2026-09-25.json' (Test-Path (Join-Path $RealData 'discovery_prev_2026-09-25.json'))
Check 'T0.2 real design\data has discovery_prev_2026-09-28.json' (Test-Path (Join-Path $RealData 'discovery_prev_2026-09-28.json'))
Check 'T0.3 real design\data has discovery_prev_2026-10-01.json' (Test-Path (Join-Path $RealData 'discovery_prev_2026-10-01.json'))

# ---- T1: real design\data -> latest strip is 2026-10-01 ----------------------
Write-Host ""
Write-Host '--- T1: run_nightly.ps1 -DryRun (real design\data) ---'
$r1 = Invoke-NightlyDryRun
Write-Host ("exit=" + $r1.Exit)
$l1res = Get-ResolvedLine $r1
$l1s4  = Get-Step4Line $r1
$l1s7  = Get-Step7Line $r1
Write-Host ("resolved: " + $l1res)
Write-Host ("step4   : " + $l1s4)
Write-Host ("step7   : " + $l1s7)
Check 'T1.1 exit 0' ($r1.Exit -eq 0) ("exit=" + $r1.Exit)
Check 'T1.2 step-4 line includes --prev-strip' ($l1s4 -and $l1s4.Contains('--prev-strip'))
Check 'T1.3 step-4 line names discovery_prev_2026-10-01.json' ($l1s4 -and $l1s4.Contains('discovery_prev_2026-10-01.json'))
Check 'T1.4 step-7 line includes --prev-strip' ($l1s7 -and $l1s7.Contains('--prev-strip'))
Check 'T1.5 step-7 line names discovery_prev_2026-10-01.json' ($l1s7 -and $l1s7.Contains('discovery_prev_2026-10-01.json'))
Check 'T1.6 resolved line picks the 10-01 strip under design\data' ($l1res -and $l1res.Contains('discovery_prev_2026-10-01.json') -and $l1res.Contains('design\data'))
Check 'T1.7 DryRun completed marker present' (Has-Line $r1 '(DRY RUN) complete')

# ---- T2: filename session order beats LastWriteTime --------------------------
$t2 = Join-Path $TmpRoot 't2_order'
New-Item -ItemType Directory -Path $t2 -Force | Out-Null
New-MockStrip $t2 'discovery_prev_2026-09-25.json' '2026-09-25 10:00' | Out-Null
New-MockStrip $t2 'discovery_prev_2026-10-03.json' '2026-10-03 10:00' | Out-Null
New-MockStrip $t2 'discovery_prev_2026-09-28.json' '2026-10-06 10:00' | Out-Null   # newest mtime - must NOT win
Write-Host ""
Write-Host '--- T2: -StripDir mocked, mtime deliberately anti-correlated ---'
$r2 = Invoke-NightlyDryRun -ExtraArgs @('-StripDir', $t2)
Write-Host ("exit=" + $r2.Exit)
$l2res = Get-ResolvedLine $r2
$l2s4  = Get-Step4Line $r2
Write-Host ("resolved: " + $l2res)
Write-Host ("step4   : " + $l2s4)
Check 'T2.1 exit 0' ($r2.Exit -eq 0) ("exit=" + $r2.Exit)
Check 'T2.2 resolved line picks discovery_prev_2026-10-03.json' ($l2res -and $l2res.Contains('discovery_prev_2026-10-03.json'))
Check 'T2.3 resolved line does NOT pick the newest-mtime 09-28' ($l2res -and (-not $l2res.Contains('discovery_prev_2026-09-28.json')))
Check 'T2.4 resolved line does NOT pick 09-25' ($l2res -and (-not $l2res.Contains('discovery_prev_2026-09-25.json')))
Check 'T2.5 step-4 line names the same 10-03 strip' ($l2s4 -and $l2s4.Contains('discovery_prev_2026-10-03.json'))

# ---- T3: no strips -> graceful degradation -----------------------------------
$t3 = Join-Path $TmpRoot 't3_empty'
New-Item -ItemType Directory -Path $t3 -Force | Out-Null
Write-Host ""
Write-Host '--- T3: -StripDir mocked, NO strips (graceful absence) ---'
$r3 = Invoke-NightlyDryRun -ExtraArgs @('-StripDir', $t3)
Write-Host ("exit=" + $r3.Exit)
$l3warn = Get-Line $r3 'S-05 prev-strip: none found'
$l3s4   = Get-Step4Line $r3
$l3s7   = Get-Step7Line $r3
Write-Host ("warn    : " + $l3warn)
Write-Host ("step4   : " + $l3s4)
Write-Host ("step7   : " + $l3s7)
Check 'T3.1 exit 0 (missing strip never fails)' ($r3.Exit -eq 0) ("exit=" + $r3.Exit)
Check 'T3.2 WARN none-found line logged' ([bool]$l3warn)
Check 'T3.3 step-4 line has NO --prev-strip' ($l3s4 -and (-not $l3s4.Contains('--prev-strip')))
Check 'T3.4 step-7 line has NO --prev-strip' ($l3s7 -and (-not $l3s7.Contains('--prev-strip')))
Check 'T3.5 DryRun completed marker present' (Has-Line $r3 '(DRY RUN) complete')

# ---- T4: only non-matching names -> same graceful absence --------------------
$t4 = Join-Path $TmpRoot 't4_nonmatching'
New-Item -ItemType Directory -Path $t4 -Force | Out-Null
Set-Content -Path (Join-Path $t4 'discovery_prev_x.json') -Value '{}' -Encoding ASCII
Set-Content -Path (Join-Path $t4 'discovery_prev_2026-10-01.json.bak') -Value '{}' -Encoding ASCII
Set-Content -Path (Join-Path $t4 'discovery_prev_20261001.json') -Value '{}' -Encoding ASCII
Write-Host ""
Write-Host '--- T4: -StripDir mocked, only non-matching names ---'
$r4 = Invoke-NightlyDryRun -ExtraArgs @('-StripDir', $t4)
Write-Host ("exit=" + $r4.Exit)
$l4warn = Get-Line $r4 'S-05 prev-strip: none found'
$l4s4   = Get-Step4Line $r4
$l4s7   = Get-Step7Line $r4
Write-Host ("warn    : " + $l4warn)
Write-Host ("step4   : " + $l4s4)
Check 'T4.1 exit 0' ($r4.Exit -eq 0) ("exit=" + $r4.Exit)
Check 'T4.2 WARN none-found line logged' ([bool]$l4warn)
Check 'T4.3 step-4/7 lines have NO --prev-strip' ($l4s4 -and $l4s7 -and (-not $l4s4.Contains('--prev-strip')) -and (-not $l4s7.Contains('--prev-strip')))

# ---- T5: single valid strip -> exactly that file -----------------------------
$t5 = Join-Path $TmpRoot 't5_single'
New-Item -ItemType Directory -Path $t5 -Force | Out-Null
New-MockStrip $t5 'discovery_prev_2026-10-05.json' '2026-10-05 10:00' | Out-Null
Write-Host ""
Write-Host '--- T5: -StripDir mocked, exactly one valid strip ---'
$r5 = Invoke-NightlyDryRun -ExtraArgs @('-StripDir', $t5)
Write-Host ("exit=" + $r5.Exit)
$l5res = Get-ResolvedLine $r5
$l5s4  = Get-Step4Line $r5
Write-Host ("resolved: " + $l5res)
Check 'T5.1 exit 0' ($r5.Exit -eq 0) ("exit=" + $r5.Exit)
Check 'T5.2 resolved + step-4 name discovery_prev_2026-10-05.json' ($l5res -and $l5res.Contains('discovery_prev_2026-10-05.json') -and $l5s4.Contains('discovery_prev_2026-10-05.json'))

# ---- T6: step-4 and step-7 carry the IDENTICAL --prev-strip path -------------
$a6 = Get-StripArg $l1s4
$b6 = Get-StripArg $l1s7
Write-Host ""
Write-Host ("--- T6: step4 arg: " + $a6)
Write-Host ("--- T6: step7 arg: " + $b6)
Check 'T6.1 both step lines carry a non-empty --prev-strip path' ([bool]$a6 -and [bool]$b6)
Check 'T6.2 step-4 and step-7 paths are identical' ($a6 -eq $b6)

# ---- T7: nonexistent -StripDir -> graceful absence ---------------------------
$t7 = Join-Path $TmpRoot 't7_does_not_exist'
Write-Host ""
Write-Host '--- T7: -StripDir mocked, directory does not exist ---'
$r7 = Invoke-NightlyDryRun -ExtraArgs @('-StripDir', $t7)
Write-Host ("exit=" + $r7.Exit)
$l7warn = Get-Line $r7 'S-05 prev-strip: none found'
$l7s4   = Get-Step4Line $r7
Write-Host ("warn    : " + $l7warn)
Check 'T7.1 exit 0' ($r7.Exit -eq 0) ("exit=" + $r7.Exit)
Check 'T7.2 WARN none-found + no --prev-strip on step-4' ([bool]$l7warn -and $l7s4 -and (-not $l7s4.Contains('--prev-strip')))

# ---- cleanup + summary -------------------------------------------------------
if (Test-Path $TmpRoot) { Remove-Item -Recurse -Force $TmpRoot -ErrorAction SilentlyContinue }
Write-Host ""
Write-Host ("RESULT: {0} passed / {1} failed" -f $script:Passed, $script:Failed)
Stop-Transcript | Out-Null
if ($script:Failed -gt 0) { exit 1 } else { exit 0 }
