#!/bin/bash
cd "$(dirname "$0")/.."

if ! command -v python3 >/dev/null 2>&1; then
  echo ""
  echo "Python 3 belum terpasang di Mac kamu."
  echo "Unduh dulu dari: https://www.python.org/downloads/"
  echo ""
  read -r -p "Tekan Enter untuk menutup..."
  exit 1
fi

echo "Menyiapkan folder data/ dan fitur edit CV .docx (.venv lokal)..."
echo ""
python3 tools/setup_env.py --all
echo ""
read -r -p "Tekan Enter untuk menutup..."
