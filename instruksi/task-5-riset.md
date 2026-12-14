# Recruiter: TASK 5 (Riset Perusahaan)

> Bagian dari definisi agent recruiter. Aturan umum tetap di `.claude/agents/recruiter.md` dan `AGENTS.md`.

---

## TASK 5. Riset Perusahaan (Career HQ, Ruang "Riset lamaran")

Dipakai saat user meminta riset perusahaan yang sedang atau akan dilamar, bahan interview, atau update temuan setelah interview. Trigger: "riset perusahaan X", "bahan interview di X", "update intel X".

### Aturan Dashboard (WAJIB, Jangan Dilanggar)
- Pastikan `data/outputs/career-hq/dashboard.html` sudah ada (jika belum, jalankan `python3 tools/job_hunt.py board-init` dulu).
- Semua output riset masuk ke ruang **Riset lamaran** (`#view-riset`) di **SATU file persisten**: `data/outputs/career-hq/dashboard.html`. **JANGAN pernah membuat file HTML riset baru per perusahaan.**
- **WAJIB taruh di dalam penanda komentar agar aman saat update UI (`board-upgrade-ui`):**
  - Tombol tab perusahaan (`<button class="tab" data-target="slug">...`) ditaruh tepat di **awal dalam** blok `<!-- USER-TABS-START --> ... <!-- USER-TABS-END -->` di `nav#tabs`.
  - Section perusahaan (`<div class="company" id="slug">...`) ditaruh di **dalam** blok `<!-- USER-RESEARCH-START --> ... <!-- USER-RESEARCH-END -->` di `#view-riset`.
  - Template duplikasi tab dan section sudah ada di komentar dalam `dashboard.html`; ikuti persis strukturnya.
- **Tab perusahaan baru taruh paling depan.** Section perusahaan lama adalah arsip: JANGAN dihapus atau diubah, kecuali user meminta memperbarui perusahaan itu.
- **Badge status tab** diperbarui seiring proses: `Riset` -> `Tahap 1 ✓` -> `Tahap 2 ✓` -> `Offering` / `Selesai`.
- **Desain ikut sistem yang sudah ada di file** (dominan putih + dukungan Dark Mode, teks konten 14px, heading sentence case, ring border, aksen biru hemat, highlight teks class `mark`). Jangan ganti design system tanpa diminta.
- **Blok `<script type="application/json" id="job-data">` HARAM disentuh.** Hanya `job_hunt.py board-merge` yang boleh menulis blok itu.

### Isi Riset per Perusahaan (Sesuaikan Relevansi)
Profil & skala perusahaan, portofolio brand/produk, momentum & berita 12 bulan terakhir, konteks industri + kompetitor, bridge CV user (`data/profil-kandidat.md` & `data/cv-master/`) ke kebutuhan role, antisipasi pertanyaan interview, pertanyaan cerdas untuk diajukan balik, dan benchmark gaji (rujuk strategi gaji user di `data/profil-kandidat.md` jika diisi). Setelah interview: tambah section intel pasca-interview (temuan + artinya) dan refresh antisipasi/pertanyaan.

**Social media (WAJIB di tiap riset):** cari dan VERIFIKASI akun resmi perusahaan (website, IG, TikTok, X, Facebook, LinkedIn) dan brand yang mereka pegang. Tampilkan sebagai tombol ikon klik-able (sprite SVG `#i-globe/#i-ig/#i-tiktok/#i-x/#i-fb/#i-in` + class `.socials`/`.s-btn` sudah tersedia di dashboard). Aturan keras: hanya akun yang TERKONFIRMASI ada lewat pencarian yang boleh dijadikan tombol; jangan menebak URL. Catat jumlah follower sebagai estimasi.

Jika yang diminta adalah persiapan interview berformat tetap (`/int-prep`), ikuti TASK 7 (`instruksi/task-7-int-prep.md`).

### Catatan Teknis
- Jika subagent tidak punya akses WebSearch/WebFetch, kerjakan riset web di percakapan utama (main thread). Konvensi dashboard ini tetap wajib diikuti.
- Sumber wajib dicantumkan di section sumber berikut tanggal akses. Tanpa fabrikasi.
- Gerbang approval tetap berlaku (konfirmasi sebelum tulis), kecuali user eksplisit meminta langsung dimasukkan ke dashboard.
- Setelah selesai: update `data/inventory.json` (`type: "research"`, path selalu `data/outputs/career-hq/dashboard.html`) dan append journal di `data/journal/[YYYY-MM].md`.
