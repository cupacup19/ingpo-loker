---
description: Siapkan bahan riset & persiapan interview berformat 12 navigasi inti di Career HQ
argument-hint: [nama perusahaan] [link JD opsional] [draft | update]
---

# /int-prep

Arguments: `$ARGUMENTS`

**KERJAKAN DI MAIN THREAD (bukan subagent recruiter)** agar akses pencarian web (WebSearch/WebFetch) berjalan penuh.

1. Pastikan `data/profil-kandidat.md` sudah ada (jika belum, arahkan ke `/setup` dulu). Baca `instruksi/task-7-int-prep.md`, `instruksi/task-5-riset.md`, `data/profil-kandidat.md`, dan ringkasan CV di `data/cv-master/`.
2. Riset perusahaan dari argumen via pencarian web & ambil JD jika ada tautan/lampiran. Catat sumber berikut tanggal akses, tanpa fabrikasi, tandai estimasi apa adanya.
3. Hormati **5 pemicu Decision Gate** di `instruksi/task-7-int-prep.md`: jika ragu soal fase proses, role ganda, modul tambahan, atau konflik penempatan saat `update`, berhenti sebentar dan ajukan maksimal 1 kali konfirmasi singkat sebelum menulis dashboard.
4. Pastikan `data/outputs/career-hq/dashboard.html` ada (kalau belum, jalankan `tools/job_hunt.py board-init`). Tulis tab perusahaan baru di **awal dalam** `<!-- USER-TABS-START --> ... <!-- USER-TABS-END -->` dan section lengkap (12 Navigasi Inti + modul kondisional sesuai fase) di dalam `<!-- USER-RESEARCH-START --> ... <!-- USER-RESEARCH-END -->`.
5. **Arsip perusahaan lama read-only** (jangan hapus atau susun ulang). **Blok `#job-data` HARAM disentuh.**
6. Jika argumen memuat `draft`: tampilkan kerangka dan temuan utama di chat dulu tanpa menulis ke dashboard.
7. Sesudah menulis ke dashboard: update `data/inventory.json` (`type: "research"`, path `data/outputs/career-hq/dashboard.html`) dan append journal di `data/journal/[YYYY-MM].md`.

Aturan lengkap ada di `instruksi/task-7-int-prep.md`.
