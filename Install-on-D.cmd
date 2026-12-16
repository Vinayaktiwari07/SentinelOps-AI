@echo off
setlocal
set "DEST=D:\SentinelOps-AI"
if not exist D:\ goto fail
if exist "%DEST%" (
 echo Destination exists. No files overwritten. Use Start.cmd inside the existing installation.
 pause
 exit /b 1
)
robocopy "%~dp0." "%DEST%" /E /XD .venv node_modules data .git
if errorlevel 8 goto fail
cd /d "%DEST%"
call Start.cmd
exit /b
:fail
echo Check D drive access and free space.
pause
