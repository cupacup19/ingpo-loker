# ATS Systems & Parsing Rules
> Acuan untuk ATS Checker dan aturan format CV agar lolos parser sistem Applicant Tracking System (ATS).

## Kenapa Ini Penting
Mayoritas perusahaan besar dan menengah memakai ATS (seperti Workday, Greenhouse, Lever, iCIMS, Taleo, atau portal rekrutmen lokal). Sebagian besar kegagalan parsing bukan karena kandidat kurang mampu, melainkan karena FORMAT dokumen tidak terbaca mesin.

## Cara ATS Membaca Resume (4 Tahap)
1. **Extraction**: PDF/DOCX dikonversi menjadi teks mentah.
2. **Segmentation**: teks dipecah ke blok ("Contact", "Experience", "Education", "Skills") berdasarkan KEYWORD HEADER.
3. **Parsing**: tiap blok dipecah ke field terstruktur (Job Title, Company, Start Date, End Date, Description).
4. **Ranking**: relevansi dihitung dari field hasil parse dan kecocokan keyword terhadap deskripsi lowongan (JD), bukan dari estetika desain.

## Catatan per Platform ATS Populer
- **Workday**: data hasil parse mengisi otomatis form lamaran. Hindari format tanggal ambigu; pakai `Mon YYYY - Mon YYYY` atau `MM/YYYY`. Tulis skill dual-encoded (contoh: `Search Engine Optimization (SEO)`).
- **Greenhouse**: mengekstrak teks asli PDF/DOCX ditambah named-entity recognition (kontak, riwayat kerja, pendidikan, skill).
- **Lever**: menyimpan profil hasil parse dan file asli terpisah dengan akurasi parsing tinggi, tetap lebih rapi jika layout 1 kolom.

## Checklist Format ATS-Friendly
1. **Layout 1 kolom, reverse-chronological.** Hindari desain 2 kolom, sidebar, atau tabel tersembunyi untuk tata letak.
2. **Header section STANDAR**:
   - `Work Experience` / `Experience` (atau `Pengalaman Kerja`), bukan judul kreatif seperti "My Journey".
   - `Education` (atau `Pendidikan`), bukan "Academic Background".
   - `Skills` (atau `Keahlian`), bukan "Toolkit".
3. **Format tanggal aman:** `MM/YYYY` (`03/2024`) atau `Month YYYY` (`March 2024`). Hindari hanya menulis tahun (`2024`) atau kata tidak baku.
4. **Font & ukuran:** body 10.5-12pt dengan font standar (Arial, Calibri, Times New Roman, Helvetica, Inter). Jangan di bawah 10pt.
5. **Tanpa gambar, ikon, grafik, atau progress bar skill.** Ikon telepon/email dan grafik bintang sering berubah jadi karakter acak saat di-extract.
6. **Format file:** PDF text-selectable (teks bisa diblok/copy) atau `.docx`. Jangan PDF hasil scan/gambar dan jangan pakai Text Box.
7. **Kontak di body dokumen**, bukan di dalam Header/Footer halaman (banyak parser melewati header/footer).
8. **Keyword match natural:** masukkan istilah peran, skill, dan tools dari JD secara wajar sesuai pengalaman asli. Dilarang keyword stuffing atau teks putih tersembunyi.
9. **Bullet standar:** gunakan karakter standar (`•` atau `-`), bukan emoji atau simbol dekoratif.
10. **Nama file rapi:** `Nama-Lengkap-Posisi.pdf` atau `Nama-Lengkap-CV.docx`.

## Rubrik Scoring ATS Checker (Total 100)
Saat mengaudit CV user, nilai 6 dimensi berikut:

| Dimensi | Bobot | Yang dicek |
|---|---|---|
| **Parseability format** | 25 | 1 kolom, tanpa table layout, tanpa gambar/textbox, font standar, teks bisa diseleksi |
| **Section headers standar** | 15 | Judul section memakai keyword yang dikenali parser |
| **Keyword match ke JD** | 25 | Keyword peran/skill/tools dari JD muncul natural (jika ada JD) |
| **Tanggal & struktur** | 10 | Format tanggal konsisten, urutan terbaru di atas, tidak ada gap membingungkan |
| **Quantified achievement (XYZ)** | 15 | Bullet memakai action verb + angka hasil terukur |
| **Kontak & kelengkapan** | 10 | Email, telepon, domisili, link relevan ada di body; bebas typo |

Output wajib memuat: **skor total /100 + tabel breakdown per dimensi + daftar perbaikan konkret diurutkan dari dampak terbesar**. Jika tidak ada JD, dimensi keyword match dinilai berbasis role target user dan asumsinya dicatat jelas.

Rentang interpretasi:
- **85-100:** ATS-ready, aman dikirim.
- **70-84:** Lolos parser dasar, ada ruang perbaikan keyword atau angka pencapaian.
- **50-69:** Berisiko gagal parse atau kalah ranking, perlu revisi format dan konten.
- **<50:** Kemungkinan besar gagal terbaca parser, perlu dirombak ke layout 1 kolom standar.
