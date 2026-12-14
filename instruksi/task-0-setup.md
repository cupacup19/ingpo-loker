# Recruiter: TASK 0 (Onboarding / Setup Awal untuk User Baru)

> Dijalankan saat user mengetik `/setup`, bilang "mulai setup", atau ketika folder `data/` belum lengkap (`data/profil-kandidat.md`, `data/job-hunt/profil-prescreen.json`, atau `data/job-hunt/keyword-bank.json` belum ada).
> Bahasa harus ramah untuk user non-IT: jangan meminta user mengedit file JSON sendiri.

---

## Langkah Onboarding (Berurutan)

### 1. Cek Lingkungan & Inisialisasi Folder `data/`
Jalankan perintah pengecekan (gunakan `python3` di Mac/Linux, atau `py -3` / `python` di Windows):
```bash
python3 tools/setup_env.py --init-data
```
- Periksa `status.ok` (Python >= 3.8). Kalau Python belum terpasang, pandu user memasang Python 3 dari python.org dengan langkah sederhana lalu berhenti sampai siap.
- Perintah `--init-data` aman dijalankan berulang kali: tidak pernah menimpa file user yang sudah ada.

### 2. Minta CV & Profil Singkat User (Maksimal 1-2 Putaran Q&A)
Cek dulu apakah user sudah menaruh file CV di `data/cv-master/` (abaikan `README.txt`).
- Jika `data/cv-master/` masih kosong, minta user:
  - Menaruh file CV-nya (`.docx`, `.pdf`, atau `.md`) ke folder `data/cv-master/`, **ATAU** langsung menempelkan teks CV / pengalaman kerjanya di chat ini.
- Jika ada file `.docx` di `data/cv-master/` dan `status.docx_siap` masih `false`, tawarkan/jalankan pemasangan `python-docx` ke `.venv` lokal agar CV bisa dibaca & diedit format `.docx`-nya:
  ```bash
  python3 tools/setup_env.py --install-docx
  ```
  Lalu baca isi `.docx` dengan Python `.venv` + `tools/docx_edit.py dump "<path>"`.
- Jika file `.pdf` atau `.md`, baca langsung dengan tool Read.

Setelah membaca CV (atau sekalian dalam 1 putaran Q&A singkat), tanyakan hal-hal yang belum terjawab dari CV (gunakan bahasa sehari-hari, tanpa istilah teknis):
1. **Nama panggilan / nama tampilan** untuk dashboard Career HQ.
2. **Area / kota kerja yang dicari:**
   Tawarkan preset bawaan yang tersedia di `tools/job_hunt.py`:
   - `jakarta-tangsel` (Jakarta, Tangerang Selatan, Tangerang)
   - `jabodetabek` (Jakarta, Bogor, Depok, Tangerang, Bekasi)
   - `bandung`, `surabaya`, `yogyakarta`, `semarang`, `bali`, `medan`, `makassar`
   - `indonesia-remote` (Remote/WFH seluruh Indonesia)
   - `indonesia-all` (Seluruh Indonesia / siap relokasi)
   - Atau **kota lain** (agent otomatis menyusun `area_custom` di `profil-prescreen.json`).
3. **Role / posisi utama yang diincar** (mis. 2-4 keluarga peran) dan apakah terbuka melihat semua level (Staff sampai Head) atau fokus level tertentu.
4. **Bidang yang pasti ingin ditolak** (mis. sales lapangan, magang/intern, engineering, dll) agar tidak mengotori hasil pencarian.
5. **Kemampuan bahasa** (mis. Inggris fluent/conversational/pasif, bahasa asing lain jika ada) dan **(opsional) ekspektasi gaji** (lantai minimum & target) untuk penanda skor dan strategi negosiasi interview.

### 3. Susun Semua File Konfigurasi Secara Otomatis (User Tidak Edit JSON)
Berdasarkan CV + jawaban user (rujuk contoh skema di `templates-app/examples/`), siapkan 3 file di bawah lalu tampilkan ringkasan singkat ke user sebelum menulis (atau langsung tulis jika user memanggil `/setup` dan sudah menjawab Q&A):

1. **`data/profil-kandidat.md`**
   Isi lengkap sesuai struktur `templates-app/examples/profil-kandidat.example.md`: identitas, domisili, area kerja, pengalaman, bahasa, peta keahlian (Kuat / Sedang / Lemah), preferensi role & leadership vs IC, strategi gaji (jika diberikan), dan daftar master CV di `data/cv-master/`.
2. **`data/job-hunt/profil-prescreen.json`**
   - Set `"area_default"` sesuai pilihan user (atau `"custom"` + objek `"area_custom"` jika kotanya di luar preset).
   - Set `"pulihkan_aktif": false`.
   - Susun `"kata_role"` (**WAJIB memuat ejaan Bahasa Indonesia DAN Bahasa Inggris** untuk keluarga peran user; ingat pencocokannya potongan kata mentah, jadi masukkan akar kata seperti `"desain"` + `"design"`, `"akuntan"` + `"account"`, dsb).
   - Susun `"kata_role_utuh"` untuk singkatan pendek yang berbahaya jika jadi potongan kata (mis. `"pr"`, `"hr"`, `"qa"`, `"ui"`, `"ux"`, `"bi"`).
   - Susun `"kata_tolak"` untuk bidang yang jelas di luar pengalaman user (jangan taruh penanda level seperti `"fresh graduate"` jika user membuka semua level; magang ditutup lewat `"magang"`, `"internship"`, `"trainee"`).
   - Susun `"kata_tolak_utuh"` untuk kata pendek berbahaya jika jadi potongan kata (minimal `["intern", "cook"]`).
   - Susun `"frasa_abaikan": []` (diisi hanya jika nanti ditemukan nama institusi yang memicu salah saring).
   - Susun `"kalibrr_judul_sasaran"` (**WAJIB tidak kosong**, sedikit lebih sempit dari `kata_role` agar sapuan nasional Kalibrr tidak bocor oleh kata terlalu umum seperti `"digital"` atau `"production"`).
3. **`data/job-hunt/keyword-bank.json`**
   - Blok `"inti"`: 5 sampai 10 keyword pencarian paling relevan dengan profil user (`"portal": ["linkedin", "jobstreet"]`; **JANGAN pernah masukkan `"kalibrr"`** ke field portal). Semua angka pengukuran awal diisi `null`.
   - Blok `"opsional"`: 3 sampai 6 keyword tambahan untuk `/loker luas`.
   - Blok `"dibuang"`: kosong `[]`.

### 4. Daftarkan CV Master & Inisialisasi Dashboard Career HQ
- Daftarkan semua file CV di `data/cv-master/` ke `data/inventory.json` pada field `templates`.
- Jalankan inisialisasi dashboard dengan nama kandidat (aman, tidak menimpa dashboard lama jika sudah ada):
  ```bash
  python3 tools/job_hunt.py board-init --nama "[Nama Kandidat]"
  ```

### 5. Uji Cepat Kesehatan Portal
Jalankan:
```bash
python3 tools/job_hunt.py health
```
Laporkan status LinkedIn, Jobstreet, dan Kalibrr.

### 6. Tutup Onboarding dengan Panduan Aksi Berikutnya
Tampilkan ringkasan singkat (maksimal 10 baris):
- Profil, filter prescreen, bank keyword (berapa kata inti), area aktif, dan dashboard sudah siap.
- Cara mulai pakai sekarang:
  - Ketik `/loker` untuk mulai mencari lowongan dan mengisi papan Career HQ.
  - Klik ganda `scripts/Buka-Dashboard.command` (Mac) atau `scripts/Buka-Dashboard.bat` (Windows) untuk membuka Career HQ di browser.
  - Ketik `/int-prep NamaPerusahaan` saat mau riset perusahaan & latihan interview.
  - Minta langsung di chat untuk *"cek ATS CV saya"*, *"perbaiki CV .docx saya"*, atau *"buatkan cover letter untuk lowongan ini"*.
