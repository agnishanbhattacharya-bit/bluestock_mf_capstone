@echo off
rem Sets up a Windows task that runs weekly_report.py --send every Friday at 8:30 PM.
rem Fill in the email settings in .env first (see README.md).
rem To remove it:  schtasks /delete /tn "Bluestock weekly report" /f
setlocal
cd /d "%~dp0.."
set "PROJECT=%CD%"

if not exist ".env" (
    echo There is no .env file with the email settings yet. See Weekly email report in README.md.
    pause
    exit /b 1
)
if not exist ".venv\Scripts\pythonw.exe" (
    echo Python is not set up for this project yet. See Setup in README.md.
    pause
    exit /b 1
)

powershell -NoProfile -Command "$a = New-ScheduledTaskAction -Execute ($env:PROJECT + '\.venv\Scripts\pythonw.exe') -Argument 'scripts\weekly_report.py --send' -WorkingDirectory $env:PROJECT; $t = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Friday -At 8:30pm; $s = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries; Register-ScheduledTask -TaskName 'Bluestock weekly report' -Action $a -Trigger $t -Settings $s -Force -ErrorAction Stop | Out-Null"
if errorlevel 1 (
    echo The task was not created.
    pause
    exit /b 1
)

echo Done. The report will be sent every Friday at 8:30 PM while this computer is on.
echo A missed run starts the next time the computer is on.
pause
