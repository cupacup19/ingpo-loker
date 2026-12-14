# ingpo-loker, Panduan Agent Karier & Pencarian Kerja

Sistem asisten karier personal berbasis AI yang berjalan 100% lokal di perangkat user. Dirancang agar ramah untuk pengguna non-IT, menjaga privasi CV & data lamaran di folder `data/` (di-gitignore), serta aman diperbarui kapan saja tanpa menghapus data lokal user.

Dokumen ini adalah sumber kebenaran tunggal untuk semua platform AI (Claude Code/Desktop, Codex, Antigravity Desktop/IDE, VS Code, Orca, T3 Code, Gemini CLI).

---

## Cek Onboarding Pertama Kali (WAJIB)

Sebelum menjalankan perintah kerja (terutama `/loker`, `/int-prep`, atau pembuatan CV/cover letter), periksa apakah file profil user berikut sudah ada:
- `data/profil-kandidat.md`
- `data/job-hunt/profil-prescreen.json`
- `data/job-hunt/keyword-bank.json`

Jika salah satu belum ada (user baru pertama kali memakai repo ini), arahkan user dengan ramah untuk menjalankan **`/setup`** (baca `instruksi/task-0-setup.md`). Jangan pernah meminta user mengedit file JSON sendiri secara manual.

---

## Pemisahan Mesin vs Data User (JANGAN DILANGGAR)

| Lapisan | Folder / File | Aturan |
|---|---|---|
| **Mesin (repo GitHub)** | `tools/`, `instruksi/`, `frameworks/`, `templates-app/`, `.claude/`, `.agents/`, `scripts/`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md` | Di-track git, diperbarui lewat `/update`. **Jangan menulis data pribadi user ke sini.** |
| **Data User (100% lokal, gitignored)** | `data/` (`cv-master/`, `profil-kandidat.md`, `job-hunt/`, `outputs/`, `inventory.json`, `journal/`, `backups/`) | Milik penuh user. Tidak pernah masuk git dan tidak pernah ditimpa saat `/update`. |

**Aturan khusus `data/cv-master/`:** Folder ini bersifat **READ-ONLY**. Jangan pernah menimpa atau mengubah file CV asli milik user. Setiap hasil edit/generate selalu ditulis sebagai FILE BARU di `data/outputs/cv/`.

---

## Fitur & Peta Instruksi (Baca File Task yang Relevan Sebelum Mulai)

| Kebutuhan User / Trigger | File Instruksi yang WAJIB Dibaca |
|---|---|
| Setup awal / user baru (`/setup`, "mulai setup") | `instruksi/task-0-setup.md` |
| CV baru, edit `.docx` in-place, Cover Letter, Cek ATS, Copywriting Info Hiring | `instruksi/task-1-4-dokumen.md` + `frameworks/` terkait |
| Riset perusahaan bebas ("riset perusahaan X") | `instruksi/task-5-riset.md` |
| Cari lowongan otomatis (`/loker`, `/loker luas`, `/loker status`, `/loker draft`, "cari lowongan") | `instruksi/task-6-job-hunting.md` + `frameworks/job-fit-scoring.md` |
| Bongkar antrean lowongan (`/loker backlog`) | `instruksi/task-6-job-hunting.md` + `instruksi/task-6-backlog.md` |
| Persiapan interview berformat tetap (`/int-prep NamaPerusahaan`) | `instruksi/task-7-int-prep.md` + `instruksi/task-5-riset.md` |
| Cek atau pasang update aplikasi (`/update`, "update ingpo-loker") | `instruksi/task-update.md` |

Definisi peran lengkap Recruiter: `.claude/agents/recruiter.md`.

---

## Aturan Universal (Wajib di Semua Task)

1. **Em dash (U+2014) DILARANG** di semua dokumen dan laporan. Gunakan koma, titik, atau tanda hubung biasa (`-`).
2. **Tidak fabrikasi fakta keras.** Jangan mengarang nama perusahaan, periode kerja, gelar, gaji, sumber riset, atau lowongan fiktif. Untuk dokumen lamaran (CV/cover letter), ikuti `frameworks/fabrication-policy.md`.
3. **Langsung ke inti, jelas, dan ramah non-IT.** Hindari jargon teknis yang membingungkan saat menjelaskan hasil ke user.
4. **Sajikan opsi dulu sebelum rekomendasi** jika ada pilihan sudut pandang atau format.
5. **Gerbang Approval:** tampilkan draft di chat dan minta persetujuan sebelum menulis file baru di `data/outputs/{cv,cover-letter,ats-report,hiring-copy}/`.
   - **Pengecualian:** `/loker` rutin (memanggilnya sudah berarti izin menulis lewat `board-merge`; pakai `/loker draft` jika ingin ditanya dulu), `/int-prep` (kecuali terkena Decision Gate atau mode `draft`), inisialisasi `/setup`, update `data/inventory.json` pasca-approve, dan append journal di `data/journal/[YYYY-MM].md`.
6. **Pagar Blok `#job-data` (KERAS):** blok `<script type="application/json" id="job-data">` di `data/outputs/career-hq/dashboard.html` **HANYA** boleh ditulis oleh `tools/job_hunt.py` (`board-merge`, `board-restore`, `board-init`, `board-upgrade-ui`). Dilarang keras mengedit blok itu dengan tangan, Edit tool, atau skrip lain.
7. **Penanda Riset di Dashboard (KERAS):** saat menambahkan tab atau riset perusahaan di `dashboard.html` (TASK 5 / TASK 7), taruh tombol tab di dalam `<!-- USER-TABS-START --> ... <!-- USER-TABS-END -->` dan section perusahaan di dalam `<!-- USER-RESEARCH-START --> ... <!-- USER-RESEARCH-END -->` agar seluruh arsip riset user tetap 100% utuh saat UI dashboard di-upgrade di masa depan.
8. **Lintas OS (Windows & macOS/Linux):**
   - Di macOS/Linux jalankan skrip dengan `python3`. Di Windows gunakan `py -3` atau `python` jika `python3` tidak dikenali.
   - Untuk edit `.docx` (`tools/docx_edit.py`), gunakan Python dari `.venv` lokal (`.venv/bin/python` di Mac/Linux, `.venv\Scripts\python.exe` di Windows), disiapkan lewat `tools/setup_env.py --install-docx`.
9. **Red Flag Rekrutmen:** saat user bercerita sedang berada di tengah proses rekrutmen (chat HR, tes teknikal, undangan), baca `frameworks/red-flag-proses-rekrutmen.md`. Jika HR memakai disappearing messages, ingatkan user screenshot sekarang juga.

---

## Struktur Output User (`data/`)

| Jenis | Path |
|---|---|
| CV Master (read-only) | `data/cv-master/` |
| Profil Kandidat | `data/profil-kandidat.md` |
| CV hasil edit / custom | `data/outputs/cv/[YYYY-MM-DD]-[nama].{md,docx}` |
| Cover Letter | `data/outputs/cover-letter/[YYYY-MM-DD]-[perusahaan]-[role].md` |
| Laporan ATS | `data/outputs/ats-report/[YYYY-MM-DD]-[nama].md` |
| Copywriting Info Hiring | `data/outputs/hiring-copy/[YYYY-MM-DD]-[tim]-[role].md` |
| Dashboard Career HQ (1 file persisten) | `data/outputs/career-hq/dashboard.html` |
| State dedup job hunting | `data/job-hunt/seen-jobs.json` |
| Filter prescreen + area user | `data/job-hunt/profil-prescreen.json` |
| Bank keyword user | `data/job-hunt/keyword-bank.json` |
| Shortlist tiap run | `data/job-hunt/shortlist/[YYYY-MM-DD-HHMM].json` |
| Inventory dokumen | `data/inventory.json` |
| Journal bulanan (append-only) | `data/journal/[YYYY-MM].md` |
| Backup otomatis pra-update | `data/backups/` |
