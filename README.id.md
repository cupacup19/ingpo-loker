# ingpo-loker

> [English](README.md) | **Bahasa Indonesia**

Asisten pencarian kerja & karier pribadi berbasis AI yang berjalan **100% lokal di komputer kamu** (Windows dan macOS). Dirancang agar bisa dipakai siapa saja, termasuk pengguna tanpa latar belakang IT.

Semua data pribadimu (CV, profil kandidat, daftar lowongan, status lamaran, dan catatan interview) tersimpan **hanya di laptop kamu sendiri** di dalam folder `data/`, tidak pernah diunggah ke server mana pun.

---

## Fitur Utama

1. **Cari Lowongan Otomatis + Skor Kecocokan (`/loker`)**
   - Menarik lowongan aktif dari **LinkedIn**, **Jobstreet**, dan **Kalibrr** untuk berbagai kota di Indonesia (Jakarta/Tangsel, Jabodetabek, Bandung, Surabaya, Yogyakarta, Semarang, Bali, Medan, Makassar, Remote, seluruh Indonesia, hingga area custom).
   - Otomatis menyaring duplikat lintas hari dan lintas portal, lalu memberi **skor kecocokan (/100)** lengkap dengan **kekuatan**, **gap jujur**, dan **flag penting** (Talent Pool, agensi rekrutmen, syarat bahasa, kisaran gaji).
2. **Dashboard Career HQ Lokal (`scripts/Buka-Dashboard`)**
   - Tampilan web rapi di browser lokal (`http://localhost:8765`) dengan dua ruang kerja: **Papan Lowongan** dan **Riset Lamaran**.
   - Centang `Dilamar` atau `Lewati` di dashboard langsung tersimpan ke catatan lokal dan dibaca otomatis oleh AI pada pencarian berikutnya.
3. **Riset Perusahaan & Persiapan Interview (`/int-prep`)**
   - Menyiapkan panduan interview terstruktur **12 bagian inti** (profil perusahaan, bedah lowongan, orang kunci, kompetitor, strategi gaji, bridge CV, gap jujur, perkenalan diri format STAR ID & EN, latihan pertanyaan tajam + FAQ HR ID & EN, pertanyaan balik ID & EN, dan sumber terverifikasi) ditambah **7 modul kondisional** sesuai tahap lamaran.
4. **Sempurnakan CV & Edit `.docx` Tanpa Merusak Format**
   - Menyusun CV baru sesuai aturan **Harvard Resume** + rumus **X-Y-Z** (Google) yang ramah ATS.
   - Bisa langsung mengedit teks CV `.docx` kamu in-place (`tools/docx_edit.py`) tanpa mengacak-acak font, margin, tabel, atau layout, dan tidak pernah menimpa file CV asli.
5. **Cover Letter, ATS Checker (`/100`), Red Flag Checker, dan Info Hiring**
   - Membuat cover letter formal yang pas dengan deskripsi lowongan (JD).
   - Mengaudit skor kelayakan ATS CV kamu dari 0 sampai 100 beserta daftar perbaikan prioritas.
   - Membantu menilai red flag saat proses rekrutmen berjalan.
   - Menulis copywriting pengumuman hiring jika kamu/tim sedang membuka lowongan.

---

## Rekomendasi Aplikasi & Akun AI

> **Rekomendasi Penting:** Untuk mendapatkan hasil analisis lowongan, perbaikan CV, dan riset interview yang maksimal serta proses setup paling mulus, **sangat disarankan menggunakan akun AI berbayar** (seperti Claude Pro/Max, ChatGPT Plus/Pro, atau Gemini berbayar).

Kamu cukup memilih **salah satu** aplikasi berikut untuk membuka folder `ingpo-loker`:

- **Paling mudah untuk pengguna non-IT:**
  - **Claude Desktop** (pakai mode **Code** / **Cowork** yang bisa mengakses folder lokal dan terminal)
  - **Codex App** (OpenAI)
  - **Antigravity Desktop** (Google)
- **Untuk pengguna IT / Developer:**
  - **VS Code**, **Antigravity IDE**, **Orca**, **T3 Code**, atau **Claude Code CLI**

*(Catatan: chat web biasa yang tidak bisa mengakses folder lokal komputer belum didukung pada versi v1.0 ini.)*

---

## Persiapan (Cukup Sekali Saja)

1. **Pasang Python 3** (gratis, jika belum ada di komputer kamu):
   - Unduh dari [python.org/downloads](https://www.python.org/downloads/).
   - **Khusus pengguna Windows:** pada layar instalasi pertama, WAJIB centang kotak **"Add python.exe to PATH"** sebelum klik *Install Now*.
2. **Unduh `ingpo-loker`:**
   - **Cara termudah (tanpa paham Git):** klik tombol hijau **Code** di halaman GitHub ini -> pilih **Download ZIP** -> ekstrak (Extract All) ke folder pilihanmu (mis. `Documents/ingpo-loker`).
   - **Cara via Git (opsional):**
     ```bash
     git clone https://github.com/cupacup19/ingpo-loker.git
     ```

---

## Cara Mulai dalam 3 Langkah

1. **Buka folder `ingpo-loker`** dari aplikasi AI pilihanmu (Claude Desktop Code/Cowork, Codex, Antigravity Desktop, VS Code, Orca, atau T3 Code).
2. **Ketik perintah setup awal di chat AI:**
   ```text
   /setup
   ```
   *(Atau cukup tulis biasa: "Mulai setup ingpo-loker untuk saya".)*
   AI akan memandumu langkah demi langkah dengan bahasa sehari-hari:
   - Meminta kamu menaruh file CV (`.docx`, `.pdf`, atau `.md`) ke folder `data/cv-master/` (atau tempel teks CV di chat).
   - Menanyakan 4-5 pertanyaan singkat (domisili/kota incaran, posisi yang dicari, bidang yang ditolak, bahasa, dan ekspektasi gaji opsional).
   - Otomatis membuat seluruh file konfigurasi dan dashboard awal untukmu. **Kamu tidak perlu mengedit file JSON sendiri.**
3. **Mulai cari lowongan & buka dashboard:**
   - Ketik `/loker` di chat AI untuk mulai mencari dan memberi skor lowongan.
   - Buka folder `scripts/`, lalu **klik ganda**:
     - **Windows:** `Buka-Dashboard.bat`
     - **Mac:** `Buka-Dashboard.command`
     *(Khusus Mac saat pertama kali klik ganda: jika muncul peringatan keamanan, klik kanan file -> pilih **Open** -> klik **Open**.)*

---

## Daftar Perintah Harian

| Perintah / Contoh Chat | Kegunaan |
|---|---|
| `/setup` | Setup awal atau memperbarui profil kandidat |
| `/loker` | Cari lowongan 14 hari terakhir (LinkedIn, Jobstreet, Kalibrr) + skor ke dashboard |
| `/loker 7` | Cari lowongan 7 hari terakhir |
| `/loker luas` | Sapuan lebih luas (ikutkan keyword cadangan) |
| `/loker digital marketing` | Tambah 1 role ekstra di luar bank keyword rutin |
| `/loker status` | Cek ringkasan jumlah lowongan (baru, antre, ranked, dilamar, dilewati) |
| `/loker backlog` | Lanjutkan membaca JD lengkap dari antrean lowongan yang belum kebagian |
| `/loker draft` | Tampilkan hasil pencarian di chat dulu tanpa langsung menulis ke dashboard |
| `/int-prep NamaPerusahaan` | Riset perusahaan + panduan interview 12 bagian inti ke tab Riset Lamaran |
| `/int-prep NamaPerusahaan [link JD]` | Sama, sekaligus membedah deskripsi lowongan dari tautan tersebut |
| `/int-prep NamaPerusahaan update` | Tambahkan intel pasca-interview, jadwal, atau offering ke tab perusahaan yang sudah ada |
| `"Cek ATS CV saya"` | Audit skor ATS (/100) + daftar perbaikan prioritas |
| `"Perbaiki CV .docx saya untuk lowongan ini"` | Edit copywriting CV `.docx` tanpa merusak layout (tersimpan sebagai file baru) |
| `"Buatkan cover letter untuk lowongan ini"` | Buat cover letter formal berbasis CV master + JD |
| `"Buatkan copywriting info hiring untuk posisi X"` | Buat pengumuman open recruitment untuk LinkedIn/Instagram |
| `/update` | Cek dan pasang pembaruan terbaru dari GitHub secara aman |

---

## Cara Update / Patch Tanpa Kehilangan Data

Aplikasi ini memisahkan tegas **Lapisan Mesin** (kode, prompt, tampilan dashboard) dan **Lapisan Data Pribadi** (seluruh folder `data/`). Saat ada perbaikan parser lowongan, fitur baru, atau perbaikan bug di GitHub, data kamu **tidak akan hilang atau tertimpa**.

Pilih salah satu cara paling mudah:
1. **Lewat chat AI:** ketik `/update` (atau bilang *"update ingpo-loker"*).
2. **Klik ganda (tanpa buka AI):** buka folder `scripts/` lalu klik ganda:
   - **Windows:** `Update-Aplikasi.bat`
   - **Mac:** `Update-Aplikasi.command`

**Apa yang dilakukan updater secara otomatis?**
- Bekerja untuk user hasil **Download ZIP** maupun hasil **`git clone`**.
- Otomatis membuat **backup pengaman** (`dashboard.html`, `seen-jobs.json`, profil, dan inventory) ke `data/backups/pre-update-.../` sebelum menyentuh file apa pun.
- Hanya memperbarui file mesin dan **melewati 100% isi folder `data/` dan `.venv/`**.
- Jika ada pembaruan tampilan Career HQ, otomatis memindahkan seluruh data lowongan (`#job-data`, diverifikasi sha256) dan semua tab riset perusahaan kamu ke tampilan baru tanpa kehilangan satu baris pun.

---

## Fitur Edit `.docx` (Opsional)

Pencarian lowongan dan dashboard Career HQ berjalan langsung tanpa install tambahan apa pun. Khusus untuk membaca dan mengedit file CV `.docx` in-place, dibutuhkan pustaka `python-docx` yang akan dipasang otomatis ke folder lokal `.venv/` (aman dan tidak mengganggu Python sistem).

AI akan otomatis menjalankannya saat dibutuhkan, atau kamu bisa klik ganda:
- **Windows:** `scripts/Siapkan-Edit-Docx.bat`
- **Mac:** `scripts/Siapkan-Edit-Docx.command`

---

## Privasi & Keamanan

- Seluruh CV, profil kandidat, riwayat lowongan, dan arsip riset kamu hanya hidup di folder `data/` lokal di komputer kamu (dan masuk `.gitignore`).
- File CV di `data/cv-master/` bersifat *read-only*: AI tidak pernah menimpa file aslimu.
- Server dashboard (`tools/job_board_server.py`) hanya berjalan di `127.0.0.1` (localhost) dan tidak bisa diakses dari jaringan luar.

---

## Lisensi

Dirilis bebas untuk publik di bawah [MIT License](LICENSE).
