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

echo "============================================================"
echo "  Update ingpo-loker (Data pribadi di folder data/ AMAN)"
echo "============================================================"
echo ""
python3 tools/updater.py
STATUS=$?
echo ""
if [ $STATUS -eq 0 ]; then
  echo "Selesai! Semua data pribadi di folder data/ tetap aman dan utuh."
else
  echo "Update belum selesai. Baca pesan di atas (data pribadi kamu tetap aman)."
fi
echo ""
read -r -p "Tekan Enter untuk menutup..."
exit $STATUS
