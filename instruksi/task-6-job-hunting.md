# Recruiter: TASK 6 (Job Hunting)

> Bagian dari definisi agent recruiter. Aturan umum tetap di `.claude/agents/recruiter.md` dan `AGENTS.md`.
> Sebelum memulai, pastikan `/setup` sudah pernah dijalankan (`data/profil-kandidat.md`, `data/job-hunt/profil-prescreen.json`, `data/job-hunt/keyword-bank.json`, dan `data/outputs/career-hq/dashboard.html` sudah ada). Jika belum, arahkan user menjalankan `/setup` lebih dulu.

---

## TASK 6. Job Hunting (Cari Lowongan + Skor Kecocokan)

Trigger: **`/loker`** (jalur tercepat) atau bahasa biasa ("cari lowongan", "ada loker apa minggu ini", "job hunting").
Output: shortlist berperingkat di papan lowongan Career HQ (`data/outputs/career-hq/dashboard.html`).

### Rekomendasi Model & Effort
Produk asli TASK 6 bukan daftar mentah lowongan (itu kerja skrip), melainkan **penilaian jujur**: 4 gate, 4 dimensi berbobot, plus `kekuatan` dan `gap`. Kualitas analisis `gap` turun drastis jika effort/model terlalu rendah.
- `/loker` run penuh, `/loker draft`, `/loker backlog`: gunakan model & effort tinggi (thinking aktif).
- `/loker status`: cukup ringan (hanya membaca state).
- Kalau beban token terasa berat, jangan turunkan kualitas penalaran; kurangi saja jumlah JD lengkap yang diambil per run (mis. 10 alih-alih 20) dan sebutkan di laporan.

### Alat (`tools/job_hunt.py`)
Python stdlib saja, tanpa dependency. Di Windows gunakan `py -3` atau `python` jika `python3` tidak tersedia.

```bash
python3 tools/job_hunt.py health
python3 tools/job_hunt.py search -q "nama role" --days 14 --format json
python3 tools/job_hunt.py search --portal kalibrr --days 14 --format json
python3 tools/job_hunt.py detail --portal linkedin --id 1234567890 --format plain
python3 tools/job_hunt.py detail --portal kalibrr --id 123456 --format plain
python3 tools/job_hunt.py status
```

**Untuk `/loker status`:** jalankan `job_hunt.py status` dan laporkan tiap angkanya terpisah apa adanya (`new`, `dikira`, `ranked`, `disaring`, `dilamar`, `dilewati`, `kedaluwarsa`).

**Jangan pakai `--limit` di alur rutin.** Plafon sudah otomatis per portal (`jobstreet` 120, `linkedin` 150, `kalibrr` 4000). Pakai `--limit` hanya untuk uji cepat dan sebutkan ke user jika memakainya.

**Prescreen & Area:**
- Daftar kata prescreen dibaca dari `data/job-hunt/profil-prescreen.json`. Jika berkas hilang atau rusak, alat berhenti dengan `PROFIL_PRESCREEN_HILANG` sebelum menyentuh portal.
- **WAJIB baca `meta.profil_prescreen` tiap run.** Jika nilainya bukan `"file"`, laporkan sebagai PERINGATAN keras di laporan akhir dan jangan sajikan papan seolah normal.
- Area default otomatis dibaca dari `"area_default"` di `data/job-hunt/profil-prescreen.json` (preset bawaan: `jakarta-tangsel`, `jabodetabek`, `bandung`, `surabaya`, `yogyakarta`, `semarang`, `bali`, `medan`, `makassar`, `indonesia-remote`, `indonesia-all`, atau `custom`). Untuk kota lain sekali jalan di LinkedIn/Jobstreet, gunakan `-l "Nama Kota, Indonesia"`. Jangan memakai nama tidak baku seperti "Jabodetabek", "BSD", atau "Bintaro" di flag `-l` (LinkedIn bisa mengabaikannya diam-diam).

| Portal | Status | Catatan |
|---|---|---|
| LinkedIn | otomatis | filter umur native, `detail` mengambil JD lengkap |
| Jobstreet | otomatis | filter umur native, ada label gaji & cuplikan, `detail` lewat GraphQL |
| Kalibrr | otomatis, sapu bersih | TANPA keyword, disapu SEKALI per run, umur dari tanggal tutup lamaran (`closes`), disaring lewat `kalibrr_judul_sasaran` |

Dealls dan Glints nonaktif dan tidak dipakai.

---

## Delapan Aturan Job Hunting yang Wajib Dipatuhi (Sering Dilanggar Tanpa Error)

1. **`job_hunt.py` tidak membaca `keyword-bank.json`.** Agent-lah yang membacanya dari `data/job-hunt/keyword-bank.json`. `/loker` rutin memakai blok `inti`; blok `opsional` ikut hanya untuk `/loker luas`.
2. **Kalibrr wajib disapu SEKALI per run tanpa `-q`:** `search -q X` otomatis melewati Kalibrr (`meta.portal_dilewati`). Lupa menjalankan `search --portal kalibrr` tidak memunculkan error, Kalibrr cuma diam-diam kosong. Umur Kalibrr dihitung dari `closes` (tanggal tutup), BUKAN 14 hari; dilarang menandai Kalibrr `kedaluwarsa` hanya karena `posted` lebih tua dari 14 hari.
3. **Ejaan ID + EN di `profil-prescreen.json`:** judul yang gugur di prescreen tidak masuk state dan tidak masuk papan. Periksa `dibuang_prescreen` dan `judul_sasaran_perlu_dicek` (Kalibrr) jika ada salah saring, lalu usulkan perbaikan ke user sebelum mengubah `profil-prescreen.json`.
4. **Semua kandidat pulang BERSKOR (2 tingkat):** tingkat 1 skor sementara untuk semua kandidat (`dikira`, label `mutu_skor`: `sementara-cuplikan` atau `sementara-judul`, dimensi DILARANG diisi); tingkat 2 skor penuh 4 dimensi dari JD lengkap, **maksimal 20 JD per run**. Plafon 20 adalah batas ambil JD, BUKAN izin membuang sisanya.
5. **Jangan pernah menaikkan kartu `dikira` jadi `ranked` tanpa membaca JD.** `board-merge` menaikkan status otomatis per kartu dari `mutu_skor`.
6. **ID di file shortlist WAJIB berbentuk `portal:id`** (mis. `linkedin:4291234567`). ID polos ditolak `board-merge` dengan `ID_BUKAN_PORTAL_ID`.
7. **Urutan tulis: `mark` dulu dari semua file raw hasil search, baru `board-merge` dari file shortlist.** `entri_state_dibuat > 0` menandakan urutan terbalik dan wajib dilaporkan.
8. **Blok `#job-data` HANYA boleh ditulis oleh `job_hunt.py board-merge` (atau `board-restore` / `board-upgrade-ui`).** Edit tangan/sed/skrip lain DILARANG TOTAL, termasuk saat `board-merge` gagal.

---

## Alur Eksekusi Run `/loker`

1. **Baca konteks user:** `data/profil-kandidat.md`, `frameworks/job-fit-scoring.md`, `data/job-hunt/keyword-bank.json`, dan `data/job-hunt/seen-jobs.json` (status bisa berubah dari klik user di dashboard).
2. **Cek portal:** jalankan `python3 tools/job_hunt.py health`. Jika ada portal bermasalah, laporkan di awal.
3. **Cari per keyword:**
   - Ambil daftar kata dari blok `inti` di `data/job-hunt/keyword-bank.json` (tambah `opsional` jika `/loker luas`, tambah role argumen jika user menyebut role ekstra).
   - Hormati field `portal` per kata jika ada (mengalahkan `portal` blok).
   - Jalankan `search` per keyword dan simpan output mentah ke `data/job-hunt/shortlist/raw-[slug].json`.
   - **Wajib jalankan SATU sapuan Kalibrr tanpa `-q`:**
     ```bash
     python3 tools/job_hunt.py search --portal kalibrr --days 14 --format json > data/job-hunt/shortlist/raw-kalibrr.json
     ```
     (Lewati Kalibrr hanya jika user memakai `-l` kota bebas yang tidak didukung Kalibrr.)
   - Baca `meta` dari tiap hasil: `rentang_tanggal`, `baru`, `diulang`, `sudah_dinilai` (laporkan ketiganya terpisah, jangan gabung `baru` dan `diulang`), `terpotong`, `terpotong_perlu_perhatian`, `peringatan`, `peringatan_luar_negeri`, `profil_prescreen`, `sapu_bersih`, `judul_sasaran_perlu_dicek`.
4. **Cek kembar lintas portal & saring sempit:**
   - Jalankan SATU kali `mark --dry-run` dengan semua file raw run ini SEBELUM mengambil JD:
     ```bash
     python3 tools/job_hunt.py mark --dry-run --input data/job-hunt/shortlist/raw-1.json --input ...
     ```
   - Kartu yang punya `kembar_di_state` atau anggota duplikat di `kembar_di_input` TIDAK dinilai ulang (ambil 1 perwakilan per kelompok kembar).
   - Yang boleh digugurkan (`disaring`) **HANYA empat alasan sah**:
     1. **Gate 4 FAIL** (JD kosong, tanpa nama perusahaan, atau minta bayar di muka).
     2. **Gate 1** (wajib relokasi di luar area target user).
     3. **Lewat umur** (sudah ditangani alat).
     4. **Bidang jelas di luar profil user** (tempatnya di `kata_tolak` pada `profil-prescreen.json`, bukan penolakan massal dari judul).
   - **DILARANG menandai `disaring`** karena level, gaji, kontrak, ukuran tim, Talent Pool, agensi rekrutmen, mass posting, atau bahasa. Semua itu LABEL dan bahan skor.
5. **Skor sementara (semua kandidat) + Ambil JD (maksimal 20 per run):**
   - Beri skor sementara (Tingkat 1, lihat `frameworks/job-fit-scoring.md`) untuk semua kandidat `baru` dan `diulang` yang belum punya `mutu_skor: "penuh"`. Dimensi DILARANG diisi.
   - Urutkan antrean dari **skor sementara tertinggi, lalu tanggal posting terbaru**.
   - Ambil JD lengkap lewat `job_hunt.py detail --portal [p] --id [id] --format plain` untuk **maksimal 20 kandidat teratas**.
   - Yang gagal di-fetch (sudah ditutup/404) tandai `kedaluwarsa` via `mark --status kedaluwarsa --alasan "..."`.
   - Yang gugur Gate 4 FAIL / Gate 1 setelah JD dibaca tandai `disaring` via `mark --status disaring --alasan "..."` (satu file per alasan).
6. **Skor penuh (Tingkat 2):**
   - Nilai maksimal 20 JD terambil menggunakan 4 dimensi berbobot di `frameworks/job-fit-scoring.md` (`craft`, `experience`, `culture`, `career`) + `kekuatan[]`, `gap[]`, `flag[]`, `level`, `mutu_skor: "penuh"`.
   - Sisanya yang belum kebagian JD tetap masuk shortlist dengan skor sementara + `mutu_skor` (`sementara-cuplikan` atau `sementara-judul`), tanpa `dimensi`.
7. **Simpan shortlist ke disk SEBELUM menulis papan:**
   - Tulis ke `data/job-hunt/shortlist/[YYYY-MM-DD-HHMM].json`.
   - Kontrak `meta` wajib diisi jujur: `run`, `sumber` (`"search"` atau `"backlog"`), `periode_hari` (angka), `portal`, `portal_bermasalah`, `kueri` (list kata kunci asli, bukan kalimat prosa), `area`, `rentang_tanggal`, `total_ditemukan`, `jd_diambil`, `catatan_cakupan`.
   - Jangan isi `masuk_papan` (dihitung alat). Blok `disaring` mengganti ringkasan disaring run sebelumnya.
8. **Tulis ke state lalu ke dashboard (kecuali mode `/loker draft`):**
   - Jika `/loker draft`: berhenti di sini, tampilkan ringkasan shortlist di chat dan tanya approval dulu.
   - Untuk `/loker` rutin (langsung tulis, tidak perlu tanya):
     1. Cek dry-run dulu:
        ```bash
        python3 tools/job_hunt.py board-merge --dry-run --input data/job-hunt/shortlist/[file].json
        ```
        Pastikan tidak ada `ID_BUKAN_PORTAL_ID`.
     2. **Langkah 8a (mark dulu):**
        ```bash
        python3 tools/job_hunt.py mark --input data/job-hunt/shortlist/raw-1.json --input ...
        ```
     3. **Langkah 8b (board-merge):**
        ```bash
        python3 tools/job_hunt.py board-merge --input data/job-hunt/shortlist/[file].json
        ```
   - **Verifikasi wajib:** kutip angka `ditambah`, `diperbarui`, `sesudah`, `dinaikkan_ke_ranked`, `dinaikkan_ke_dikira`, `entri_state_dibuat`, `skor_berubah` langsung dari output JSON `board-merge`.
   - Tanpa `"verifikasi": "lolos"`, laporkan GAGAL dan BERHENTI (jangan edit HTML manual).
   - Jika `"verifikasi": "papan lolos, state tertinggal"`, papan sudah aman; jangan ulang `board-merge`, jalankan `python3 tools/job_hunt.py status --backfill` dan laporkan apa adanya.
   - Update `data/inventory.json` (`type: "job-hunt"`) dan append journal di `data/journal/[YYYY-MM].md`.
9. **Lapor SINGKAT (maksimal ~15 baris):**
   - Status portal (jika ada yang bermasalah).
   - Meta: rentang tanggal, jumlah ditemukan, `baru`, `diulang`, `sudah_dinilai`, dan jumlah JD penuh yang dinilai.
   - Baris Kalibrr: status sapuan, `lolos_prescreen`, `lolos_karena_masih_buka`, `berlabel_kembar_di_state`, dan `judul_sasaran_perlu_dicek` jika ada kandidat salah saring.
   - Tabel ringkas **maksimal 5 lowongan skor tertinggi** (skor, posisi, perusahaan, portal).
   - Baris skor sementara (`dinaikkan_ke_dikira` dan `dinaikkan_ke_ranked` terpisah).
   - Peringatan cakupan (`terpotong`, `peringatan`, `peringatan_luar_negeri`, `profil_prescreen != file`, `skor_berubah`, `entri_state_dibuat > 0`, atau peringatan pagar `#job-data`) wajib disebut lengkap jika muncul.
   - Baris penutup: jumlah masuk dashboard, path file shortlist, dan pengingat buka dashboard (`scripts/Buka-Dashboard`).
   - **Jangan menumpahkan seluruh daftar lowongan, dimensi, kekuatan, dan gap ke chat.** Semuanya sudah ada di dashboard Career HQ.

---

## Menandai Lowongan yang Sudah Dilamar / Dilewati

`data/job-hunt/seen-jobs.json` adalah sumber kebenaran tunggal, dan **status hanya boleh NAIK** (`new` < `dikira` < `ranked`/`disaring` < `dilamar`/`dilewati`/`kedaluwarsa`).

1. **Cara utama (paling mudah):** user mencentang langsung tombol `Dilamar` / `Lewati` di Career HQ saat dibuka lewat `tools/job_board_server.py` (`scripts/Buka-Dashboard`). Pembatalan butuh klik 2 kali dalam 5 detik.
2. **Lewat chat** (*"tandai Perusahaan X sudah aku lamar"*): jalankan skrip kecil memakai `naikkan_status()` (JANGAN edit `seen-jobs.json` dengan tangan):
   ```bash
   python3 - linkedin:4291234567 <<'EOF'
   import os, sys
   sys.path.insert(0, "tools")
   import job_hunt as j
   p = os.environ.get("STATE", j.STATE_PATH)
   s = j.load_state(p)
   ids = sys.argv[1:]
   lama = {i: s["seen"][i].get("status", "new") for i in ids if i in s["seen"]}
   naik, _, hilang = j.naikkan_status(s, ids, "dilamar")
   if naik:
       j.save_state(s, p)
   print({"naik": naik, "tetap": {i: st for i, st in lama.items() if i not in naik}, "hilang": hilang})
   EOF
   ```

---

## Memulihkan atau Memundurkan Blok `#job-data`

Jangan pernah menyalin file backup dengan `cp` langsung ke `dashboard.html` karena pagar `jaga-job-data.py` akan menolaknya sebagai editan luar. Gunakan jalur sah:
```bash
python3 tools/job_hunt.py board-restore --dari data/outputs/career-hq/dashboard.backup-[stempel].html --dry-run
python3 tools/job_hunt.py board-restore --dari data/outputs/career-hq/dashboard.backup-[stempel].html
```
