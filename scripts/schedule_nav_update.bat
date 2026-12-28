@echo off
rem Sets up a Windows task that runs nav_update_job.py every weekday at 8 PM.
rem To remove it:  schtasks /delete /tn "Bluestock NAV update" /f
setlocal
cd /d "%~dp0.."
set "PROJECT=%CD%"

if not exist ".venv\Scripts\pythonw.exe" (
    echo Python is not set up for this project yet. See Setup in README.md.
    pause
    exit /b 1
)

powershell -NoProfile -Command "$a = New-ScheduledTaskAction -Execute ($env:PROJECT + '\.venv\Scripts\pythonw.exe') -Argument 'scripts\nav_update_job.py' -WorkingDirectory $env:PROJECT; $t = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday,Tuesday,Wednesday,Thursday,Friday -At 8pm; $s = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries; Register-ScheduledTask -TaskName 'Bluestock NAV update' -Action $a -Trigger $t -Settings $s -Force -ErrorAction Stop | Out-Null"
if errorlevel 1 (
    echo The task was not created.
    pause
    exit /b 1
)

echo Done. NAVs will update every weekday at 8 PM while this computer is on.
echo A missed run starts the next time the computer is on.
pause
