# Recruiter: Pembaruan Aplikasi Aman (`/update`)

> Dipakai saat user mengetik `/update` atau meminta "cek update" / "update ingpo-loker".
> Tujuan: memperbarui mesin (`tools/`, `instruksi/`, `frameworks/`, `templates-app/`, `.claude/`, `.agents/`, `scripts/`) ke versi terbaru di GitHub **TANPA pernah menyentuh, menimpa, atau menghapus data pribadi user di `data/` maupun `.venv/`**.

---

## Alur

1. **Cek versi terbaru dulu (read-only):**
   ```bash
   python3 tools/updater.py --check
   ```
   Tampilkan ke user: versi lokal saat ini, versi terbaru di GitHub, dan mode instalasi (`git` atau `zip`).
   - Jika `update_tersedia` adalah `false` (dan user tidak memaksa update ulang), beri tahu bahwa aplikasi sudah di versi terbaru dan selesai.
2. **Konfirmasi singkat** (kecuali user sudah eksplisit minta langsung update):
   *"Versi baru [versi_terbaru] tersedia (lokal: [versi_lokal]). Data pribadi kamu di folder `data/` akan dibackup dulu dan tidak disentuh. Lanjut update? (ya/tidak)"*
3. **Jalankan updater:**
   ```bash
   python3 tools/updater.py
   ```
   Updater otomatis:
   - Membuat backup pengaman `dashboard.html`, `seen-jobs.json`, `profil-prescreen.json`, `keyword-bank.json`, dan `inventory.json` ke `data/backups/pre-update-[stempel]/`.
   - Memperbarui lapisan mesin (lewat `git pull --ff-only` untuk user Git, atau mengunduh arsip resmi GitHub untuk user Download ZIP dengan daftar izin ketat).
   - Menjalankan `job_hunt.py board-upgrade-ui` otomatis jika tampilan Career HQ naik versi, sambil memverifikasi sha256 `#job-data` dan keutuhan tab riset user.
4. **Laporkan hasil jujur dari output JSON:**
   - Versi lama -> versi baru.
   - Mode (`git` / `zip`).
   - Lokasi folder backup pengaman (`backup_data`).
   - Status upgrade UI dashboard (`ui_upgrade.aksi`).
   - Jika ada error (mis. perubahan lokal di file mesin saat mode git, atau internet terputus), tampilkan pesan error apa adanya dan pastikan user tahu data di `data/` tidak tersentuh.
