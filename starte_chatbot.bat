
@echo off
setlocal
cd /d %~dp0
if not exist "venv\Scripts\activate" (
  echo [!] Virtuelle Umgebung fehlt. Bitte zuerst installiere_mich.bat ausfuehren.
  exit /b 1
)
call venv\Scripts\activate
python app.py %*
