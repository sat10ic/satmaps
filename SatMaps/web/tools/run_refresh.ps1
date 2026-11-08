# SatMaps nightly data refresh (FRESHNESS_PLAN.md E). Task Scheduler "SatMaps_Nightly" runs this Mon-Fri at 18:45, 19:30 and 21:00 IST.
# refresh_all.py exits at once on holidays / when the data is already at the expected trading day, so the later runs are retries.
# One run at a time: the producer lease (DEC-068). A second start exits 3 and writes nothing.
$ErrorActionPreference = 'Continue'
$Py = 'C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe'
$Repo = 'C:\Users\satta\Downloads\koreanguy\SatMaps'
$Log = Join-Path $Repo 'web\audit_20261010\freshness\scheduler.log'
$env:PYTHONIOENCODING = 'utf-8'
Set-Location $Repo
. (Join-Path $Repo 'tools\producer_lease.ps1')
function Write-Sched([string]$Message) {
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') IST  $Message" | Out-File -Append -Encoding utf8 $Log
}
Write-Sched 'scheduler start'
$lease = Open-SatMapsProducerLease -LeasePath (Join-Path $Repo 'logs\producer_lease.lock') -MetaPath (Join-Path $Repo 'logs\producer_lease.holder.json') -Label 'run_refresh'
if (-not $lease.Ok) {
    Write-Sched "scheduler skip: another run holds the lease ($($lease.Reason)); exit 3"
    exit 3
}
try {
    & $Py (Join-Path $Repo 'web\tools\refresh_all.py') --wait-until 21:30 *>> $Log
    $code = $LASTEXITCODE
} finally {
    Close-SatMapsProducerLease -Lease $lease
}
Write-Sched "scheduler end exit $code"
exit $code
