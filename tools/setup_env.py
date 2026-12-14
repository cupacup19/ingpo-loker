#!/usr/bin/env python3
"""
setup_env.py - helper lintas OS (Windows & macOS/Linux) untuk menyiapkan
lingkungan kerja lokal ingpo-loker tanpa menyentuh Python sistem (aman dari
PEP 668 externally-managed-environment).

Perintah:
  python3 tools/setup_env.py --check          # cek status Python, folder data/, docx
  python3 tools/setup_env.py --init-data      # buat struktur data/ kosong (tidak timpa file lama)
  python3 tools/setup_env.py --install-docx   # buat .venv lokal + pasang python-docx
  python3 tools/setup_env.py --all            # jalankan --init-data dan --install-docx

Python stdlib saja.
"""
import argparse
import json
import os
import platform
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, ".."))
DATA_DIR = os.path.join(REPO, "data")
VENV_DIR = os.path.join(REPO, ".venv")
TEMPLATE_BOARD = os.path.join(REPO, "templates-app", "dashboard.template.html")
BOARD_PATH = os.path.join(DATA_DIR, "outputs", "career-hq", "dashboard.html")
INVENTORY_PATH = os.path.join(DATA_DIR, "inventory.json")

SUBFOLDERS = [
    os.path.join(DATA_DIR, "cv-master"),
    os.path.join(DATA_DIR, "job-hunt", "shortlist"),
    os.path.join(DATA_DIR, "outputs", "cv"),
    os.path.join(DATA_DIR, "outputs", "cover-letter"),
    os.path.join(DATA_DIR, "outputs", "ats-report"),
    os.path.join(DATA_DIR, "outputs", "hiring-copy"),
    os.path.join(DATA_DIR, "outputs", "career-hq"),
    os.path.join(DATA_DIR, "journal"),
    os.path.join(DATA_DIR, "backups"),
]


def venv_python():
    if os.name == "nt":
        return os.path.join(VENV_DIR, "Scripts", "python.exe")
    return os.path.join(VENV_DIR, "bin", "python")


def cek_docx(py_exec=None):
    exe = py_exec or sys.executable
    if not os.path.exists(exe):
        return False
    try:
        r = subprocess.run(
            [exe, "-c", "import docx"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=15,
        )
        return r.returncode == 0
    except Exception:
        return False


def python_untuk_docx():
    """Kembalikan path Python yang sudah punya python-docx, atau None."""
    vp = venv_python()
    if os.path.exists(vp) and cek_docx(vp):
        return vp
    if cek_docx(sys.executable):
        return sys.executable
    return None


def init_data(nama_kandidat=None):
    """Siapkan folder data/ dan file awal tanpa pernah menimpa file user yang sudah ada."""
    dibuat = []
    for folder in SUBFOLDERS:
        if not os.path.exists(folder):
            os.makedirs(folder, exist_ok=True)
            dibuat.append(os.path.relpath(folder, REPO))

    if not os.path.exists(INVENTORY_PATH):
        inv = {
            "meta": {
                "versi": 1,
                "catatan": "Inventory dokumen & run milik user (lokal, di-gitignore)."
            },
            "templates": [],
            "log": []
        }
        with open(INVENTORY_PATH, "w", encoding="utf-8") as f:
            json.dump(inv, f, indent=2, ensure_ascii=False)
            f.write("\n")
        dibuat.append(os.path.relpath(INVENTORY_PATH, REPO))

    if not os.path.exists(BOARD_PATH) and os.path.exists(TEMPLATE_BOARD):
        shutil.copyfile(TEMPLATE_BOARD, BOARD_PATH)
        if nama_kandidat:
            _set_nama_awal_papan(BOARD_PATH, nama_kandidat)
        try:
            sys.path.insert(0, HERE)
            import papan_sidik
            with open(BOARD_PATH, encoding="utf-8") as f:
                papan_sidik.simpan_sidik(BOARD_PATH, f.read(), "setup_env: init")
        except Exception:
            pass
        dibuat.append(os.path.relpath(BOARD_PATH, REPO))

    readme_cv = os.path.join(DATA_DIR, "cv-master", "README.txt")
    if not os.path.exists(readme_cv):
        with open(readme_cv, "w", encoding="utf-8") as f:
            f.write(
                "Taruh file CV asli kamu (.docx, .pdf, atau .md) di folder ini.\n"
                "File di sini bersifat READ-ONLY untuk AI: hasil edit selalu disimpan "
                "sebagai file baru di data/outputs/cv/.\n"
            )
        dibuat.append(os.path.relpath(readme_cv, REPO))

    return dibuat


def _set_nama_awal_papan(board_path, nama):
    try:
        sys.path.insert(0, HERE)
        import papan_sidik
        with open(board_path, encoding="utf-8") as f:
            html = f.read()
        m = papan_sidik.ambil_blok(html)
        if not m:
            return
        data = json.loads(m.group(2).replace("<\\/", "</"))
        data.setdefault("meta", {})["nama_kandidat"] = nama.strip()
        blob = json.dumps(data, ensure_ascii=False, indent=2).replace("</", "<\\/")
        baru = html[:m.start(2)] + blob + html[m.end(2):]
        papan_sidik.tulis_atomik(board_path, baru)
    except Exception:
        pass


def install_docx():
    """Buat .venv lokal (jika belum ada) lalu install python-docx di dalamnya."""
    vp = venv_python()
    if os.path.exists(vp) and cek_docx(vp):
        return {"ok": True, "aksi": "sudah_terpasang", "python_docx": vp}

    if not os.path.exists(vp):
        r = subprocess.run(
            [sys.executable, "-m", "venv", VENV_DIR],
            capture_output=True,
            text=True,
        )
        if r.returncode != 0:
            return {
                "ok": False,
                "aksi": "gagal_venv",
                "error": (r.stderr or r.stdout).strip(),
            }

    r = subprocess.run(
        [vp, "-m", "pip", "install", "--quiet", "--disable-pip-version-check", "python-docx"],
        capture_output=True,
        text=True,
    )
    if r.returncode != 0:
        return {
            "ok": False,
            "aksi": "gagal_pip",
            "error": (r.stderr or r.stdout).strip(),
        }
    if not cek_docx(vp):
        return {
            "ok": False,
            "aksi": "gagal_verifikasi",
            "error": "pip selesai tapi import docx gagal",
        }
    return {"ok": True, "aksi": "terpasang", "python_docx": vp}


def status_ringkas():
    py_docx = python_untuk_docx()
    versi_path = os.path.join(REPO, "VERSION")
    versi = open(versi_path, encoding="utf-8").read().strip() if os.path.exists(versi_path) else "unknown"
    return {
        "ok": sys.version_info >= (3, 8),
        "versi_app": versi,
        "os": platform.system(),
        "python": sys.executable,
        "python_version": platform.python_version(),
        "data_ada": os.path.isdir(DATA_DIR),
        "profil_kandidat_ada": os.path.isfile(os.path.join(DATA_DIR, "profil-kandidat.md")),
        "prescreen_ada": os.path.isfile(os.path.join(DATA_DIR, "job-hunt", "profil-prescreen.json")),
        "keyword_bank_ada": os.path.isfile(os.path.join(DATA_DIR, "job-hunt", "keyword-bank.json")),
        "dashboard_ada": os.path.isfile(BOARD_PATH),
        "docx_siap": py_docx is not None,
        "python_docx": py_docx,
    }


def main():
    p = argparse.ArgumentParser(description="Setup lingkungan lokal ingpo-loker.")
    p.add_argument("--check", action="store_true", help="cek status lingkungan")
    p.add_argument("--init-data", action="store_true", help="buat struktur folder data/")
    p.add_argument("--nama", default=None, help="nama kandidat awal untuk dashboard (opsional)")
    p.add_argument("--install-docx", action="store_true", help="pasang python-docx ke .venv lokal")
    p.add_argument("--all", action="store_true", help="jalankan --init-data dan --install-docx")
    args = p.parse_args()

    if not any([args.check, args.init_data, args.install_docx, args.all]):
        args.check = True

    hasil = {}
    if args.init_data or args.all:
        hasil["init_data_dibuat"] = init_data(nama_kandidat=args.nama)
    if args.install_docx or args.all:
        hasil["docx"] = install_docx()
    hasil["status"] = status_ringkas()
    ok = hasil["status"]["ok"] and hasil.get("docx", {}).get("ok", True)
    hasil["ok"] = ok
    print(json.dumps(hasil, indent=2, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
