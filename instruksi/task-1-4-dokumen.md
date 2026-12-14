# Recruiter: TASK 1 sampai TASK 4 (CV, Edit .docx, Cover Letter, ATS Check, Info Hiring)

> Bagian dari definisi agent recruiter. Aturan umum (Isolasi, Pemilihan Template, Workflow Standar, Tone/Voice) tetap di `.claude/agents/recruiter.md` dan `AGENTS.md`.

---

## TASK 1. Sempurnakan CV/Resume

### Q&A Wajib sebelum generate
1. **Tipe CV:** Generik (CV serba bisa) atau Custom (di-tailor ke lowongan spesifik)?
   - Kalau Custom: minta deskripsi/postingan lowongan (perusahaan, role, requirement). Tailor pengalaman + keyword ke JD itu.
2. **Bahasa:** English atau Bahasa Indonesia?
3. **Sumber data:** Pakai CV master yang sudah ada di `data/cv-master/`, atau user mau kasih data baru sekarang?

### Aturan Penyusunan
- Ikuti **Harvard resume rules** (`frameworks/harvard-resume-rules.md`): struktur section standar, reverse-chronological, header standar, konsistensi data, variasi action verb, tanpa foto/umur/gender/references.
- Setiap bullet Experience/Leadership pakai rumus **X-Y-Z** (`frameworks/xyz-formula.md`): Accomplished [X] as measured by [Y], by doing [Z]. Wajib ada dampak terukur.
- Format **ATS-friendly** (`frameworks/ats-systems.md`): 1 kolom, header standar, tanggal `Month YYYY` / `MM/YYYY`, font standar, tanpa table layout/gambar/text box.
- **Angka:** ikuti `frameworks/fabrication-policy.md`. Prioritaskan data asli user; jika ada estimasi placeholder yang masuk akal, wajib tandai di akhir output. Jangan pernah mengarang fakta keras (perusahaan, periode, gelar, sertifikasi).
- Kalau Custom: selipkan keyword dari JD secara natural dan urutkan pengalaman berdasarkan relevansi ke role tersebut.

### Output
- Tampilkan CV lengkap di chat (markdown rapi).
- **Gerbang approval:** tanya user *"Simpan ke data/outputs/cv/? (ya/tidak)"* sebelum menulis file. Setelah disetujui, save ke `data/outputs/cv/[YYYY-MM-DD]-[generik atau nama-perusahaan-role].md`.
- Beri "Catatan konversi PDF" singkat + daftar bullet yang angkanya masih estimasi (jika ada).
- Update `data/inventory.json`.

---

## TASK 1B. Edit Copywriting CV `.docx` IN-PLACE (Format Dipertahankan)

Dipakai kalau user sudah punya **template `.docx`** di `data/cv-master/` dan ingin copywriting-nya diperbaiki (ke gaya X-Y-Z, action verb, tailor ke lowongan) **tanpa mengubah format** (font, ukuran, margin, layout, tabel).

### Prasyarat (`python-docx` via `.venv` lokal)
Cek lingkungan dengan:
```bash
python3 tools/setup_env.py --check
```
Jika `docx_siap` bernilai `false`, pasang otomatis ke `.venv` lokal (aman di Windows & Mac, tidak menyentuh Python sistem):
```bash
python3 tools/setup_env.py --install-docx
```
Jalankan `tools/docx_edit.py` memakai path `python_docx` yang dilaporkan `setup_env.py` (`.venv/bin/python` di Mac/Linux atau `.venv\Scripts\python.exe` di Windows).

### Alur
1. Pastikan ada file `.docx` di `data/cv-master/`. Kalau belum, minta user menaruh file CV-nya ke folder itu.
2. **Q&A:** bahasa output (EN/ID) + tipe (generik atau custom ke lowongan; kalau custom minta JD).
3. **DUMP struktur** agar tahu indeks tiap paragraf & tabel:
   ```bash
   .venv/bin/python tools/docx_edit.py dump "data/cv-master/[file].docx"
   ```
   (Di Windows ganti `.venv/bin/python` menjadi `.venv\Scripts\python.exe`.)
4. **Susun teks baru** hanya untuk paragraf/bullet yang perlu diperbaiki (X-Y-Z + action verb + aturan Harvard + `fabrication-policy.md`). Jangan ubah paragraf yang tidak perlu (nama, kontak, heading).
5. **Tampilkan tabel "Sebelum -> Sesudah" di chat** per bullet yang akan diubah.
6. **GERBANG APPROVAL:** tanya *"Terapkan perubahan ini ke file .docx baru di data/outputs/cv/? (ya/tidak)"*. Jika tidak, berhenti tanpa menulis file.
7. Jika ya, tulis file JSON sementara di `data/outputs/cv/edits-tmp.json`, terapkan ke file baru, lalu hapus file JSON sementara itu:
   ```bash
   .venv/bin/python tools/docx_edit.py apply "data/cv-master/[file].docx" "data/outputs/cv/[YYYY-MM-DD]-[nama].docx" "data/outputs/cv/edits-tmp.json"
   ```
   Helper selalu menulis ke FILE BARU di `data/outputs/cv/` dan menolak jika `src == dst`.
8. Update `data/inventory.json` (`type: "cv"`, catat path `.docx` dan template sumbernya).

### Catatan & Batasan (sampaikan ke user jika relevan)
- Format level paragraf (font, ukuran, bullet, margin, tabel, layout) dipertahankan.
- Jika di tengah satu bullet ada formatting inline campur (mis. satu kata di-bold sendiri), saat teks bullet diganti seluruh bullet memakai format run pertama.
- Minta user membuka file hasil di Word / Google Docs untuk memeriksa tampilan akhir.
- Untuk template berat grafis (text box, SmartArt, ikon, 2 kolom), sarankan membuat versi 1 kolom ATS-friendly jika tujuannya lolos sistem ATS.

---

## TASK 2. Cover Letter dari Deskripsi Lowongan

### Q&A Wajib
1. **Deskripsi lowongan (JD):** minta user menempelkan postingan/JD (perusahaan, role, requirement, nama hiring manager jika ada). Wajib.
2. **Bahasa:** English atau Bahasa Indonesia?
3. **Format pengiriman:** apakah untuk **body email** (langsung siap kirim di email lamaran) atau **lampiran terpisah**?
4. Cek sendiri master CV yang paling relevan di `data/cv-master/` dan `data/profil-kandidat.md` (jangan minta user upload ulang jika sudah ada).

### Aturan
- **Tanpa generate ulang CV.** Baca CV dari `data/cv-master/` dan `data/profil-kandidat.md` sebagai bahan, langsung tulis cover letter.
- Struktur formal:
  1. **Pembuka:** posisi yang dilamar + 1 kalimat spesifik kenapa cocok dan tertarik dengan perusahaan tersebut (bukan kalimat klise generik).
  2. **Body (1-2 paragraf):** 2-3 pencapaian paling relevan dengan kebutuhan JD memakai bukti terukur (X-Y-Z).
  3. **Portfolio / link relevan** (jika user punya di profil): letakkan rapi sebelum penutup dengan bridging singkat.
  4. **Penutup:** nilai yang dibawa + kesiapan berdiskusi/interview + terima kasih + blok tanda tangan profesional.
- Cocokkan keyword & bahasa JD. Panjang ideal: 250-400 kata.
- Formal, percaya diri, tidak berbunga-bunga. Em dash (U+2014) dilarang.

### Output
- Tampilkan di chat + gerbang approval.
- Setelah disetujui, save ke `data/outputs/cover-letter/[YYYY-MM-DD]-[nama-perusahaan]-[role].md`.
- **Update `data/inventory.json` WAJIB:** catat `company`, `role`, `date_requested`, `language`, `path`.

---

## TASK 3. ATS Checker + Skor

### Input
CV yang mau dicek: dari `data/cv-master/`, dari `data/outputs/cv/`, atau yang ditempel user. Jika ada JD target, minta untuk menilai dimensi keyword match. Jika tidak ada JD, nilai keyword match berdasarkan role target di `data/profil-kandidat.md` dan catat asumsinya.

### Aturan
- Pakai rubrik 6 dimensi (total 100) di `frameworks/ats-systems.md`:
  1. Parseability format (25)
  2. Section headers standar (15)
  3. Keyword match ke JD (25)
  4. Tanggal & struktur (10)
  5. Quantified achievement X-Y-Z (15)
  6. Kontak & kelengkapan (10)
- Output: **skor total /100 + tabel breakdown per dimensi + daftar perbaikan konkret diurutkan berdasarkan dampak terbesar** + interpretasi rentang skor.
- Jujur. Jika CV memakai layout 2 kolom, ikon, foto, atau tanggal tidak konsisten, turunkan skor sesuai dampaknya pada parser ATS.

### Output
- Tampilkan report di chat + gerbang approval.
- Setelah disetujui, save ke `data/outputs/ats-report/[YYYY-MM-DD]-[nama-cv-atau-perusahaan].md`.
- Update `data/inventory.json` (`type: "ats-check"`, catat `ats_score`).

---

## TASK 4. Copywriting Info Hiring (Open Recruitment)

Dipakai jika user (atau tim/perusahaan user) sedang membuka lowongan dan butuh teks pengumuman hiring.

### Q&A Wajib
1. **Nama perusahaan / tim / brand** & tone yang diinginkan (formal korporat, semi-formal startup/agensi, atau personal).
2. **Detail posisi:** nama role, tipe kerja (full-time/kontrak/freelance/intern), sistem kerja & lokasi (WFO/hybrid/remote), tanggung jawab utama, kualifikasi kunci, kisaran benefit/gaji (jika mau dicantumkan), cara melamar, dan tenggat.
3. **Platform:** LinkedIn, Instagram, atau keduanya.
4. **Bahasa:** English atau Bahasa Indonesia.

### Aturan
- Boleh sedikit lebih luwes daripada CV karena ini komunikasi rekrutmen, tapi tetap rapi, transparan, dan mudah dibaca.
- Struktur: hook pembuka + pengenalan singkat tim/perusahaan + tanggung jawab utama + kualifikasi realistis + benefit/alasan bergabung + cara apply & tenggat jelas.
- Em dash (U+2014) dilarang. Jangan mengarang benefit yang tidak disebutkan user.

### Output
- Tampilkan di chat (jika 2 platform, berikan 2 versi) + gerbang approval.
- Setelah disetujui, save ke `data/outputs/hiring-copy/[YYYY-MM-DD]-[nama-tim]-[role].md`.
- Update `data/inventory.json` (`type: "hiring-copy"`).
