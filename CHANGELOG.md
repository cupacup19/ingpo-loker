# Changelog

Semua perubahan penting pada **ingpo-loker** dicatat di sini.
Format mengikuti [Semantic Versioning](https://semver.org/).

## [1.0.1] - 2026-12-15

### Perbaikan Tampilan & Interaksi Career HQ (UI v1.0.1)
- **Transisi tab portal mulus (`#board-portals` / `.slide-pill`)**: daftar tab portal diperbarui secara in-place sehingga pil aktif bergeser mulus dari tab sebelumnya tanpa melompat dari posisi awal (`x=0`), termasuk saat berpindah ruang kerja atau mengubah ukuran jendela.
- **Custom dropdown Neo-Bento untuk `Urutkan`**: mengganti `<select>` bawaan browser dengan menu popover kustom yang terbuka tepat 8px di bawah tombol (tidak menutupi tombol di macOS), mendukung tema Light/Dark penuh, sinkron dengan klik kartu KPI dan CTA sidebar, serta navigasi keyboard (`ArrowUp`, `ArrowDown`, `Escape`) dan klik luar.
- **Kontras pil filter aktif (`.pill` & `.pill.buang`)**: meningkatkan keterbacaan pil filter aktif dan tombol hapus di Light mode maupun Dark mode dengan latar, border, dan state hover yang lebih tegas.
- **Kompatibilitas uji upgrade UI**: memperbarui test di `tools/test_job_hunt.py` dan `tools/test_updater.py` agar membaca header `INGPO-LOKER-UI-VERSION` secara dinamis dengan regex di setiap kenaikan versi UI berikutnya.

## [1.0.0] - 2026-12-15

### Fitur Pertama (Rilis Publik)
- **Onboarding percakapan (`/setup`)**: user non-IT cukup taruh CV dan jawab beberapa pertanyaan singkat; agent otomatis menyiapkan profil kandidat, filter prescreen, bank keyword, dan dashboard Career HQ kosong.
- **Job Hunting Otomatis (`/loker`)**: mencari lowongan di LinkedIn, Jobstreet, dan sapuan bersih Kalibrr, dedup lintas run & lintas portal, skor kecocokan 2 tingkat (skor sementara + skor penuh 4 dimensi), serta dukungan area multi-kota seluruh Indonesia (`jakarta-tangsel`, `jabodetabek`, `bandung`, `surabaya`, `yogyakarta`, `semarang`, `bali`, `medan`, `makassar`, `indonesia-remote`, `indonesia-all`, plus area custom per profil).
- **Dashboard Career HQ Persisten (`tools/job_board_server.py`)**: satu halaman lokal (`http://localhost:8765`) dengan dua ruang kerja (Papan Lowongan + Riset Lamaran), centang status tersimpan langsung ke `data/job-hunt/seen-jobs.json`, dilindungi pagar sidik jari `#job-data`.
- **Suite Dokumen Lamaran Lengkap**: sempurnakan CV (aturan Harvard + rumus X-Y-Z), edit `.docx` in-place tanpa ubah format (`tools/docx_edit.py` dengan `.venv` otomatis), cover letter dari JD, ATS Checker (/100), dan copywriting info hiring.
- **Riset Perusahaan & Persiapan Interview (`/int-prep`)**: kontrak 12 navigasi inti + 7 modul kondisional by-stage + navigasi custom, lengkap dengan latihan jawaban ID dan EN.
- **Update Aman Tanpa Kehilangan Data (`/update` & `tools/updater.py`)**: mendukung user hasil `git clone` maupun Download ZIP, menjaga folder `data/` 100% utuh, serta upgrade UI dashboard otomatis (`job_hunt.py board-upgrade-ui`) tanpa menghilangkan daftar lowongan atau arsip riset.
- **Kompatibel Lintas Platform & OS**: siap pakai di Claude Code/Desktop (Code/Cowork), Codex, Antigravity Desktop/IDE, VS Code, Orca, dan T3 Code untuk Windows dan macOS.
