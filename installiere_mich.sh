#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
echo "[*] Virtuelle Umgebung wird erstellt ..."
python3 -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
echo "[*] Internetcheck ..."
if ping -c1 1.1.1.1 >/dev/null 2>&1; then
  echo "[*] Abhaengigkeiten werden installiert ..."
  python -m pip install -r requirements.txt
  echo "[*] Modelle vorladen ..."
  HF_HOME="$PWD/models" HF_HUB_DISABLE_SYMLINKS_WARNING=1 ELIZA_DE_MODEL="Qwen/Qwen2.5-1.5B-Instruct" python app.py --preload || true
  HF_HOME="$PWD/models" HF_HUB_DISABLE_SYMLINKS_WARNING=1 ELIZA_DE_MODEL="microsoft/Phi-3.5-mini-instruct" python app.py --preload || true
else
  echo "[i] Offline erkannt – ueberspringe Paketinstallation und Modell-Downloads."
fi
echo "[*] Installation abgeschlossen v2.7.0"
./starte_chatbot.sh -log "firstrun_$(date +%Y%m%d_%H%M%S).log" &
