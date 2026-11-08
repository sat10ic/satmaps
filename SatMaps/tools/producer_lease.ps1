<#
.SYNOPSIS
    SatMaps shared producer lease (DEC-068) - one fail-closed exclusion primitive
    shared by the scheduled and manual production producers.

.DESCRIPTION
    DEC-068 finding: the Windows Task Scheduler setting (IgnoreNew) constrains
    scheduled instances ONLY; nothing excluded a manual builder from running while
    the scheduled nightly (or another manual producer) was writing the same
    artifacts (market_map_<session>.html, history/snapshots/*, track_record*.json).

    This module provides a single shared lease:
      * the exclusion primitive is an EXCLUSIVE FILE HANDLE on
        logs\producer_lease.lock ([System.IO.File]::Open with FileShare::None) -
        fail-closed: if another process holds it, acquisition fails and the
        caller must refuse to run (exit 3 by convention, distinct from fatal=1);
      * failure-safe release: the OS closes the handle when the holding process
        exits - normal exit, exit 1/3, kill or crash - so there is no stale-lock
        deadlock by construction;
      * diagnostics: the holder writes its metadata (label/pid/started/...) into
        the lock file and into logs\producer_lease.holder.json. The holder.json is
        best-effort and may be stale after a crash; the lock HANDLE is the only
        source of truth.

    Dot-source this file to use the functions (Open- / Close- /
    Get-SatMapsProducerLeaseStatus). Running it as a script gives a CLI for
    tests and operators (-Acquire [-HoldSeconds n] / -Probe / -Status).

    NOTE: this file deliberately has NO param() block - dot-sourcing a script
    with parameters binds them into the CALLER's scope and would silently
    overwrite a caller variable named e.g. $LeasePath. CLI arguments are parsed
    manually from $args when the file is run as a script.

.NOTES
    Windows PowerShell 5.1 compatible: no &&, no ternary operator.
    Attribution: attr-satmaps-s26-nightly-20261004-sub01
#>

# ---------------------------------------------------------------------------
# Functions (available to dot-sourcing callers)
# ---------------------------------------------------------------------------

function Get-SatMapsLeaseDefaults {
    # Repo root = parent of the tools\ directory holding this file.
    $repoRoot = Split-Path -Parent $PSScriptRoot
    return @{
        RepoRoot  = $repoRoot
        LeasePath = (Join-Path $repoRoot 'logs\producer_lease.lock')
        MetaPath  = (Join-Path $repoRoot 'logs\producer_lease.holder.json')
    }
}

function Open-SatMapsProducerLease {
    <#  Acquire the shared lease. Returns a hashtable:
          Ok = $true  -> Stream holds the exclusive handle (caller MUST keep it alive
                         for the whole production run; the OS releases it on process
                         exit even if the caller never closes it)
          Ok = $false -> Reason explains the conflict; caller must refuse to run.
        Fail-closed: any failure to take the exclusive handle is a refusal, never a
        proceed. #>
    param(
        [string]$LeasePath,
        [string]$MetaPath,
        [string]$Label = 'producer'
    )
    $result = @{ Ok = $false; Stream = $null; Reason = ''; LeasePath = $LeasePath; MetaPath = $MetaPath }
    $leaseDir = Split-Path -Parent $LeasePath
    if ($leaseDir -and -not (Test-Path $leaseDir)) {
        New-Item -ItemType Directory -Path $leaseDir -Force | Out-Null
    }
    try {
        $fs = [System.IO.File]::Open($LeasePath, [System.IO.FileMode]::OpenOrCreate,
                                     [System.IO.FileAccess]::ReadWrite, [System.IO.FileShare]::None)
    } catch [System.IO.IOException] {
        $result.Reason = 'lease file is exclusively held by another process'
        if ($MetaPath -and (Test-Path $MetaPath)) {
            try {
                $meta = (Get-Content -Path $MetaPath -Raw -ErrorAction Stop)
                $result.Reason = $result.Reason + '; holder metadata: ' + ($meta -replace '\s+', ' ').Trim()
            } catch { }
        }
        return $result
    }
    # Metadata is best-effort diagnostics; a failure here must not lose the lease.
    try {
        $metaObj = [ordered]@{
            label       = $Label
            pid         = $PID
            started     = (Get-Date).ToString('o')
            user        = $env:USERNAME
            hostName    = $env:COMPUTERNAME
            commandLine = $MyInvocation.Line
        }
        $json = ($metaObj | ConvertTo-Json -Compress)
        $bytes = [System.Text.Encoding]::UTF8.GetBytes($json)
        $fs.SetLength(0)
        $fs.Write($bytes, 0, $bytes.Length)
        $fs.Flush()
        if ($MetaPath) {
            [System.IO.File]::WriteAllText($MetaPath, $json)
        }
    } catch { }
    $result.Ok = $true
    $result.Stream = $fs
    return $result
}

function Close-SatMapsProducerLease {
    <#  Explicit release (hygiene): closes the handle and removes the metadata file.
        Not required for correctness - the OS releases the handle on process exit. #>
    param($Lease)
    if ($Lease -and $Lease.Stream) {
        try { $Lease.Stream.Close() } catch { }
        try { $Lease.Stream.Dispose() } catch { }
        $Lease.Stream = $null
    }
    if ($Lease -and $Lease.MetaPath -and (Test-Path $Lease.MetaPath)) {
        try { Remove-Item -Path $Lease.MetaPath -Force -ErrorAction SilentlyContinue } catch { }
    }
}

function Get-SatMapsProducerLeaseStatus {
    <#  Read-only diagnostic. Held=$true when the exclusive handle is held by SOME
        process (including the caller itself). Racy by nature - the enforcement is
        the exclusive open at acquisition time, never this check. #>
    param(
        [string]$LeasePath,
        [string]$MetaPath
    )
    $st = @{ Held = $false; Meta = $null; MetaStale = $false; LeasePath = $LeasePath }
    if (-not (Test-Path $LeasePath)) { return $st }
    try {
        $fs = [System.IO.File]::Open($LeasePath, [System.IO.FileMode]::Open,
                                     [System.IO.FileAccess]::Read, [System.IO.FileShare]::ReadWrite)
        $fs.Close()
        $fs.Dispose()
        if ($MetaPath -and (Test-Path $MetaPath)) {
            $st.MetaStale = $true
            try { $st.Meta = (Get-Content -Path $MetaPath -Raw) } catch { }
        }
        return $st
    } catch [System.IO.IOException] {
        $st.Held = $true
        if ($MetaPath -and (Test-Path $MetaPath)) {
            try { $st.Meta = (Get-Content -Path $MetaPath -Raw) } catch { }
        }
        return $st
    }
}

# ---------------------------------------------------------------------------
# CLI mode (skipped when dot-sourced; dot-sourcing only defines the functions).
# Manual $args parsing on purpose - see the NOTE in the header.
# ---------------------------------------------------------------------------
if ($MyInvocation.InvocationName -eq '.') { return }

$CliAcquire = $false
$CliProbe = $false
$CliStatus = $false
$CliHoldSeconds = 0
$CliLabel = 'producer'
$CliLeasePath = ''
$CliMetaPath = ''

$i = 0
while ($i -lt $args.Count) {
    $a = [string]$args[$i]
    if ($a -eq '-Acquire') { $CliAcquire = $true; $i = $i + 1 }
    elseif ($a -eq '-Probe') { $CliProbe = $true; $i = $i + 1 }
    elseif ($a -eq '-Status') { $CliStatus = $true; $i = $i + 1 }
    elseif ($a -eq '-HoldSeconds') { $CliHoldSeconds = [int]$args[$i + 1]; $i = $i + 2 }
    elseif ($a -eq '-Label') { $CliLabel = [string]$args[$i + 1]; $i = $i + 2 }
    elseif ($a -eq '-LeasePath') { $CliLeasePath = [string]$args[$i + 1]; $i = $i + 2 }
    elseif ($a -eq '-MetaPath') { $CliMetaPath = [string]$args[$i + 1]; $i = $i + 2 }
    else {
        Write-Host "unknown argument: $a"
        Write-Host 'usage: producer_lease.ps1 -Acquire [-HoldSeconds n] | -Probe | -Status'
        exit 1
    }
}

$defaults = Get-SatMapsLeaseDefaults
if (-not $CliLeasePath) { $CliLeasePath = $defaults.LeasePath }
if (-not $CliMetaPath) { $CliMetaPath = $defaults.MetaPath }

$modeCount = 0
if ($CliAcquire) { $modeCount = $modeCount + 1 }
if ($CliProbe) { $modeCount = $modeCount + 1 }
if ($CliStatus) { $modeCount = $modeCount + 1 }
if ($modeCount -gt 1) {
    Write-Host 'usage: producer_lease.ps1 -Acquire [-HoldSeconds n] | -Probe | -Status'
    exit 1
}

if ($CliStatus) {
    $st = Get-SatMapsProducerLeaseStatus -LeasePath $CliLeasePath -MetaPath $CliMetaPath
    if ($st.Held) {
        Write-Host "LEASE HELD: $CliLeasePath"
        if ($st.Meta) { Write-Host ("holder: " + ($st.Meta -replace '\s+', ' ').Trim()) }
        exit 3
    }
    Write-Host "LEASE FREE: $CliLeasePath"
    if ($st.MetaStale) { Write-Host ("note: stale holder metadata present: " + ($st.Meta -replace '\s+', ' ').Trim()) }
    exit 0
}

if ($CliAcquire -or $CliProbe) {
    $lease = Open-SatMapsProducerLease -LeasePath $CliLeasePath -MetaPath $CliMetaPath -Label $CliLabel
    if (-not $lease.Ok) {
        Write-Host "LEASE CONFLICT: $($lease.Reason)"
        Write-Host 'Fail-closed refusal (DEC-068): refusing to proceed.'
        exit 3
    }
    Write-Host "LEASE ACQUIRED: $CliLeasePath (pid=$PID label=$CliLabel)"
    if ($CliAcquire -and $CliHoldSeconds -gt 0) {
        Write-Host "holding for $CliHoldSeconds s ..."
        Start-Sleep -Seconds $CliHoldSeconds
    }
    Close-SatMapsProducerLease -Lease $lease
    Write-Host 'LEASE RELEASED.'
    exit 0
}

Write-Host 'usage: producer_lease.ps1 -Acquire [-HoldSeconds n] | -Probe | -Status'
Write-Host '       (dot-source for functions: Open-/Close-SatMapsProducerLease, Get-SatMapsProducerLeaseStatus)'
exit 0
