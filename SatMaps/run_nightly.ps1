<#
.SYNOPSIS
    SatMaps nightly data refresh runner (CORRECTION_PATH_DESK_V2_2026-09-27.md Part G, item G1.1).

.DESCRIPTION
    Runs, in order, stopping on the first fatal failure:
      1. fetch latest bhavcopy            (tools/fetch_bhavcopy.py)
      2. surveillance ASM/ESM/GSM fetch   (tools/fetch_surveillance.py)
      3. IPO identity refresh             (no non-interactive refresh tool exists -> logged "manual")
      4. production build WITH history for the latest session (build_theme_matrix.py, no --out,
         --prev-strip <latest design/data/discovery_prev_*.json> when one exists - S-05)
      5. score_calls for the new session, if a prior published artifact exists
      6. build_track_record --out + --pack
      7. second production build so the just-refreshed track record is embedded
         (same --prev-strip argument as step 4)
      8. post-checks: grep the step-7 build output for "[warn] ... stale" and print the
         session the artifact reports

    The owner (or Luna) runs this manually or wires it into Windows Task Scheduler.
    This script never creates a scheduled task, never touches ports 8181/4173, and
    never stops/kills any process.

.PARAMETER DryRun
    Print the resolved plan (interpreter, commands, log path) and exit without running
    anything or touching the network.

.PARAMETER StripDir
    Test hook (tools/test_nightly_prev_strip.ps1): scan this directory for
    discovery_prev_*.json instead of design\data. Not used by a normal run.

.NOTES
    Windows PowerShell 5.1 compatible: no &&, no ternary operator.
#>
[CmdletBinding()]
param(
    [switch]$DryRun,
    [switch]$LeaseProbe,
    [string]$StripDir = $null
)

$ErrorActionPreference = 'Stop'

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
$RepoRoot = $PSScriptRoot
if (-not $RepoRoot) { $RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path }
Set-Location $RepoRoot

$BhavDir  = Join-Path $RepoRoot '..\data\bhavcopy'
$BhavDir  = [System.IO.Path]::GetFullPath($BhavDir)
$LogDir   = Join-Path $RepoRoot 'logs'
if (-not (Test-Path $LogDir)) { New-Item -ItemType Directory -Path $LogDir -Force | Out-Null }
$DateStamp = Get-Date -Format 'yyyyMMdd'
$LogFile   = Join-Path $LogDir "nightly_$DateStamp.log"

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
function Write-Log {
    param(
        [string]$Message,
        [string]$Level = 'INFO'
    )
    $line = '[{0}] [{1}] {2}' -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $Level, $Message
    Write-Host $line
    Add-Content -Path $LogFile -Value $line -Encoding UTF8
}

Write-Log "===== SatMaps nightly run starting (RepoRoot=$RepoRoot) ====="
Write-Log "Log file: $LogFile"

# ---------------------------------------------------------------------------
# Python interpreter resolution - must have pandas AND pyarrow (Python312's
# install silently lacks pyarrow and drops parquet history: verify, don't assume).
# ---------------------------------------------------------------------------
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
    Write-Log "Checking interpreter: $cand"
    if (Test-PyDeps $cand) {
        $Py = $cand
        Write-Log "Selected interpreter: $Py (pandas+pyarrow OK)"
        break
    } else {
        Write-Log "Rejected interpreter: $cand (missing, or pandas/pyarrow import failed)" 'WARN'
    }
}
if (-not $Py) {
    Write-Log "FATAL: no candidate Python interpreter has both pandas and pyarrow. Checked: $($PyCandidates -join ', ')" 'ERROR'
    exit 1
}

$env:PYTHONIOENCODING = 'utf-8'

# ---------------------------------------------------------------------------
# Shared producer lease (DEC-068) - fail-closed exclusion between the scheduled
# and manual producers. The lease is ACQUIRED below (after the DryRun check) and
# held for the whole run; the OS releases the handle on process exit even on a
# crash (failure-safe by construction) - the explicit close is hygiene only.
# Conflict => exit 3 without fetching or building. See tools/producer_lease.ps1.
# ---------------------------------------------------------------------------
$LeasePath = Join-Path $RepoRoot 'logs\producer_lease.lock'
$LeaseMetaPath = Join-Path $RepoRoot 'logs\producer_lease.holder.json'
. (Join-Path $RepoRoot 'tools\producer_lease.ps1')

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

# Parse sec_bhavdata_full_DDMMYYYY.csv filenames into sorted (date, path) pairs.
function Get-BhavSessions {
    $items = @()
    if (Test-Path $BhavDir) {
        Get-ChildItem -Path $BhavDir -Filter 'sec_bhavdata_full_*.csv' -File -ErrorAction SilentlyContinue | ForEach-Object {
            if ($_.Name -match 'sec_bhavdata_full_(\d{2})(\d{2})(\d{4})\.csv') {
                $d = [datetime]::new([int]$Matches[3], [int]$Matches[2], [int]$Matches[1])
                $items += [pscustomobject]@{ Date = $d; Path = $_.FullName; Name = $_.Name }
            }
        }
    }
    return $items | Sort-Object Date
}

# Pick the LATEST design\data\discovery_prev_*.json by filename session order
# (discovery_prev_YYYY-MM-DD.json - ISO dates sort correctly). Returns the full
# path, or $null when the directory is missing or holds no matching strip.
# S-05: callers MUST handle $null by building WITHOUT --prev-strip - a missing
# strip never fails the build (the key stays absent, arrows stay unknown).
function Get-LatestPrevStrip {
    param([string]$StripDir)
    $items = @()
    if (Test-Path $StripDir) {
        Get-ChildItem -Path $StripDir -Filter 'discovery_prev_*.json' -File -ErrorAction SilentlyContinue | ForEach-Object {
            if ($_.Name -match '^discovery_prev_(\d{4})-(\d{2})-(\d{2})\.json$') {
                $d = [datetime]::new([int]$Matches[1], [int]$Matches[2], [int]$Matches[3])
                $items += [pscustomobject]@{ Date = $d; Name = $_.Name; Path = $_.FullName }
            }
        }
    }
    if ($items.Count -eq 0) { return $null }
    return ($items | Sort-Object Date, Name | Select-Object -Last 1).Path
}

# Run a python tool, tee output to console + log, return exit code + captured lines.
function Invoke-PyTool {
    param(
        [string]$Label,
        [string[]]$ArgList
    )
    Write-Log "---- $Label ----"
    Write-Log ("cmd: `"$Py`" " + ($ArgList -join ' '))
    $sw = [System.Diagnostics.Stopwatch]::StartNew()
    $oldEap = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        $output = & $Py @ArgList 2>&1
        $exit = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $oldEap
    }
    $sw.Stop()
    foreach ($line in $output) {
        $text = $line.ToString()
        Write-Host $text
        Add-Content -Path $LogFile -Value $text -Encoding UTF8
    }
    Write-Log "---- $Label exit=$exit elapsed=$($sw.Elapsed.ToString()) ----"
    return @{ Output = $output; Exit = $exit; Elapsed = $sw.Elapsed }
}

function Stop-Fatal {
    param([string]$Message)
    Write-Log "FATAL: $Message" 'ERROR'
    if ($lease) { Close-SatMapsProducerLease -Lease $lease }
    Write-Log "===== SatMaps nightly run ABORTED ====="
    exit 1
}

# ---------------------------------------------------------------------------
# Plan (printed always; DryRun stops here)
# ---------------------------------------------------------------------------
$FetchBhavcopy   = Join-Path $RepoRoot 'tools\fetch_bhavcopy.py'
$FetchSurv       = Join-Path $RepoRoot 'tools\fetch_surveillance.py'
$BuildMatrix     = Join-Path $RepoRoot 'build_theme_matrix.py'
$ScoreCalls      = Join-Path $RepoRoot 'tools\score_calls.py'
$BuildTrackRec   = Join-Path $RepoRoot 'tools\build_track_record.py'
$TrackRecOut     = Join-Path $RepoRoot 'design\data\track_record.json'
$TrackRecGzOut   = Join-Path $RepoRoot 'design\data\track_record_gz.json'

# ---------------------------------------------------------------------------
# S-05 prev-strip resolution (finding 2026-10-04): the Moves strip can only
# print new / moved up / moved down when the payload carries DATA.discPrev, and
# build_theme_matrix.py embeds it only when passed --prev-strip pointing at a
# JSON extracted from the PREVIOUS published artifact (tools/sb_extract_strip.cjs).
# Without the flag the key is ABSENT and the strip renders NO arrows (unknown,
# never invented) - which is exactly what the bare nightly builds were doing.
# Steps 4 and 7 therefore pass --prev-strip at the LATEST
# design\data\discovery_prev_*.json (filename session order). No strip on disk
# => log clearly and build WITHOUT the flag; a missing strip never fails the
# build. Strip EXTRACTION is not part of this nightly - the orchestrator/loop
# extracts after each canonical build:
#   node tools/sb_extract_strip.cjs market_map_<session>.html --out design\data\discovery_prev_<session>.json
# (design\RUN_NIGHTLY_README.md, section "S-05 prev-strip wiring & cadence").
# ---------------------------------------------------------------------------
if (-not $StripDir) {
    $StripDir = Join-Path $RepoRoot 'design\data'
} else {
    $StripDir = [System.IO.Path]::GetFullPath($StripDir)
}
$PrevStrip = Get-LatestPrevStrip -StripDir $StripDir
$BuildMatrixArgs = @('-u', $BuildMatrix)
$PrevStripDisplay = ''
if ($PrevStrip) {
    $BuildMatrixArgs += @('--prev-strip', $PrevStrip)
    $PrevStripDisplay = ' --prev-strip "' + $PrevStrip + '"'
    Write-Log "S-05 prev-strip resolved: $PrevStrip (latest discovery_prev_*.json under $StripDir)"
} else {
    Write-Log "S-05 prev-strip: none found under $StripDir (no discovery_prev_*.json) - steps 4/7 run WITHOUT --prev-strip; DATA.discPrev stays ABSENT and the Moves strip renders NO new/moved arrows (unknown, never invented). Extract one after a canonical build: node tools/sb_extract_strip.cjs market_map_<session>.html --out design\data\discovery_prev_<session>.json" 'WARN'
}

Write-Log "Plan:"
$leaseStatus = Get-SatMapsProducerLeaseStatus -LeasePath $LeasePath -MetaPath $LeaseMetaPath
$leaseStatusText = 'free'
if ($leaseStatus.Held) { $leaseStatusText = 'HELD by another producer' }
Write-Log "  0. producer lease      : $LeasePath (status: $leaseStatusText; fail-closed on conflict, DEC-068)"
Write-Log "  1. fetch bhavcopy      : `"$Py`" `"$FetchBhavcopy`""
Write-Log "  2. fetch surveillance  : `"$Py`" `"$FetchSurv`""
Write-Log "  3. IPO identity refresh: manual (no non-interactive refresh tool exists)"
Write-Log "  4. production build   : `"$Py`" -u `"$BuildMatrix`"$PrevStripDisplay   (auto-picks latest bhavcopy, writes history)"
Write-Log "  5. score_calls         : `"$Py`" `"$ScoreCalls`" <prev_session> <session>  (if prior artifact exists)"
Write-Log "  6. build_track_record  : `"$Py`" `"$BuildTrackRec`" --out `"$TrackRecOut`"  /  --pack `"$TrackRecGzOut`""
Write-Log "  7. rebuild             : `"$Py`" -u `"$BuildMatrix`"$PrevStripDisplay   (re-embeds the fresh track record)"
Write-Log "  8. post-checks         : grep step-7 output for '[warn] ... stale'; print DATA session line"

if ($DryRun) {
    Write-Log "DryRun requested - no network calls, no builds, no file writes beyond this log."
    Write-Log "Producer lease: $LeasePath - status: $leaseStatusText (read-only check; DryRun never acquires)."
    Write-Log "===== SatMaps nightly run (DRY RUN) complete ====="
    exit 0
}

# ---------------------------------------------------------------------------
# Acquire the shared producer lease (fail-closed, DEC-068). If another producer
# (scheduled or manual) holds it, this run refuses to start: exit 3, nothing
# fetched, nothing built. Never a wait-and-retry by default.
# ---------------------------------------------------------------------------
$lease = Open-SatMapsProducerLease -LeasePath $LeasePath -MetaPath $LeaseMetaPath -Label 'run_nightly'
if (-not $lease.Ok) {
    Write-Log "FATAL: producer lease is held by another process ($($lease.Reason)). Fail-closed refusal (DEC-068) - nothing was fetched or built." 'ERROR'
    Write-Log "===== SatMaps nightly run ABORTED (lease held) ====="
    exit 3
}
Write-Log "Producer lease acquired: $LeasePath (pid=$PID, label=run_nightly)"

# -LeaseProbe: exercise the acquire/refuse path only (test hook; no network, no build).
if ($LeaseProbe) {
    Close-SatMapsProducerLease -Lease $lease
    Write-Log "LeaseProbe: acquire OK, released; exiting 0 without running the pipeline."
    Write-Log "===== SatMaps nightly run (LEASE PROBE) complete ====="
    exit 0
}

# ---------------------------------------------------------------------------
# Step 1 - fetch latest bhavcopy
# ---------------------------------------------------------------------------
$r1 = Invoke-PyTool -Label 'Step 1: fetch bhavcopy' -ArgList @($FetchBhavcopy)
if ($r1.Exit -ne 0) {
    Stop-Fatal "Step 1 (fetch bhavcopy) failed with exit $($r1.Exit). See log above."
}

# ---------------------------------------------------------------------------
# Step 2 - surveillance ASM/ESM/GSM fetch
#   exit 0 = full success, exit 2 = partial (some lists fetched, artifact still
#   written) - treated as a warning, not fatal. exit 1 = total failure, fatal.
# ---------------------------------------------------------------------------
$r2 = Invoke-PyTool -Label 'Step 2: fetch surveillance' -ArgList @($FetchSurv)
if ($r2.Exit -eq 1) {
    Stop-Fatal "Step 2 (fetch surveillance) failed totally (exit 1) - no artifact written."
} elseif ($r2.Exit -eq 2) {
    Write-Log "Step 2 (fetch surveillance) partial success (exit 2) - some lists may be stale/missing. Continuing." 'WARN'
} elseif ($r2.Exit -ne 0) {
    Stop-Fatal "Step 2 (fetch surveillance) unexpected exit $($r2.Exit)."
}

# ---------------------------------------------------------------------------
# Step 3 - IPO identity refresh
#   tools/ipo_identity_probe.py and tools/ipo_identity_reconcile.py are
#   read-only REPORT tools (they diagnose/reconcile an existing identity CSV
#   against a built artifact). Neither fetches or writes a new identity
#   snapshot, so there is no non-interactive refresh path. Logged as manual.
# ---------------------------------------------------------------------------
Write-Log "Step 3: IPO identity refresh - manual (ipo_identity_probe.py / ipo_identity_reconcile.py are report-only; no fetch/refresh mode). Owner must drop a new design/data/ipo_in_year_<date>.csv by hand." 'WARN'

# ---------------------------------------------------------------------------
# Step 4 - production build WITH history for the latest session (no --out;
#          --prev-strip <latest design\data\discovery_prev_*.json> when one exists - S-05)
# ---------------------------------------------------------------------------
$r4 = Invoke-PyTool -Label 'Step 4: production build (pre track-record refresh)' -ArgList $BuildMatrixArgs
if ($r4.Exit -ne 0) {
    Stop-Fatal "Step 4 (production build) failed with exit $($r4.Exit)."
}

# ---------------------------------------------------------------------------
# Step 5 - score_calls for the new session, if a prior published artifact exists
# ---------------------------------------------------------------------------
$sessions = Get-BhavSessions
$session = $null
$prevSession = $null
$builtSessionLine = $r4.Output | Where-Object { $_.ToString() -match '^session\s*:\s*(\d{4}-\d{2}-\d{2})' } | Select-Object -Last 1
if ($builtSessionLine -match '^session\s*:\s*(\d{4}-\d{2}-\d{2})') {
    $session = $Matches[1]
    for ($i = 0; $i -lt $sessions.Count; $i++) {
        if ($sessions[$i].Date.ToString('yyyy-MM-dd') -eq $session -and $i -gt 0) {
            $prevSession = $sessions[$i - 1].Date.ToString('yyyy-MM-dd')
            break
        }
    }
}
if (-not $session -and $sessions.Count -ge 2) {
    $session     = $sessions[$sessions.Count - 1].Date.ToString('yyyy-MM-dd')
    $prevSession = $sessions[$sessions.Count - 2].Date.ToString('yyyy-MM-dd')
}
if ($session -and $prevSession) {
    $prevArtifact = Join-Path $RepoRoot "market_map_$prevSession.html"
    if (Test-Path $prevArtifact) {
        $r5 = Invoke-PyTool -Label "Step 5: score_calls ($prevSession -> $session)" -ArgList @($ScoreCalls, $prevSession, $session)
        if ($r5.Exit -ne 0) {
            Stop-Fatal "Step 5 (score_calls) failed with exit $($r5.Exit)."
        }
    } else {
        Write-Log "Step 5: skipped - no prior published artifact $prevArtifact for prev_session=$prevSession." 'WARN'
    }
} else {
    Write-Log "Step 5: skipped - fewer than 2 bhavcopy sessions on disk under $BhavDir." 'WARN'
}

# ---------------------------------------------------------------------------
# Step 6 - build_track_record (v1 + packed)
# ---------------------------------------------------------------------------
$r6a = Invoke-PyTool -Label 'Step 6a: build_track_record --out' -ArgList @($BuildTrackRec, '--out', $TrackRecOut)
if ($r6a.Exit -ne 0) {
    Stop-Fatal "Step 6a (build_track_record --out) failed with exit $($r6a.Exit)."
}
$r6b = Invoke-PyTool -Label 'Step 6b: build_track_record --pack' -ArgList @($BuildTrackRec, '--pack', $TrackRecGzOut)
if ($r6b.Exit -ne 0) {
    Stop-Fatal "Step 6b (build_track_record --pack) failed with exit $($r6b.Exit)."
}

# ---------------------------------------------------------------------------
# Step 7 - rebuild so the fresh track record is embedded.
#   build_theme_matrix.py's load_track_record()/load_track_record_gz() read
#   design/data/track_record*.json fresh from disk at build time (see
#   build_theme_matrix.py ~line 8640). Step 4 ran BEFORE step 6 refreshed
#   those files, so step 4's artifact embeds the OLD (pre-refresh) record.
#   A second build is required here to pick up the just-written record -
#   one build does NOT suffice because of the step ordering above. Uses the
#   same $BuildMatrixArgs (incl. --prev-strip) as step 4.
# ---------------------------------------------------------------------------
$r7 = Invoke-PyTool -Label 'Step 7: production rebuild (post track-record refresh)' -ArgList $BuildMatrixArgs
if ($r7.Exit -ne 0) {
    Stop-Fatal "Step 7 (production rebuild) failed with exit $($r7.Exit)."
}

# ---------------------------------------------------------------------------
# Step 8 - post-checks
# ---------------------------------------------------------------------------
Write-Log "---- Step 8: post-checks ----"
$staleLines = $r7.Output | Where-Object { $_.ToString() -match '\[warn\].*stale' }
$overallExit = 0
if ($staleLines) {
    foreach ($sl in $staleLines) {
        Write-Log "STALE WARNING remains after refresh: $sl" 'ERROR'
    }
    $overallExit = 1
} else {
    Write-Log "No '[warn] ... stale' lines in step 7 output - track record and gz record are fresh."
}

$sessionLine = $r7.Output | Where-Object { $_.ToString() -match '^session\s*:' } | Select-Object -Last 1
if ($sessionLine) {
    Write-Log "DATA.session (from step 7 artifact): $sessionLine"
} else {
    Write-Log "Could not find a 'session : ...' line in step 7 output to confirm DATA.session." 'WARN'
}

Close-SatMapsProducerLease -Lease $lease
Write-Log "Producer lease released."
if ($overallExit -eq 0) {
    Write-Log "===== SatMaps nightly run complete (OK) ====="
} else {
    Write-Log "===== SatMaps nightly run complete WITH FLAGS (see stale warnings above) ====="
}
exit $overallExit
