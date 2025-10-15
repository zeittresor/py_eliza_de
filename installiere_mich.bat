
@echo off
setlocal ENABLEDELAYEDEXPANSION
cd /d %~dp0

echo [*] Alte venv (falls vorhanden) wird entfernt...
if exist venv ( rmdir /s /q venv )

echo [*] Virtuelle Umgebung wird erstellt ...
py -3 -m venv venv
if errorlevel 1 (
  echo [!] Konnte venv nicht anlegen. Bitte Python 3 installieren und PATH pruefen.
  exit /b 1
)

call venv\Scripts\activate
python -m pip --version

echo [*] Internetcheck ...
ping -n 1 1.1.1.1 >NUL 2>&1
if errorlevel 1 (
  echo [i] Offline erkannt – ueberspringe Paketinstallation und Modell-Downloads.
) else (
  echo [*] Pip aktualisieren und Abhaengigkeiten installieren ...
  python -m pip install --upgrade pip
  python -m pip install -r requirements.txt

  echo [*] Modelle vorladen ...
  set "HF_HOME=%CD%\models"
  set "HF_HUB_DISABLE_SYMLINKS_WARNING=1"
  set "ELIZA_DE_MODEL=Qwen/Qwen2.5-1.5B-Instruct"
  python app.py --preload
  set "ELIZA_DE_MODEL=microsoft/Phi-3.5-mini-instruct"
  python app.py --preload
  set "ELIZA_DE_MODEL="
)

echo [*] Installation abgeschlossen (offline lauffaehig im Regelmodus).
echo [*] Starte Anwendung ...
for /f %%A in ('powershell -NoProfile -Command "(Get-Date).ToString(\"yyyyMMdd_HHmmss\")"') do set TS=%%A
start "" starte_chatbot.bat -log firstrun_%TS%.log
exit /b 0
