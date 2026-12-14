"""Unit test untuk job_hunt.py, papan_sidik.py, job_board_server.py, dan fitur
publik ingpo-loker (area multi-kota, board-init, board-upgrade-ui, pagar).

Jalankan dari root repo:
    python3 tools/test_job_hunt.py
Tidak menyentuh portal internet, state asli, atau dashboard asli.
"""
import contextlib
import hashlib
import io
import json
import os
import re
import ssl
import sys
import tempfile
import urllib.error
import urllib.parse
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
REPO_DIR = TOOLS_DIR.parent
sys.path.insert(0, str(TOOLS_DIR))
import job_hunt as j  # noqa: E402
import job_board_server as srv  # noqa: E402
import papan_sidik  # noqa: E402

# 1. BUG-001: kata asing dicocokkan sebagai kata utuh.
for lok in ("Cikarang Pusat", "Cikarang", "Nusa Dua", "Nusa Penida", "Jakarta Pusat"):
    assert j.klasifikasi_lokasi(lok) == "indonesia", lok
for lok in ("USA", "Austin, Texas", "Kuala Lumpur, Malaysia", "Indiana"):
    assert j.klasifikasi_lokasi(lok) == "asing", lok

# 2. BUG-002: kembar lintas portal di dua file input yang sama-sama baru.
jobs = [
    {"portal": "jobstreet", "id": "1", "title": "Associate, Social Media Manager",
     "company": "Traveloka"},
    {"portal": "linkedin", "id": "2", "title": "Associate, Social Media Manager",
     "company": "Traveloka", "kembar_di_state": ["lama:9"]},
    {"portal": "linkedin", "id": "2", "title": "Associate, Social Media Manager",
     "company": "Traveloka"},
    {"portal": "kalibrr", "id": "3", "title": "Content Strategist", "company": "Boga Group"},
    {"id": "jobstreet:4", "posisi": "Content Strategist", "perusahaan": "PT Boga Group"},
    {"portal": "jobstreet", "id": "5", "title": "Content Strategist", "company": "Boga Group"},
    {"portal": "linkedin", "id": "6", "title": "Videographer", "company": "Lain"},
]
asli = [dict(x) for x in jobs]
assert j.kembar_di_input(jobs) == [["jobstreet:1", "linkedin:2"],
                                    ["jobstreet:4", "jobstreet:5", "kalibrr:3"]], \
    j.kembar_di_input(jobs)
assert jobs == asli, "kembar_di_input tidak boleh mengubah input"

# 3. BUG-003: plafon Kalibrr di atas katalog.
k = j.Kalibrr
assert k.limit_bawaan == k.MAKS_HALAMAN * k.PER_HALAMAN >= 2110

# 4. BUG-004: gagal verifikasi TLS langsung jadi PortalError tanpa retry.
panggilan = []
urlopen_asli = j.urllib.request.urlopen


def urlopen_palsu(*a, **kw):
    panggilan.append(1)
    raise urllib.error.URLError(ssl.SSLCertVerificationError("CERTIFICATE_VERIFY_FAILED"))


j.urllib.request.urlopen = urlopen_palsu
try:
    j.fetch("https://contoh.invalid")
    raise AssertionError("fetch seharusnya gagal")
except j.PortalError as e:
    assert "TLS lokal" in str(e), e
finally:
    j.urllib.request.urlopen = urlopen_asli
assert len(panggilan) == 1, f"di-retry {len(panggilan)} kali"

# 5. BUG-005: Jobstreet search memakai host terpadu SEEK (au.seek.com).
assert j.Jobstreet.SEARCH == "https://au.seek.com/api/jobsearch/v5/search", j.Jobstreet.SEARCH
url_terpanggil = []
fetch_asli = j.fetch


def fetch_jobstreet_palsu(url, headers=None, data=None, timeout=20, max_retries=4):
    url_terpanggil.append(url)
    return json.dumps({
        "totalCount": 186,
        "data": [{
            "id": "96460637",
            "title": "Digital Marketing Specialist",
            "companyName": "Contoh Corp",
            "locations": [{"label": "Bandung, Jawa Barat"}],
            "listingDate": "2026-12-14T08:00:00Z",
            "salaryLabel": "Rp\xa07.000.000 - Rp\xa09.000.000 per month",
            "workTypes": ["Full time"],
            "teaser": "Manage paid ads and SEO.",
        }],
    })


j.fetch = fetch_jobstreet_palsu
try:
    hasil_js, meta_js = j.Jobstreet().search("digital marketing", "Bandung", 14, 1)
finally:
    j.fetch = fetch_asli

assert len(url_terpanggil) == 1, url_terpanggil
qs_js = urllib.parse.parse_qs(urllib.parse.urlsplit(url_terpanggil[0]).query)
assert url_terpanggil[0].startswith("https://au.seek.com/api/jobsearch/v5/search?"), url_terpanggil[0]
assert qs_js.get("siteKey") == ["ID-Main"], qs_js
assert qs_js.get("locale") == ["id-ID"], qs_js
assert qs_js.get("where") == ["Bandung"], qs_js
assert "sortmode" not in qs_js, qs_js
assert hasil_js[0]["url"] == "https://id.jobstreet.com/id/job/96460637", hasil_js[0]

# 6. BUG-006: lokasi yang gagal ikut rincian_portal dan membuat meta tidak lengkap.
linkedin_search_asli = j.PORTALS["linkedin"].search
sleep_asli = j.time.sleep
sumber_asli = j.PROFIL_PRESCREEN_SUMBER
kr_asli, kt_asli = list(j.KATA_ROLE), list(j.KATA_TOLAK)


def search_palsu(query, lokasi, days, plafon):
    if lokasi and "Jakarta" in lokasi:
        raise j.PortalError("HTTP 429 Too Many Requests")
    return [], {"total_tersedia": 0, "diambil": 0, "sebab_berhenti": "habis"}


j.PORTALS["linkedin"].search = search_palsu
j.time.sleep = lambda s: None
j.PROFIL_PRESCREEN_SUMBER = "file"
j.KATA_ROLE = ["marketing"]
j.KATA_TOLAK = ["sales"]
try:
    with tempfile.TemporaryDirectory() as tmp:
        sys.argv = ["job_hunt.py", "search", "-q", "digital marketing", "--portal", "linkedin",
                    "--area", "jakarta-tangsel", "--state", str(Path(tmp) / "state.json")]
        keluar = io.StringIO()
        with contextlib.redirect_stdout(keluar):
            assert j.main() == 1
        meta = json.loads(keluar.getvalue())["meta"]
        gagal = [r for r in meta["rincian_portal"] if r["sebab_berhenti"] == "gagal"]
        assert len(gagal) == 1 and gagal[0]["lokasi"] == "Jakarta, Indonesia", meta["rincian_portal"]
        assert meta["total_tersedia_lengkap"] is False
        assert meta["terpotong"] and meta["terpotong_perlu_perhatian"]
        assert "GAGAL" in meta["peringatan"] and "Jakarta" in meta["peringatan"], meta["peringatan"]
finally:
    j.PORTALS["linkedin"].search = linkedin_search_asli
    j.time.sleep = sleep_asli
    j.PROFIL_PRESCREEN_SUMBER = sumber_asli
    j.KATA_ROLE, j.KATA_TOLAK = kr_asli, kt_asli

# 7. Multi-kota Indonesia + area_default + area_custom dari profil-prescreen.json.
for preset in ("jakarta-tangsel", "jabodetabek", "bandung", "surabaya", "yogyakarta",
               "semarang", "bali", "medan", "makassar", "indonesia-remote", "indonesia-all"):
    assert preset in j.AREAS, f"preset {preset} hilang"

assert j.cocok_area("Bandung, West Java", j.AREAS["bandung"]) is True
assert j.cocok_area("Jakarta Selatan", j.AREAS["bandung"]) is False
assert j.cocok_area("Malang, East Java", j.AREAS["indonesia-all"]) is True
assert j.cocok_area("Remote, Indonesia", j.AREAS["indonesia-remote"]) is True

with tempfile.TemporaryDirectory() as tmp:
    prof_path = Path(tmp) / "profil-prescreen.json"
    prof_path.write_text(json.dumps({
        "area_default": "custom",
        "area_custom": {
            "label": "Malang Raya",
            "query": {"linkedin": ["Malang, East Java, Indonesia"], "jobstreet": ["Malang"]},
            "izinkan": ["malang", "batu"],
            "tolak": ["surabaya"],
        },
        "kata_role": ["finance", "akuntan"],
        "kata_tolak": ["sales"],
    }), encoding="utf-8")
    dipilih = j.muat_area_profil(str(prof_path))
    assert dipilih == "custom", dipilih
    assert "custom" in j.AREAS
    assert j.cocok_area("Kota Batu, Jawa Timur", j.AREAS["custom"]) is True
    assert j.cocok_area("Surabaya", j.AREAS["custom"]) is False
    j.AREAS.pop("custom", None)

# 8. board-init, board-merge, pagar #job-data, dan board-upgrade-ui (zero data loss!).
tpl_asli = REPO_DIR / "templates-app" / "dashboard.template.html"
assert tpl_asli.is_file(), "templates-app/dashboard.template.html wajib ada"

with tempfile.TemporaryDirectory() as tmp:
    tmp_p = Path(tmp)
    board = tmp_p / "dashboard.html"
    state = tmp_p / "seen-jobs.json"
    shortlist = tmp_p / "shortlist.json"

    # 8a. board-init
    sys.argv = ["job_hunt.py", "board-init", "--board", str(board),
                "--template", str(tpl_asli), "--nama", "Rina Kartika"]
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        assert j.main() == 0
    res_init = json.loads(buf.getvalue())
    assert res_init["ok"] and res_init["aksi"] == "dibuat", res_init

    # 8b. board-init tidak menimpa dashboard yang sudah ada tanpa --force
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        assert j.main() == 0
    assert json.loads(buf.getvalue())["aksi"] == "sudah_ada"

    # 8c. board-merge memasukkan 1 lowongan valid + memperbarui sidik jari
    shortlist.write_text(json.dumps({
        "meta": {
            "run": "2026-12-15-0900",
            "sumber": "search",
            "periode_hari": 14,
            "portal": ["linkedin"],
            "portal_bermasalah": [],
            "kueri": ["finance analyst"],
            "area": "bandung",
            "rentang_tanggal": ["2026-12-02", "2026-12-15"],
            "total_ditemukan": 1,
            "jd_diambil": 1,
            "catatan_cakupan": "uji lokal",
        },
        "jobs": [{
            "id": "linkedin:999888777",
            "skor": 82,
            "verdict": "Sangat cocok",
            "posisi": "Finance Analyst",
            "perusahaan": "PT Contoh Maju",
            "portal": "linkedin",
            "lokasi": "Bandung",
            "tanggal": "2026-12-14",
            "ditemukan": "2026-12-15",
            "gaji": "Rp 10-12 juta",
            "url": "https://www.linkedin.com/jobs/view/999888777",
            "level": "specialist",
            "mutu_skor": "penuh",
            "dimensi": {"craft": 85, "experience": 80, "culture": 78, "career": 82},
            "kekuatan": ["Analisis laporan keuangan kuat"],
            "gap": ["Belum memakai SAP"],
            "flag": [],
            "status": "baru",
        }],
        "disaring": [],
    }), encoding="utf-8")

    sys.argv = ["job_hunt.py", "board-merge", "--input", str(shortlist),
                "--board", str(board), "--state", str(state)]
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        assert j.main() == 0
    res_bm = json.loads(buf.getvalue())
    assert res_bm["ok"] and res_bm["verifikasi"] == "lolos" and res_bm["sesudah"] == 1, res_bm

    # 8d. Simulasi user menambah tab riset perusahaan di dalam USER-TABS & USER-RESEARCH
    html_user = board.read_text(encoding="utf-8")
    html_user = html_user.replace(
        "<!-- USER-TABS-START -->",
        '<!-- USER-TABS-START -->\n<button class="tab active" data-target="contoh">PT Contoh Maju <span class="tab-badge riset">Riset</span></button>',
        1,
    ).replace(
        "<!-- USER-RESEARCH-START -->",
        '<!-- USER-RESEARCH-START -->\n<div class="company active" id="contoh"><p>Arsip riset penting milik user.</p></div>',
        1,
    )
    board.write_text(html_user, encoding="utf-8")
    # Pagar harus mengizinkan editan riset di luar #job-data!
    cek_riset = papan_sidik.periksa_dan_pulihkan(str(board))
    assert cek_riset["aksi"] == "cocok", cek_riset

    # 8e. Simulasi editan tangan tidak sah pada #job-data -> pagar otomatis memulihkan!
    sha_sebelum_tamper = hashlib.sha256(
        papan_sidik.ambil_blok(board.read_text(encoding="utf-8")).group(2).encode("utf-8")
    ).hexdigest()
    board.write_text(
        board.read_text(encoding="utf-8").replace("PT Contoh Maju", "PT RUSAK", 1)
        if False else
        board.read_text(encoding="utf-8").replace('"skor": 82', '"skor": 11', 1),
        encoding="utf-8",
    )
    cek_tamper = papan_sidik.periksa_dan_pulihkan(str(board))
    assert cek_tamper["aksi"] == "dipulihkan", cek_tamper
    sha_sesudah_pulih = hashlib.sha256(
        papan_sidik.ambil_blok(board.read_text(encoding="utf-8")).group(2).encode("utf-8")
    ).hexdigest()
    assert sha_sesudah_pulih == sha_sebelum_tamper

    # 8f. board-upgrade-ui ke template v1.1.0 baru: UI berubah, #job-data & riset 100% utuh!
    tpl_v2 = tmp_p / "dashboard.v2.html"
    tpl_v2_html = re.sub(
        r"INGPO-LOKER-UI-VERSION:\s*[^\s]+",
        "INGPO-LOKER-UI-VERSION: 1.1.0",
        tpl_asli.read_text(encoding="utf-8"),
        count=1,
    ).replace(
        "<title>Career HQ · papan lowongan + riset lamaran</title>",
        "<title>Career HQ v1.1 · papan lowongan + riset lamaran</title>", 1
    )
    tpl_v2.write_text(tpl_v2_html, encoding="utf-8")

    sys.argv = ["job_hunt.py", "board-upgrade-ui", "--board", str(board), "--template", str(tpl_v2)]
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        assert j.main() == 0
    res_up = json.loads(buf.getvalue())
    assert res_up["ok"] and res_up["aksi"] == "diperbarui" and res_up["verifikasi"] == "lolos", res_up
    assert res_up["tabs_dipindah"] and res_up["riset_dipindah"], res_up

    upgraded = board.read_text(encoding="utf-8")
    assert "INGPO-LOKER-UI-VERSION: 1.1.0" in upgraded
    assert "Career HQ v1.1" in upgraded
    assert "Arsip riset penting milik user." in upgraded
    assert 'data-target="contoh"' in upgraded
    assert '"nama_kandidat": "Rina Kartika"' in upgraded
    assert '"linkedin:999888777"' in upgraded
    # Sidik jari pagar juga ikut sinkron!
    assert papan_sidik.periksa_dan_pulihkan(str(board))["aksi"] == "cocok"

# 9. job_board_server.ubah_status: status hanya boleh naik tanpa batalkan=True.
st_uji = {"seen": {"linkedin:1": {"status": "ranked"}}}
kode, pay = srv.ubah_status(st_uji, "linkedin:1", "dilamar")
assert kode == 200 and st_uji["seen"]["linkedin:1"]["status"] == "dilamar", (kode, pay)
kode, pay = srv.ubah_status(st_uji, "linkedin:1", "ranked", batalkan=False)
assert kode == 409 and st_uji["seen"]["linkedin:1"]["status"] == "dilamar", (kode, pay)
kode, pay = srv.ubah_status(st_uji, "linkedin:1", "ranked", batalkan=True)
assert kode == 200 and st_uji["seen"]["linkedin:1"]["status_sebelumnya"] == "dilamar", (kode, pay)

print("test_job_hunt: ALL PASSED")
