---
description: Cek dan pasang pembaruan ingpo-loker dari GitHub tanpa menghapus data pribadi
---

# /update

Jalankan pembaruan aman sesuai `instruksi/task-update.md`:
1. Cek versi terbaru dengan `python3 tools/updater.py --check` (atau `py -3` / `python` di Windows).
2. Jika ada versi baru, minta konfirmasi singkat lalu jalankan `python3 tools/updater.py`.
3. Laporkan versi lama -> baru, mode update (`git`/`zip`), path backup pengaman di `data/backups/`, dan hasil upgrade UI dashboard (`board-upgrade-ui`). Pastikan user tahu seluruh file di `data/` tetap utuh.
