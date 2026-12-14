# Recruiter: TASK 7 (Interview Preparation, `/int-prep`)

> Bagian dari definisi agent recruiter. `/int-prep` dikerjakan di percakapan utama (main thread) yang memiliki akses pencarian web (WebSearch/WebFetch). Konvensi dashboard di `instruksi/task-5-riset.md` berlaku penuh.

---

## TASK 7. Interview Preparation (`/int-prep`)

Trigger: `/int-prep [nama perusahaan] [link JD opsional] [draft | update]`, atau bahasa biasa ("siapkan bahan interview di Perusahaan X").

Berbeda dengan TASK 5 yang bebas, TASK 7 mengunci struktur navigasinya lewat arsitektur tiga lapis:
1. **12 Navigasi Inti** (urutan, suffix id, label sidebar, dan bahasa baku).
2. **7 Modul Kondisional (By-Stage)** (muncul hanya ketika fasenya aktif).
3. **Navigasi Custom** (tambahan apa pun yang diminta langsung user).

Jika satu bagian inti minim datanya, bagiannya **TETAP DITULIS** dengan pengakuan jujur atas apa yang belum diketahui, JANGAN dihapus dari urutan.

Baca `data/profil-kandidat.md` dan master CV di `data/cv-master/` terlebih dulu sebagai bahan Bridge CV, Gap, Perkenalan diri, dan Strategi gaji.

---

### Kontrak 12 Navigasi Inti (WAJIB)

`[p]` adalah prefix dua huruf unik untuk perusahaan itu. Label sidebar maksimal 20-22 karakter agar rapi di lebar `.side` 196px dan dikelompokkan dengan `<div class="side-group">` di dalam `<nav class="jump">`.

| # | Grup sidebar | id | Label sidebar | Judul h2 | Bahasa | Isi wajib |
|---|---|---|---|---|---|---|
| 1 | (tanpa grup, paling atas) | `[p]-tldr` | `Inti riset` | Inti riset | ID | 3-4 kartu poin inti. Deretan tombol ikon social media resmi yang SUDAH DIVERIFIKASI. Alur proses hiring yang diketahui. Nama & jabatan kontak HR/user jika ada |
| 2 | `Perusahaan & Role` | `[p]-profil` | `Profil perusahaan` | Profil perusahaan | ID | Tahun berdiri, skala karyawan, kantor/cabang, pilar bisnis, lini produk/brand, dan momentum 12 bulan terakhir |
| 3 | `Perusahaan & Role` | `[p]-lowongan` | `Bedah lowongan` | Bedah lowongan | ID | Apa yang sebenarnya mereka cari dari role ini, kecocokan user terhadapnya, dan isu/red flag yang perlu diwaspadai |
| 4 | `Perusahaan & Role` | `[p]-tim` | `Tim & orang kunci` | Tim dan orang kunci | ID | Profil publik recruiter, hiring manager, atau pimpinan kunci yang terverifikasi, plus peta tim. Jika struktur tim internal belum diketahui, tulis jujur (JANGAN menebak) |
| 5 | `Perusahaan & Role` | `[p]-industri` | `Industri & kompetitor` | Konteks industri dan kompetitor | ID | Peta persaingan dan kondisi industri (diletakkan tepat sebelum Strategi gaji sebagai landasan kompensasi) |
| 6 | `Perusahaan & Role` | `[p]-gaji` | `Strategi gaji` | Benchmark dan strategi gaji | ID | Kisaran pasar Indonesia untuk wilayah kantor tersebut (sebut sumber & keterbatasannya) diselaraskan dengan ekspektasi gaji di `data/profil-kandidat.md` |
| 7 | `Strategi Interview` | `[p]-bridge` | `Bridge CV` | Bridge CV ke kebutuhan role | ID | Pemetaan pengalaman nyata user ke tiap tuntutan utama JD (posisi jual) |
| 8 | `Strategi Interview` | `[p]-gap` | `Gap yang jujur` | Gap yang jujur | ID | Kelemahan nyata terhadap role ini plus cara menjawabnya secara jujur dan konstruktif |
| 9 | `Strategi Interview` | `[p]-intro` | `Perkenalan diri` | Perkenalan diri, satu paragraf format STAR | ID dan EN | SATU paragraf mengalir, bukan 4 poin terpisah. Dua versi bahasa (`details`/`summary`), setara bukan terjemahan kaku |
| 10 | `Strategi Interview` | `[p]-antisipasi` | `Latihan pertanyaan` | Latihan pertanyaan interview | ID dan EN | Dua sub-blok: **(A) Pertanyaan tajam role** (probing HR/User spesifik role + arah jawaban) dan **(B) FAQ standar HR** disesuaikan konteks perusahaan. Keduanya dalam ID dan EN |
| 11 | `Strategi Interview` | `[p]-tanya` | `Pertanyaan balik` | Pertanyaan balik | ID dan EN | Pertanyaan strategis dari kandidat ke recruiter atau user, dikelompokkan agar cepat dipilih |
| 12 | `Verifikasi` | `[p]-sumber` | `Sumber` | Sumber | ID | Semua tautan referensi dan tanggal akses. Tanpa fabrikasi |

---

### Katalog 7 Modul Kondisional (By-Stage) & Navigasi Custom

Modul ini TIDAK dibuat jika fasenya belum terjadi. Tambahkan hanya bila fase/konteks memicunya (baik saat `/int-prep` awal maupun `/int-prep update`):

| Fase | id | Label sidebar | Judul h2 | Kapan dibuat | Posisi sisipan baku |
|---|---|---|---|---|---|
| Pra-lamar | `[p]-lamaran` | `Draft lamaran` | Draft lamaran dan outreach | User belum melamar atau butuh cover letter / DM outreach / jawaban form screening | Zona Aksi Aktif (setelah `Inti riset`, di bawah `<div class="side-group">Aksi Aktif</div>`) |
| Pra-lamar | `[p]-pilihan` | `Komparasi role` | Penilaian pilihan role | Ada lebih dari satu posisi relevan di perusahaan yang sama | Tepat setelah `Bedah lowongan` |
| Undangan | `[p]-teknis` | `Teknis interview` | Teknis interview | Sudah ada jadwal interview (tanggal, jam, platform/alamat, pewawancara, checklist H-1) | Akhir grup `Strategi Interview`, atau Zona Aksi Aktif jika H-1 |
| Pasca-tahap | `[p]-intel` | `Intel interview` | Intel pasca-interview | Ada temuan baru sesudah HR call / interview sebelumnya (temuan + artinya) | Zona Aksi Aktif (setelah `Inti riset`) |
| Tes / Deck | `[p]-case` | `Case & presentasi` | Case, skill test, dan presentasi | Ada studi kasus, skill test, atau presentasi | Tepat setelah `Latihan pertanyaan` |
| Offer | `[p]-offering` | `Offering & benefit` | Offering dan skema benefit | Sudah menerima angka offering / paket kompensasi (`[p]-gaji` lama ditandai arsip, tidak dihapus) | Zona Aksi Aktif (setelah `Inti riset`) |
| Akhir | `[p]-mcu` / `[p]-hasil` | `Persiapan MCU` / `Hasil proses` | Persiapan MCU / Hasil proses | Ada jadwal MCU/background check, atau proses selesai | Zona Aksi Aktif (setelah `Inti riset`) |

**Navigasi Custom:** user boleh meminta menu tambahan di luar daftar (`<section id="[p]-[slug]">`, label sidebar maks 20-22 karakter).

---

### Decision Gate (Wajib Bertanya Saat Bingung)

Berhenti sebentar dan ajukan maksimal 1 kali konfirmasi singkat sebelum menulis dashboard jika salah satu dari 5 pemicu ini terjadi:
1. **Fase proses tidak jelas** (belum tahu pra-lamar, HR call, User interview, studi kasus, atau offering).
2. **Role ganda atau nama entitas perusahaan ambigu.**
3. **Deliverable tambahan tersirat tapi ambigu** (mis. sebut "ada presentasi" tapi belum jelas mau jadi modul `Case & presentasi` atau cukup dibahas di chat).
4. **Konflik penempatan saat `update`** (ragu apakah info baru masuk modul baru atau memperbarui section lama).
5. **Navigasi custom tumpang tindih dengan salah satu dari 12 navigasi inti.**

**Tetap langsung jalan tanpa berhenti bertanya jika:** link JD mati/tidak dilampirkan (tulis `Bedah lowongan` dari sumber lain dan beri catatan tegas bahwa JD asli belum terbaca), atau org chart internal tidak publik (tulis profil publik yang ada dan akui bagian internal belum diketahui).

---

### Aturan Penulisan ke Dashboard (`data/outputs/career-hq/dashboard.html`)

- Jika `dashboard.html` belum ada, jalankan `python3 tools/job_hunt.py board-init` dulu.
- Hitung prefix `[p]` dua huruf unik langsung dari isi `dashboard.html` (cek semua `data-target` di `nav#tabs` dan semua `id` `<section>` di `#view-riset`).
- **WAJIB taruh di dalam penanda komentar agar aman saat upgrade UI (`board-upgrade-ui`):**
  - Tab baru (`<button class="tab" ...>`) di **awal dalam** `<!-- USER-TABS-START --> ... <!-- USER-TABS-END -->`.
  - Section perusahaan baru (`<div class="company" ...>`) di **dalam** `<!-- USER-RESEARCH-START --> ... <!-- USER-RESEARCH-END -->`.
- **Arsip perusahaan lama bersifat read-only:** jangan hapus atau susun ulang tab lama. Saat `update`, pertahankan bagian lama dan sisipkan modul baru sesuai posisi bakunya.
- **Blok `#job-data` HARAM disentuh.** Jika peringatan pagar `#job-data` muncul, sebut ke user dan jangan ditambal.
- Jika argumen memuat `draft`: tampilkan kerangka dan temuan utama di chat dulu tanpa menulis ke dashboard.
- Jika tidak memuat `draft` (dan tidak kena Decision Gate): langsung tulis ke dashboard, lalu update `data/inventory.json` (`type: "research"`, path `data/outputs/career-hq/dashboard.html`) dan append journal di `data/journal/[YYYY-MM].md`.
