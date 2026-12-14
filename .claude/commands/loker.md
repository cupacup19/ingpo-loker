---
description: Cari lowongan kerja terbaru + skor kecocokan ke papan Career HQ
argument-hint: [role] [jumlah hari] [luas | status | backlog | draft]
---

# /loker

Arguments: `$ARGUMENTS`

Delegate ke agent **recruiter** (atau kerjakan langsung sesuai instruksi jika platform tidak memakai subagent):

> Jalankan TASK 6 Job Hunting. Argumen: `$ARGUMENTS` (boleh kosong).
>
> 1. Cek dulu keberadaan `data/profil-kandidat.md`, `data/job-hunt/profil-prescreen.json`, dan `data/job-hunt/keyword-bank.json`. Jika belum ada, arahkan user menjalankan `/setup` (`instruksi/task-0-setup.md`) lebih dulu dan berhenti.
> 2. Baca `instruksi/task-6-job-hunting.md` (plus `instruksi/task-6-backlog.md` jika argumen memuat `backlog`), `frameworks/job-fit-scoring.md`, `data/profil-kandidat.md`, `data/job-hunt/keyword-bank.json`, dan `data/job-hunt/seen-jobs.json`.
> 3. Cek kesehatan portal dengan `tools/job_hunt.py health`. Cari memakai blok `inti` di `keyword-bank.json` (ikutkan `opsional` jika ada `luas`, tambahkan role argumen jika disebut). **Lalu jalankan SATU kali `search --portal kalibrr` tanpa `-q`** (kecuali memakai `-l` lokasi bebas).
> 4. Jalankan SATU kali `mark --dry-run` dengan seluruh file raw run ini SEBELUM mengambil JD untuk membaca `kembar_di_input`. Kartu berlabel `kembar_di_state` atau duplikat `kembar_di_input` tidak dinilai ulang.
> 5. Beri skor sementara (Tingkat 1, tanpa mengisi `dimensi`) ke semua kandidat `baru` dan `diulang`, urutkan skor sementara tertinggi lalu posted terbaru, lalu ambil JD lengkap **maksimal 20 per run** untuk diberi skor penuh (Tingkat 2, 4 dimensi berbobot). Plafon 20 adalah batas JD, bukan izin membuang sisanya.
> 6. Lowongan yang gugur oleh 4 alasan sah (Gate 4 FAIL, Gate 1 luar area, lewat umur, bidang jelas di luar profil) wajib ditandai `mark --status disaring --alasan "..."`. **Dilarang** menandai `disaring` karena level, gaji, kontrak, ukuran tim, Talent Pool, agensi, atau bahasa.
> 7. Simpan shortlist ke `data/job-hunt/shortlist/[YYYY-MM-DD-HHMM].json` dengan id wajib berbentuk `portal:id`.
> 8. Jika argumen memuat `draft`: berhenti, tampilkan ringkasan di chat dan tanya approval. Jika tidak: jalankan `mark --input [semua raw]` DULU, baru `board-merge --input [shortlist]`. Blok `#job-data` HARAM diedit tangan. Kutip angka dari output JSON `board-merge` dan pastikan `"verifikasi": "lolos"`. Update `data/inventory.json` dan append journal.
> 9. Lapor SINGKAT maksimal ~15 baris (status portal, meta `baru`/`diulang`/`sudah_dinilai` terpisah, baris Kalibrr, top 5 lowongan, baris skor sementara, semua peringatan cakupan/skor berubah/pagar jika ada, path shortlist).

## Arti Argumen

| Ditulis | Artinya |
|---|---|
| `/loker` | cari pakai blok `inti` di `data/job-hunt/keyword-bank.json` + sapuan Kalibrr, jendela 14 hari, area dari profil |
| `/loker nama role` | tambahkan satu role sebagai kata kunci ekstra, bukan pengganti bank |
| `/loker 7` | ubah rentang jadi 7 hari kalender terakhir |
| `/loker luas` | ikutkan blok `opsional` di `keyword-bank.json` |
| `/loker status` | jalankan `tools/job_hunt.py status`, laporkan semua angka terpisah tanpa mencari ke portal |
| `/loker backlog` | bongkar tumpukan `new` / `dikira` dari state lokal tanpa memanggil portal pencarian |
| `/loker draft` | jangan tulis ke dashboard dulu, tampilkan ringkasan shortlist di chat dan minta persetujuan |

Jika ada konflik antara file ini dan `instruksi/task-6-job-hunting.md`, `instruksi/task-6-job-hunting.md` yang menang.
