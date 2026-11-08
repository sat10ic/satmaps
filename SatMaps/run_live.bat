@echo off
title SatMaps Live Terminal
echo ========================================================
echo   SatMaps Live Terminal (FYERS Streaming + HTML5 Terminal)
echo ========================================================
cd /d "%~dp0\.."
python SatMaps\run_live.py
pause
