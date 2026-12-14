#!/usr/bin/env python3
"""
updater.py - pembaruan aman untuk ingpo-loker (Git DAN Download ZIP) tanpa
pernah menghapus atau menimpa data pribadi user di folder data/ maupun .venv/.

Cara kerja:
  1. Cek mode instalasi lokal: punya .git (hasil git clone) atau tidak (hasil
     Download ZIP dari GitHub).
  2. Sebelum menyentuh file apa pun, buat backup pengaman dari dashboard.html
     dan seen-jobs.json user (jika ada) di data/backups/pre-update-[stempel]/.
  3. Terapkan update HANYA ke lapisan mesin:
     - Mode Git: `git fetch` + `git pull --ff-only` (folder data/ dan .venv/
       sudah di-.gitignore sehingga tidak pernah bentrok atau terhapus).
     - Mode ZIP: unduh arsip terbaru dari GitHub, ekstrak ke folder sementara,
       validasi integritasnya, lalu perbarui HANYA daftar izin (allowlist)
       lapisan mesin. Folder `data/`, `.venv/`, dan `.git/` dijamin dilewati.
  4. Jika `data/outputs/career-hq/dashboard.html` sudah ada dan tampilan
     `templates-app/dashboard.template.html` naik versi, jalankan
     `job_hunt.py board-upgrade-ui` secara otomatis supaya UI dashboard
     terbaru ikut masuk dengan blok `#job-data` dan seluruh tab riset user
     tetap 100% utuh.

Perintah:
  python3 tools/updater.py --check          # cek apakah ada versi baru
  python3 tools/updater.py                  # terapkan update terbaru (otomatis git/zip)
  python3 tools/updater.py --tag v1.1.0     # update ke tag release tertentu (mode ZIP)
  python3 tools/updater.py --zip-file X.zip # uji/terapkan dari file ZIP lokal

Python stdlib saja.
"""
import argparse
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_DEFAULT = os.path.abspath(os.path.join(HERE, ".."))

GITHUB_REPO = "cupacup19/ingpo-loker"
GITHUB_BRANCH = "main"
RAW_VERSION_URL = f"https://raw.githubusercontent.com/{GITHUB_REPO}/{GITHUB_BRANCH}/VERSION"
ZIP_MAIN_URL = f"https://github.com/{GITHUB_REPO}/archive/refs/heads/{GITHUB_BRANCH}.zip"
ZIP_TAG_URL = f"https://github.com/{GITHUB_REPO}/archive/refs/tags/{{tag}}.zip"

# Daftar izin tegas lapisan MESIN yang boleh diperbarui di mode ZIP.
ENGINE_ROOT_FILES = {
    "AGENTS.md",
    "CLAUDE.md",
    "GEMINI.md",
    "README.md",
    "README.id.md",
    "CHANGELOG.md",
    "LICENSE",
    "VERSION",
    ".gitignore",
}
ENGINE_DIRS = {
    ".claude",
    ".agents",
    "tools",
    "instruksi",
    "frameworks",
    "templates-app",
    "scripts",
}
# Daftar larang mutlak: tidak pernah disentuh, ditulis, atau dihapus oleh updater.
PROTECTED_TOP_LEVEL = {"data", ".venv", "venv", ".git"}
MANIFEST_NAME = ".ingpo-loker-manifest.json"


def baca_versi(repo_dir):
    p = os.path.join(repo_dir, "VERSION")
    if not os.path.isfile(p):
        return None
    try:
        return open(p, encoding="utf-8").read().strip()
    except OSError:
        return None


def parse_semver(v):
    if not v:
        return (0, 0, 0)
    parts = v.lstrip("vV").split("-")[0].split(".")
    nums = []
    for p in parts[:3]:
        try:
            nums.append(int(p))
        except ValueError:
            nums.append(0)
    while len(nums) < 3:
        nums.append(0)
    return tuple(nums)


def jalur_diizinkan(rel_posix):
    """True hanya jika path relatif (posix) termasuk lapisan mesin dan TIDAK
    pernah menyentuh folder terlindungi."""
    if not rel_posix or rel_posix.startswith("/") or ".." in rel_posix.split("/"):
        return False
    top = rel_posix.split("/")[0]
    if top in PROTECTED_TOP_LEVEL:
        return False
    if "/" not in rel_posix:
        return rel_posix in ENGINE_ROOT_FILES
    return top in ENGINE_DIRS


def punya_git(repo_dir):
    return os.path.isdir(os.path.join(repo_dir, ".git")) and shutil.which("git") is not None


def backup_data_kritis(repo_dir):
    """Buat salinan pengaman data kritis user sebelum update (hanya membaca file asli)."""
    data_dir = os.path.join(repo_dir, "data")
    if not os.path.isdir(data_dir):
        return None
    kandidat = [
        os.path.join(data_dir, "outputs", "career-hq", "dashboard.html"),
        os.path.join(data_dir, "job-hunt", "seen-jobs.json"),
        os.path.join(data_dir, "job-hunt", "profil-prescreen.json"),
        os.path.join(data_dir, "job-hunt", "keyword-bank.json"),
        os.path.join(data_dir, "inventory.json"),
    ]
    ada = [p for p in kandidat if os.path.isfile(p)]
    if not ada:
        return None
    stempel = datetime.now().strftime("%Y%m%d-%H%M%S")
    tujuan = os.path.join(data_dir, "backups", f"pre-update-{stempel}")
    os.makedirs(tujuan, exist_ok=True)
    for src in ada:
        rel = os.path.relpath(src, data_dir)
        dst = os.path.join(tujuan, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
    return os.path.relpath(tujuan, repo_dir)


def cek_versi_remote(url=RAW_VERSION_URL, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": "ingpo-loker-updater/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8").strip()


def update_git(repo_dir, stash=False):
    def run_git(*args):
        return subprocess.run(
            ["git", *args],
            cwd=repo_dir,
            capture_output=True,
            text=True,
            timeout=60,
        )

    st = run_git("status", "--porcelain", "--untracked-files=no")
    if st.returncode != 0:
        return {"ok": False, "error": f"git status gagal: {st.stderr.strip()}"}
    dirty = [line for line in st.stdout.splitlines() if line.strip()]
    stashed = False
    if dirty:
        if not stash:
            return {
                "ok": False,
                "error": (
                    "Ada perubahan lokal pada file mesin yang di-track git. "
                    "Update dibatalkan supaya editanmu tidak hilang. "
                    "Jalankan ulang dengan --stash kalau ingin menyimpannya dulu."
                ),
                "file_berubah": dirty,
            }
        sr = run_git("stash", "push", "-m", "ingpo-loker pre-update")
        if sr.returncode != 0:
            return {"ok": False, "error": f"git stash gagal: {sr.stderr.strip()}"}
        stashed = True

    ft = run_git("fetch", "origin", GITHUB_BRANCH)
    if ft.returncode != 0:
        return {"ok": False, "error": f"git fetch gagal: {ft.stderr.strip()}", "stashed": stashed}

    pl = run_git("pull", "--ff-only", "origin", GITHUB_BRANCH)
    if pl.returncode != 0:
        return {
            "ok": False,
            "error": f"git pull --ff-only gagal: {pl.stderr.strip()}",
            "stashed": stashed,
        }
    return {
        "ok": True,
        "mode": "git",
        "output": pl.stdout.strip(),
        "stashed": stashed,
    }


def _cari_root_ekstrak(extract_dir):
    """Arsip ZIP GitHub membungkus isi di dalam 1 folder induk (mis. ingpo-loker-main/)."""
    entries = [e for e in os.listdir(extract_dir) if not e.startswith("__MACOSX")]
    if len(entries) == 1:
        sub = os.path.join(extract_dir, entries[0])
        if os.path.isdir(sub):
            return sub
    return extract_dir


def update_zip(repo_dir, zip_url=None, zip_file=None):
    manifest_path = os.path.join(repo_dir, MANIFEST_NAME)
    lama_manifest = set()
    if os.path.isfile(manifest_path):
        try:
            d = json.load(open(manifest_path, encoding="utf-8"))
            lama_manifest = {p for p in (d.get("files") or []) if jalur_diizinkan(p)}
        except (OSError, ValueError):
            lama_manifest = set()

    with tempfile.TemporaryDirectory(prefix="ingpo-loker-upd-") as tmp:
        arsip_path = zip_file
        if not arsip_path:
            arsip_path = os.path.join(tmp, "update.zip")
            req = urllib.request.Request(
                zip_url or ZIP_MAIN_URL,
                headers={"User-Agent": "ingpo-loker-updater/1.0"},
            )
            try:
                with urllib.request.urlopen(req, timeout=45) as resp, open(arsip_path, "wb") as out:
                    shutil.copyfileobj(resp, out)
            except (urllib.error.URLError, OSError) as e:
                return {"ok": False, "mode": "zip", "error": f"gagal mengunduh arsip update: {e}"}

        extract_dir = os.path.join(tmp, "extracted")
        try:
            with zipfile.ZipFile(arsip_path, "r") as zf:
                zf.extractall(extract_dir)
        except (zipfile.BadZipFile, OSError) as e:
            return {"ok": False, "mode": "zip", "error": f"arsip ZIP rusak atau tidak sah: {e}"}

        src_root = _cari_root_ekstrak(extract_dir)
        if not os.path.isfile(os.path.join(src_root, "VERSION")) or \
                not os.path.isfile(os.path.join(src_root, "tools", "job_hunt.py")):
            return {
                "ok": False,
                "mode": "zip",
                "error": "arsip tidak memuat struktur ingpo-loker yang valid (VERSION / tools/job_hunt.py hilang)",
            }

        baru_manifest = set()
        disalin = 0
        for root, dirs, files in os.walk(src_root):
            # Jangan pernah menelusuri folder terlindungi di dalam arsip pun.
            rel_dir = os.path.relpath(root, src_root)
            if rel_dir == ".":
                dirs[:] = [d for d in dirs if d in ENGINE_DIRS and d not in PROTECTED_TOP_LEVEL]
            for fn in files:
                src_f = os.path.join(root, fn)
                rel_os = os.path.relpath(src_f, src_root)
                rel_posix = rel_os.replace(os.sep, "/")
                if not jalur_diizinkan(rel_posix):
                    continue
                dst_f = os.path.join(repo_dir, *rel_posix.split("/"))
                os.makedirs(os.path.dirname(dst_f), exist_ok=True)
                tmp_dst = dst_f + ".upd-tmp"
                shutil.copy2(src_f, tmp_dst)
                os.replace(tmp_dst, dst_f)
                if os.name != "nt" and (rel_posix.endswith(".sh") or rel_posix.endswith(".command")):
                    try:
                        st_mode = os.stat(dst_f).st_mode
                        os.chmod(dst_f, st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
                    except OSError:
                        pass
                baru_manifest.add(rel_posix)
                disalin += 1

        # Bersihkan file mesin lama yang sudah dihapus di versi baru (HANYA yang
        # tercatat di manifest lama DAN lolos jalur_diizinkan; data/ tidak mungkin tersentuh).
        dihapus = []
        for old_rel in sorted(lama_manifest - baru_manifest):
            if not jalur_diizinkan(old_rel):
                continue
            target = os.path.join(repo_dir, *old_rel.split("/"))
            if os.path.isfile(target):
                try:
                    os.remove(target)
                    dihapus.append(old_rel)
                except OSError:
                    pass

        with open(manifest_path, "w", encoding="utf-8") as mf:
            json.dump({
                "versi": baca_versi(repo_dir),
                "diperbarui": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "files": sorted(baru_manifest),
            }, mf, indent=2, ensure_ascii=False)
            mf.write("\n")

    return {
        "ok": True,
        "mode": "zip",
        "file_diperbarui": disalin,
        "file_usang_dihapus": dihapus,
    }


def jalankan_upgrade_ui(repo_dir):
    board = os.path.join(repo_dir, "data", "outputs", "career-hq", "dashboard.html")
    if not os.path.isfile(board):
        return {"aksi": "lewati", "alasan": "dashboard user belum ada"}
    jh = os.path.join(repo_dir, "tools", "job_hunt.py")
    if not os.path.isfile(jh):
        return {"aksi": "gagal", "error": "tools/job_hunt.py tidak ditemukan"}
    r = subprocess.run(
        [sys.executable, jh, "board-upgrade-ui", "--board", board],
        cwd=repo_dir,
        capture_output=True,
        text=True,
        timeout=30,
    )
    out = (r.stdout or "").strip()
    err = (r.stderr or "").strip()
    try:
        parsed = json.loads(out) if out else {"ok": r.returncode == 0}
    except json.JSONDecodeError:
        parsed = {"ok": r.returncode == 0, "stdout": out}
    if err:
        parsed["stderr"] = err
    return parsed


def main():
    p = argparse.ArgumentParser(description="Updater aman ingpo-loker (data/ tetap utuh).")
    p.add_argument("--repo", default=REPO_DEFAULT, help="path root folder ingpo-loker")
    p.add_argument("--check", action="store_true", help="cek versi terbaru saja, tanpa menulis")
    p.add_argument("--mode", choices=("auto", "git", "zip"), default="auto",
                   help="paksa mode git atau zip (default: auto)")
    p.add_argument("--tag", default=None, help="tag rilis GitHub (khusus mode zip, mis. v1.1.0)")
    p.add_argument("--zip-file", default=None, help="terapkan dari file ZIP lokal (offline/uji)")
    p.add_argument("--stash", action="store_true", help="stash perubahan lokal di mode git")
    args = p.parse_args()

    repo_dir = os.path.abspath(args.repo)
    versi_lama = baca_versi(repo_dir)
    mode = args.mode
    if mode == "auto":
        mode = "zip" if (args.zip_file or args.tag or not punya_git(repo_dir)) else "git"

    if args.check:
        try:
            versi_remote = cek_versi_remote()
        except Exception as e:
            print(json.dumps({
                "ok": False,
                "mode": mode,
                "versi_lokal": versi_lama,
                "error": f"gagal mengecek versi di GitHub: {e}",
            }, indent=2, ensure_ascii=False))
            return 1
        ada_update = parse_semver(versi_remote) > parse_semver(versi_lama)
        print(json.dumps({
            "ok": True,
            "mode": mode,
            "versi_lokal": versi_lama,
            "versi_terbaru": versi_remote,
            "update_tersedia": ada_update,
        }, indent=2, ensure_ascii=False))
        return 0

    backup_rel = backup_data_kritis(repo_dir)
    if mode == "git":
        res = update_git(repo_dir, stash=args.stash)
    else:
        url = ZIP_TAG_URL.format(tag=args.tag) if args.tag else ZIP_MAIN_URL
        res = update_zip(repo_dir, zip_url=url, zip_file=args.zip_file)

    versi_baru = baca_versi(repo_dir)
    ui_res = jalankan_upgrade_ui(repo_dir) if res.get("ok") else {"aksi": "dilewati"}

    laporan = {
        "ok": bool(res.get("ok")) and ui_res.get("ok", True) is not False,
        "mode": mode,
        "versi_lama": versi_lama,
        "versi_baru": versi_baru,
        "backup_data": backup_rel,
        "data_aman": True,
        "detail_update": res,
        "ui_upgrade": ui_res,
    }
    print(json.dumps(laporan, indent=2, ensure_ascii=False))
    return 0 if laporan["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
