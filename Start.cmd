@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
 py -3.12 -m venv .venv || python -m venv .venv || goto fail
)
.venv\Scripts\python.exe -m pip install -r requirements.txt || goto fail
start "" powershell -NoProfile -Command "for ($i=0;$i -lt 90;$i++){try{if((Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8000/).StatusCode -eq 200){Start-Process http://127.0.0.1:8000/;break}}catch{};Start-Sleep 1}"
.venv\Scripts\python.exe app.py
:fail
pause
