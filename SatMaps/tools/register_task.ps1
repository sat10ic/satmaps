# Point SatMaps_Nightly at web/tools/run_refresh.ps1.
# Weekdays 18:45, retry 19:30 and 21:00. One run at a time (IgnoreNew + the producer lease).
$ErrorActionPreference = 'Stop'
$Repo = 'C:\Users\satta\Downloads\koreanguy\SatMaps'
$script = Join-Path $Repo 'web\tools\run_refresh.ps1'
$action = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$script`"" -WorkingDirectory $Repo
$triggers = @(
    (New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday,Tuesday,Wednesday,Thursday,Friday -At '18:45'),
    (New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday,Tuesday,Wednesday,Thursday,Friday -At '19:30'),
    (New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday,Tuesday,Wednesday,Thursday,Friday -At '21:00')
)
$settings = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -StartWhenAvailable
$task = Register-ScheduledTask -TaskName 'SatMaps_Nightly' -Action $action -Trigger $triggers -Settings $settings -Description 'SatMaps weekday refresh: 18:45, retry 19:30 and 21:00. One run at a time.' -Force
Enable-ScheduledTask -TaskName 'SatMaps_Nightly' | Out-Null
$taskObj = Get-ScheduledTask -TaskName 'SatMaps_Nightly'
$info = [pscustomobject]@{
    TaskName = $taskObj.TaskName
    State = $taskObj.State.ToString()
    Action = $taskObj.Actions[0].Execute + ' ' + $taskObj.Actions[0].Arguments
    MultipleInstances = $taskObj.Settings.MultipleInstances.ToString()
    Triggers = @($taskObj.Triggers | ForEach-Object { $_.StartBoundary })
}
$out = Join-Path $Repo 'design\data\scheduled_task_satmaps_nightly.json'
New-Item -ItemType Directory -Path (Split-Path $out) -Force | Out-Null
$info | ConvertTo-Json -Depth 5 | Out-File -FilePath $out -Encoding utf8
$info | Format-List
