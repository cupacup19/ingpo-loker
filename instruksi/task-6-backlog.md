# Recruiter: TASK 6, Sub-bagian Backlog

> Bagian dari TASK 6, dibaca untuk `/loker backlog` bersama `instruksi/task-6-job-hunting.md`.

---

## Membongkar Backlog (`/loker backlog`)

Dipakai ketika ada tumpukan lowongan berstatus `new` atau `dikira` di `data/job-hunt/seen-jobs.json` yang belum sempat dibaca JD lengkapnya (mis. sisa run sebelumnya yang kena plafon 20 JD). Perintah `backlog` membaca langsung dari disk tanpa memanggil portal pencarian, sehingga cepat dan tidak memicu rate limit.

```bash
python3 tools/job_hunt.py backlog --umur-maks 14 --format json \
  > data/job-hunt/shortlist/backlog-[YYYY-MM-DD].json
```

- Perintah `backlog` bersifat **READ ONLY** terhadap state dan papan.
- Entri Kalibrr yang punya tanggal tutup (`closes`) tidak memakai `--umur-maks`: keluar selama tanggal tutup belum lewat.

### Urutan Kerja Wajib (Jangan Dibalik)
1. **Beri SKOR SEMENTARA untuk seluruh hasil backlog hanya untuk MENGURUTKAN antrean** (skor sementara tertinggi dulu, lalu tanggal posting terbaru). Jangan menyentuh JD pada tahap ini.
2. **Skor sementara DILARANG dipakai menandai `disaring`**, baik massal maupun satuan, serendah apa pun angkanya. Hasilnya cuma dua: yang kebagian JD hari ini, dan yang tetap antre.
3. **Ambil JD lengkap dari kepala antrean, maksimal 20 per run.** Sisanya tetap `new` atau `dikira` dan akan muncul lagi di run backlog berikutnya.
4. **Tandai `disaring` hanya setelah JD dibaca** dan benar-benar gugur oleh salah satu dari empat alasan sah di `instruksi/task-6-job-hunting.md`:
   ```bash
   python3 tools/job_hunt.py mark --input [ditolak].json \
     --status disaring --alasan "Gate 4 FAIL, JD kosong tanpa nama perusahaan"
   ```
   Gunakan satu file input per alasan agar catatan tetap jujur.
5. **Skor penuh (4 dimensi) -> simpan shortlist ke `data/job-hunt/shortlist/[YYYY-MM-DD-HHMM].json` (`sumber: "backlog"`) -> jalankan `board-merge` -> laporkan singkat**, persis seperti alur normal TASK 6.

### Catatan Plafon 20 JD
Backlog besar diselesaikan dengan beberapa kali `/loker backlog`, BUKAN dengan menaikkan plafon secara serampangan (risiko rate limit LinkedIn) dan BUKAN dengan penandaan `disaring` massal.
