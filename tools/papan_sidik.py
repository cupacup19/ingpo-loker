"""Sidik jari blok #job-data, dipakai bersama oleh job_hunt.py dan hook
`.claude/hooks/jaga-job-data.py`.

Cara kerja:
  1. Tiap kali job_hunt.py menulis papan secara sah, isi blok #job-data
     disimpan ke `job-data.sah.json` di folder papan, lengkap dengan sha256-nya.
  2. Sesudah tiap tool call, hook menghitung ulang sha256 blok di disk. Kalau
     beda, HANYA blok itu yang dikembalikan dari salinan sah. Bagian HTML/JS
     lain dibiarkan, supaya suntingan renderer dan riset perusahaan tetap boleh.

Python stdlib saja.
"""
import hashlib
import json
import os
import re
import shutil
import time
from contextlib import contextmanager
from datetime import datetime

# Harus identik dengan BLOK_RE di job_hunt.py. Baris baru pembungkus opsional
# saat membaca, sebab blok bisa tertulis menempel di satu baris.
BLOK_RE = re.compile(
    r'(<script type="application/json" id="job-data">\n?)(.*?)(\n?</script>)', re.S)
PEMBUKA = '<script type="application/json" id="job-data">\n'
PENUTUP = "\n</script>"

NAMA_SIDIK = "job-data.sah.json"
NAMA_KUNCI = "job-data.kunci"
KUNCI_KEDALUWARSA_DETIK = 60


def jalur_sidik(board_path):
    return os.path.join(os.path.dirname(os.path.abspath(board_path)), NAMA_SIDIK)


def jalur_kunci(board_path):
    return os.path.join(os.path.dirname(os.path.abspath(board_path)), NAMA_KUNCI)


def hitung(blok):
    return hashlib.sha256(blok.encode("utf-8")).hexdigest()


def ambil_blok(html):
    """Match objek BLOK_RE, atau None kalau bloknya tidak ketemu."""
    return BLOK_RE.search(html)


def tulis_atomik(path, isi):
    """tmp lalu rename, izin file lama dipertahankan."""
    tmp = path + ".sidik-tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(isi)
    if os.path.exists(path):
        try:
            shutil.copymode(path, tmp)
        except OSError:
            pass
    os.replace(tmp, path)


def simpan_sidik(board_path, html, oleh):
    """Simpan isi blok #job-data dari `html` sebagai versi sah terakhir.
    Kembalikan sha256-nya. Gagal keras kalau bloknya tidak ketemu."""
    m = ambil_blok(html)
    if not m:
        raise ValueError("blok #job-data tidak ketemu, sidik jari tidak bisa dibuat")
    blok = m.group(2)
    h = hitung(blok)
    isi = json.dumps({
        "versi": 1,
        "sha256": h,
        "disimpan": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "oleh": oleh,
        "blok": blok,
    }, ensure_ascii=False)
    tulis_atomik(jalur_sidik(board_path), isi)
    return h


def baca_sidik(board_path):
    """dict sidik, None kalau file belum ada. Lempar ValueError kalau rusak."""
    p = jalur_sidik(board_path)
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as f:
        d = json.load(f)
    if not isinstance(d, dict) or not isinstance(d.get("blok"), str) \
            or not isinstance(d.get("sha256"), str):
        raise ValueError("bentuk %s tidak dikenal" % NAMA_SIDIK)
    if hitung(d["blok"]) != d["sha256"]:
        raise ValueError("isi %s tidak cocok dengan sha256-nya sendiri" % NAMA_SIDIK)
    return d


@contextmanager
def kunci_tulis(board_path):
    """Tandai bahwa job_hunt.py sedang menulis papan agar hook melewatkan
    pemeriksaan selama penulisan berlangsung."""
    p = jalur_kunci(board_path)
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write("%d %s" % (os.getpid(), datetime.now().isoformat()))
    try:
        yield
    finally:
        try:
            os.remove(p)
        except OSError:
            pass


def sedang_dikunci(board_path):
    p = jalur_kunci(board_path)
    try:
        umur = time.time() - os.path.getmtime(p)
    except OSError:
        return False
    return umur < KUNCI_KEDALUWARSA_DETIK


def periksa_dan_pulihkan(board_path):
    """Satu putaran pemeriksaan. Tidak pernah melempar exception.

    Kembalikan dict dengan `aksi`:
      lewati      papan tidak ada, atau sedang ditulis job_hunt.py
      cocok       sidik jari sama, tidak ada yang disentuh
      dibuat      sidik jari belum ada, dibuat dari isi saat ini
      dipulihkan  blok beda dari versi sah, sudah dikembalikan
      gagal       ada yang tidak beres dan papan TIDAK disentuh (lihat `pesan`)
    """
    if not os.path.exists(board_path):
        return {"aksi": "lewati", "pesan": "papan tidak ada"}
    if sedang_dikunci(board_path):
        return {"aksi": "lewati", "pesan": "job_hunt.py sedang menulis papan"}
    try:
        with open(board_path, encoding="utf-8") as f:
            html = f.read()
    except OSError as e:
        return {"aksi": "gagal", "pesan": "papan tidak bisa dibaca: %s" % e}

    m = ambil_blok(html)
    try:
        sidik = baca_sidik(board_path)
    except (OSError, ValueError) as e:
        return {"aksi": "gagal",
                "pesan": "%s tidak bisa dipakai (%s). Papan tidak disentuh. Hapus "
                         "file itu supaya sidik jari dibuat ulang dari isi papan "
                         "saat ini, SETELAH memastikan blok #job-data di papan "
                         "memang benar." % (NAMA_SIDIK, e)}

    if not m:
        if sidik is None:
            return {"aksi": "gagal",
                    "pesan": "blok #job-data tidak ketemu di papan dan belum ada "
                             "sidik jari. Tidak ada yang bisa dipulihkan."}
        return {"aksi": "gagal",
                "pesan": "blok #job-data HILANG dari papan (tag <script "
                         "id=\"job-data\"> tidak ketemu). Papan tidak disentuh. "
                         "Isi sah terakhirnya utuh di %s. Kembalikan tag-nya dulu "
                         "(dari dashboard.backup-*.html), lalu pagar mengisi ulang "
                         "bloknya pada tool call berikutnya." % NAMA_SIDIK}

    blok = m.group(2)
    h = hitung(blok)

    if sidik is None:
        try:
            simpan_sidik(board_path, html, "hook: sidik awal dari isi saat ini")
        except (OSError, ValueError) as e:
            return {"aksi": "gagal", "pesan": "sidik jari awal gagal dibuat: %s" % e}
        return {"aksi": "dibuat", "sha256": h}

    if h == sidik["sha256"]:
        return {"aksi": "cocok", "sha256": h}

    stempel = datetime.now().strftime("%Y%m%d-%H%M%S")
    folder = os.path.dirname(os.path.abspath(board_path))
    ditolak = os.path.join(folder, "job-data.ditolak-%s.txt" % stempel)
    n = 1
    while os.path.exists(ditolak):
        n += 1
        ditolak = os.path.join(folder, "job-data.ditolak-%s-%d.txt" % (stempel, n))
    try:
        with open(ditolak, "w", encoding="utf-8") as f:
            f.write(blok)
    except OSError as e:
        ditolak = "gagal disimpan: %s" % e

    baru = html[:m.start(1)] + PEMBUKA + sidik["blok"] + PENUTUP + html[m.end(3):]
    try:
        tulis_atomik(board_path, baru)
        with open(board_path, encoding="utf-8") as f:
            cek = ambil_blok(f.read())
    except OSError as e:
        return {"aksi": "gagal", "pesan": "pemulihan gagal ditulis: %s" % e,
                "salinan_ditolak": ditolak}
    if not cek or hitung(cek.group(2)) != sidik["sha256"]:
        return {"aksi": "gagal",
                "pesan": "pemulihan ditulis tapi sidik jarinya tetap tidak cocok",
                "salinan_ditolak": ditolak}
    return {"aksi": "dipulihkan", "sha256_ditolak": h, "sha256_sah": sidik["sha256"],
            "sah_sejak": sidik.get("disimpan"), "sah_oleh": sidik.get("oleh"),
            "salinan_ditolak": ditolak}
