# Changelog

Semua perubahan penting pada **ingpo-loker** dicatat di sini.
Format mengikuti [Semantic Versioning](https://semver.org/).

## [1.0.0] - 2026-12-15

### Fitur Pertama (Rilis Publik)
- **Onboarding percakapan (`/setup`)**: user non-IT cukup taruh CV dan jawab beberapa pertanyaan singkat; agent otomatis menyiapkan profil kandidat, filter prescreen, bank keyword, dan dashboard Career HQ kosong.
- **Job Hunting Otomatis (`/loker`)**: mencari lowongan di LinkedIn, Jobstreet, dan sapuan bersih Kalibrr, dedup lintas run & lintas portal, skor kecocokan 2 tingkat (skor sementara + skor penuh 4 dimensi), serta dukungan area multi-kota seluruh Indonesia (`jakarta-tangsel`, `jabodetabek`, `bandung`, `surabaya`, `yogyakarta`, `semarang`, `bali`, `medan`, `makassar`, `indonesia-remote`, `indonesia-all`, plus area custom per profil).
- **Dashboard Career HQ Persisten (`tools/job_board_server.py`)**: satu halaman lokal (`http://localhost:8765`) dengan dua ruang kerja (Papan Lowongan + Riset Lamaran), centang status tersimpan langsung ke `data/job-hunt/seen-jobs.json`, dilindungi pagar sidik jari `#job-data`.
- **Suite Dokumen Lamaran Lengkap**: sempurnakan CV (aturan Harvard + rumus X-Y-Z), edit `.docx` in-place tanpa ubah format (`tools/docx_edit.py` dengan `.venv` otomatis), cover letter dari JD, ATS Checker (/100), dan copywriting info hiring.
- **Riset Perusahaan & Persiapan Interview (`/int-prep`)**: kontrak 12 navigasi inti + 7 modul kondisional by-stage + navigasi custom, lengkap dengan latihan jawaban ID dan EN.
- **Update Aman Tanpa Kehilangan Data (`/update` & `tools/updater.py`)**: mendukung user hasil `git clone` maupun Download ZIP, menjaga folder `data/` 100% utuh, serta upgrade UI dashboard otomatis (`job_hunt.py board-upgrade-ui`) tanpa menghilangkan daftar lowongan atau arsip riset.
- **Kompatibel Lintas Platform & OS**: siap pakai di Claude Code/Desktop (Code/Cowork), Codex, Antigravity Desktop/IDE, VS Code, Orca, dan T3 Code untuk Windows dan macOS.
