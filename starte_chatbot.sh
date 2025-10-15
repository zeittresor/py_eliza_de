#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
if [[ ! -f "venv/bin/activate" ]]; then
  echo "[!] Virtuelle Umgebung fehlt. Bitte zuerst ./installiere_mich.sh ausfuehren."
  exit 1
fi
source venv/bin/activate
python app.py "$@"
