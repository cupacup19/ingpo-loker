---
name: int-prep
description: Siapkan bahan riset perusahaan dan persiapan interview berformat 12 navigasi inti di Career HQ. Argumen: nama perusahaan, link JD opsional, draft atau update.
---

# /int-prep

Argumen = teks yang ditulis user sesudah `/int-prep`.

1. Pastikan `data/profil-kandidat.md` sudah ada (kalau belum, arahkan ke `/setup` dulu).
2. Baca `.claude/commands/int-prep.md`, `instruksi/task-7-int-prep.md`, dan `instruksi/task-5-riset.md`, lalu kerjakan langsung di percakapan ini.
3. Lakukan riset web dengan tool pencarian/baca URL yang tersedia di sesi. Catat sumber dan tanggal akses, tanpa fabrikasi.
4. Tulis tab perusahaan baru di dalam `<!-- USER-TABS-START --> ... <!-- USER-TABS-END -->` dan section di dalam `<!-- USER-RESEARCH-START --> ... <!-- USER-RESEARCH-END -->` pada `data/outputs/career-hq/dashboard.html`. Jangan pernah menyentuh blok `#job-data`.
5. Laporan dalam bahasa Indonesia.
