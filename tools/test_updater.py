"""Unit test untuk tools/updater.py.

Membuktikan bahwa saat maintainer merilis update/patch baru, user yang sudah
mengunduh repo (mode Download ZIP maupun Git) menerima pembaruan lapisan mesin
DAN upgrade UI dashboard TANPA kehilangan satu file pun di folder data/ maupun .venv/.

Jalankan dari root repo:
    python3 tools/test_updater.py
"""
import contextlib
import io
import json
import os
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
REPO_DIR = TOOLS_DIR.parent
sys.path.insert(0, str(TOOLS_DIR))
import updater  # noqa: E402


def buat_zip_rilis(sumber_repo, tujuan_zip, versi_baru="1.1.0", ui_versi="1.1.0",
                   tambahan_file=None, skip_file=None):
    """Bangun arsip ZIP bergaya GitHub archive (folder induk ingpo-loker-main/)."""
    skip_file = set(skip_file or [])
    with zipfile.ZipFile(tujuan_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        for rel_root in updater.ENGINE_ROOT_FILES:
            p = sumber_repo / rel_root
            if not p.is_file() or rel_root in skip_file:
                continue
            isi = p.read_bytes()
            if rel_root == "VERSION":
                isi = (versi_baru + "\n").encode("utf-8")
            zf.writestr(f"ingpo-loker-main/{rel_root}", isi)
        for dname in updater.ENGINE_DIRS:
            dpath = sumber_repo / dname
            if not dpath.is_dir():
                continue
            for root, _, files in os.walk(dpath):
                for fn in files:
                    fp = Path(root) / fn
                    rel = fp.relative_to(sumber_repo).as_posix()
                    if "__pycache__" in rel or rel.endswith(".pyc") or rel in skip_file:
                        continue
                    isi = fp.read_bytes()
                    if rel == "templates-app/dashboard.template.html":
                        isi = re.sub(
                            r"INGPO-LOKER-UI-VERSION:\s*[^\s]+",
                            f"INGPO-LOKER-UI-VERSION: {ui_versi}",
                            isi.decode("utf-8"),
                            count=1,
                        ).replace(
                            "<title>Career HQ · papan lowongan + riset lamaran</title>",
                            f"<title>Career HQ {ui_versi} · papan lowongan + riset lamaran</title>", 1
                        ).encode("utf-8")
                    zf.writestr(f"ingpo-loker-main/{rel}", isi)
        for rel, konten in (tambahan_file or {}).items():
            zf.writestr(f"ingpo-loker-main/{rel}", konten)
        # Sengaja sisipkan file jebakan di data/ dalam ZIP untuk membuktikan
        # bahwa updater TIDAK PERNAH menulis ke folder data/ user!
        zf.writestr("ingpo-loker-main/data/profil-kandidat.md", "JEBAKAN HARUS DILEWATI")


# 1. Uji allowlist & denylist jalur_diizinkan.
assert updater.jalur_diizinkan("tools/job_hunt.py") is True
assert updater.jalur_diizinkan("VERSION") is True
assert updater.jalur_diizinkan("data/profil-kandidat.md") is False
assert updater.jalur_diizinkan("data/cv-master/cv.docx") is False
assert updater.jalur_diizinkan(".venv/bin/python") is False
assert updater.jalur_diizinkan(".git/config") is False
assert updater.jalur_diizinkan("../outside.txt") is False

# 2. Simulasi penuh user non-IT (hasil Download ZIP) melakukan update 1.0.0 -> 1.1.0!
with tempfile.TemporaryDirectory() as tmp:
    tmp_p = Path(tmp)
    user_repo = tmp_p / "ingpo-loker-user"
    user_repo.mkdir()

    # Salin versi awal 1.0.0 ke folder user (tanpa .git, seperti hasil Download ZIP).
    zip_v1 = tmp_p / "v1.zip"
    buat_zip_rilis(REPO_DIR, zip_v1, versi_baru="1.0.0", ui_versi="1.0.0",
                   tambahan_file={"tools/legacy_dummy.txt": "file lama yg akan dihapus di v1.1"})
    res1 = updater.update_zip(str(user_repo), zip_file=str(zip_v1))
    assert res1["ok"], res1
    assert (user_repo / "tools" / "legacy_dummy.txt").is_file()

    # Buat data pribadi user (CV, profil, seen-jobs, .venv, dan dashboard berisi lowongan + riset).
    (user_repo / "data" / "cv-master").mkdir(parents=True)
    (user_repo / "data" / "job-hunt").mkdir(parents=True)
    (user_repo / "data" / "outputs" / "career-hq").mkdir(parents=True)
    (user_repo / ".venv").mkdir(parents=True)

    cv_bytes = b"ISI CV PRIBADI USER 100 PERSEN UTUH"
    (user_repo / "data" / "cv-master" / "CV-User.docx").write_bytes(cv_bytes)
    (user_repo / "data" / "profil-kandidat.md").write_text("# Profil Asli Budi\nDomisili: Surabaya\n", encoding="utf-8")
    seen_isi = {"seen": {"linkedin:12345": {"status": "dilamar", "title": "Product Manager"}}}
    (user_repo / "data" / "job-hunt" / "seen-jobs.json").write_text(json.dumps(seen_isi), encoding="utf-8")
    (user_repo / ".venv" / "penanda.txt").write_text("venv-aktif", encoding="utf-8")

    # Dashboard user dengan 1 lowongan + 1 tab riset perusahaan.
    tpl_html = (user_repo / "templates-app" / "dashboard.template.html").read_text(encoding="utf-8")
    user_board = tpl_html.replace(
        '"jobs": []',
        '"jobs": [{"id": "linkedin:12345", "skor": 88, "verdict": "Sangat cocok", '
        '"posisi": "Product Manager", "perusahaan": "PT Nusantara", "portal": "linkedin", '
        '"lokasi": "Surabaya", "tanggal": "2026-12-14", "ditemukan": "2026-12-15", '
        '"url": "https://www.linkedin.com/jobs/view/12345", "level": "lead", "status": "dilamar"}]',
        1,
    ).replace(
        "<!-- USER-TABS-START -->",
        '<!-- USER-TABS-START -->\n<button class="tab active" data-target="nusantara">PT Nusantara</button>',
        1,
    ).replace(
        "<!-- USER-RESEARCH-START -->",
        '<!-- USER-RESEARCH-START -->\n<div class="company active" id="nusantara">Riset PT Nusantara milik Budi</div>',
        1,
    )
    (user_repo / "data" / "outputs" / "career-hq" / "dashboard.html").write_text(user_board, encoding="utf-8")

    # Sekarang rilis v1.1.0 (hapus legacy_dummy.txt, tambah fitur_baru.txt, naikkan UI ke 1.1.0).
    zip_v2 = tmp_p / "v2.zip"
    buat_zip_rilis(REPO_DIR, zip_v2, versi_baru="1.1.0", ui_versi="1.1.0",
                   tambahan_file={"tools/fitur_baru.txt": "patch baru v1.1"})

    sys.argv = ["updater.py", "--repo", str(user_repo), "--zip-file", str(zip_v2)]
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = updater.main()
    assert rc == 0, buf.getvalue()
    lap = json.loads(buf.getvalue())
    assert lap["ok"] is True, lap
    assert lap["versi_lama"] == "1.0.0" and lap["versi_baru"] == "1.1.0", lap
    assert lap["mode"] == "zip", lap
    assert lap["backup_data"] is not None and (user_repo / lap["backup_data"]).is_dir(), lap
    assert lap["ui_upgrade"]["ok"] is True and lap["ui_upgrade"]["aksi"] == "diperbarui", lap

    # Verifikasi mesin terupdate & file usang dibersihkan.
    assert (user_repo / "tools" / "fitur_baru.txt").read_text(encoding="utf-8") == "patch baru v1.1"
    assert not (user_repo / "tools" / "legacy_dummy.txt").exists()

    # Verifikasi SEMUA data pribadi user & .venv 100% utuh (jebakan di ZIP dilewati!).
    assert (user_repo / "data" / "cv-master" / "CV-User.docx").read_bytes() == cv_bytes
    assert (user_repo / "data" / "profil-kandidat.md").read_text(encoding="utf-8") == "# Profil Asli Budi\nDomisili: Surabaya\n"
    assert json.loads((user_repo / "data" / "job-hunt" / "seen-jobs.json").read_text(encoding="utf-8")) == seen_isi
    assert (user_repo / ".venv" / "penanda.txt").read_text(encoding="utf-8") == "venv-aktif"

    # Verifikasi dashboard naik ke UI 1.1.0 sambil mempertahankan lowongan & riset user!
    board_baru = (user_repo / "data" / "outputs" / "career-hq" / "dashboard.html").read_text(encoding="utf-8")
    assert "INGPO-LOKER-UI-VERSION: 1.1.0" in board_baru
    assert "Career HQ 1.1.0" in board_baru
    assert "linkedin:12345" in board_baru
    assert "Riset PT Nusantara milik Budi" in board_baru
    assert 'data-target="nusantara"' in board_baru

print("test_updater: ALL PASSED")
