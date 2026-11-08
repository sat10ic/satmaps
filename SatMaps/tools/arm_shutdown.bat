@echo off
REM SatMaps: arm a one-shot Windows Scheduled Task that powers the PC down at the time
REM below. Run this in YOUR OWN terminal (cmd) - the Hermes agent layer hard-blocks
REM power commands, so this cannot be armed from inside the agent.
REM Change the time if you like. Cancel any armed power-down with:  poweroff-cancel (see below)
schtasks /create /tn "SatMapsShutdown" /tr "cmd /c shutdown /s /f /t 300" /sc once /st 11:30 /f
echo.
echo Armed: the PC powers down at 11:30 (5-minute grace).
echo Cancel a pending power-down:   shutdown /a
echo Remove the task later:         schtasks /delete /tn "SatMapsShutdown" /f
pause
