#!/bin/bash
set -e
cd "$(dirname "$0")/.."

if ! command -v python3 >/dev/null 2>&1; then
  echo ""
  echo "Python 3 belum terpasang di Mac kamu."
  echo "Unduh dulu dari: https://www.python.org/downloads/"
  echo ""
  read -r -p "Tekan Enter untuk menutup..."
  exit 1
fi

echo "Membuka Career HQ Dashboard di browser (http://localhost:8765)..."
echo "Biarkan jendela ini tetap terbuka selama memakai dashboard."
echo "Tutup jendela ini atau tekan Ctrl+C jika sudah selesai."
echo ""
python3 tools/job_board_server.py
