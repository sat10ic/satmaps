# Registers SatMaps Dhan token renew at 08:30 and 20:30 daily, including weekends.
# Runs as the current user only while logged on; missed runs catch up when available.
# Register: powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\register_dhan_renew_task.ps1
# Remove:   powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\register_dhan_renew_task.ps1 -Unregister
param([switch]$Unregister)

$ErrorActionPreference = 'Stop'
$taskName = 'SatMaps Dhan token renew'
if ($Unregister) {
    Unregister-ScheduledTask -TaskName $taskName -Confirm:$false
    return
}

$repoPath = Split-Path -Parent $PSScriptRoot
$scriptPath = Join-Path $PSScriptRoot 'dhan_token.py'
$pythonPath = 'C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe'
$currentUser = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$action = New-ScheduledTaskAction -Execute $pythonPath -Argument ('"{0}" renew --if-under-hours 20' -f $scriptPath) -WorkingDirectory $repoPath
$triggers = @(
    New-ScheduledTaskTrigger -Daily -At '08:30'
    New-ScheduledTaskTrigger -Daily -At '20:30'
)
$principal = New-ScheduledTaskPrincipal -UserId $currentUser -LogonType Interactive -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $triggers -Principal $principal -Settings $settings -Force | Out-Null
Write-Output 'Registered SatMaps Dhan token renew (08:30 and 20:30 daily).'
