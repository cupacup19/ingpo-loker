#!/usr/bin/env python3
"""
job_hunt.py - mesin pencari lowongan untuk agent Recruiter.

Milik agent Recruiter. Agent lain tidak memakai skrip ini.

Portal yang didukung (endpoint publik, tanpa login, tanpa dependency di luar stdlib):
  linkedin   endpoint jobs-guest        filter umur lowongan native (f_TPR)
  jobstreet  api/jobsearch/v5 + GraphQL filter umur lowongan native (dateRange)
  kalibrr    kjs/job_board/search       SAPU BERSIH, tanpa kata kunci (sejak 12 Oktober 2026)
  dealls, glints  DINONAKTIFKAN 2 September 2026, tidak ikut pencarian.

Kalibrr, portal sapu bersih:
  Pencarian kata Kalibrr terlalu longgar untuk dipakai ("producer" memunculkan
  Product Manager), dan seluruh katalog Indonesia-nya kecil, sekitar 1.400
  lowongan aktif. Jadi Kalibrr tidak dicari per kata kunci: SELURUH lowongan
  aktif country=Indonesia disapu (50 per request, sekitar 28 request), lalu
  disaring di sisi klien. `-q` diabaikan untuk Kalibrr. Akibatnya dua hal:
    1. `search -q X` dengan --portal all MELEWATI Kalibrr dan mengumumkannya di
       meta `portal_dilewati`. Kalibrr disapu SEKALI per run lewat
       `search --portal kalibrr` tanpa -q. Tanpa ini tiap keyword menyapu ulang
       katalog yang sama, 11 keyword berarti sekitar 300 request untuk hasil
       yang identik.
    2. Karena sapuan membawa semua bidang, judul Kalibrr lewat saringan judul
       sasaran DULU (`kalibrr_judul_sasaran` di profil-prescreen.json), baru
       prescreen biasa. Kunci itu wajib ada, kalau tidak `search` berhenti
       dengan JUDUL_SASARAN_HILANG sebelum menyentuh portal.

Aturan umur lowongan bertanggal tutup:
  Lowongan yang portalnya menyebut tanggal tutup (field `closes`, saat ini cuma
  Kalibrr lewat application_end_date) LOLOS SELAMA TANGGAL TUTUPNYA BELUM LEWAT,
  berapa pun umur tayangnya. Jendela --days hanya berlaku untuk lowongan tanpa
  tanggal tutup. Diukur 12 Oktober 2026: 36 dari 54 lowongan Kalibrr yang lolos
  semua saringan tayang lebih dari 14 hari lalu tapi masih dibuka sampai
  November atau Desember. Aturan yang sama dipakai `backlog`, dan `status
  --pangkas` menahan entri yang tanggal tutupnya belum lewat. `posted` tetap
  tanggal tayang, untuk tampilan dan deteksi iklan diperbarui.

Perintah:
  search       cari lowongan di satu atau semua portal
  detail       ambil deskripsi lengkap satu lowongan
  board-merge  gabung lowongan berskor ke papan dashboard, sekalian naikkan
               statusnya di seen-jobs.json: `ranked` untuk kartu berskor penuh,
               `dikira` untuk kartu berskor sementara. Satu-satunya cara sah
               menulis blok #job-data, hasilnya dicadangkan lalu diverifikasi
  board-restore  kembalikan blok #job-data dari file cadangan papan, lewat jalur
               tulis yang sah (pengganti `cp cadangan dashboard.html`)
  board-init   buat dashboard Career HQ awal dari templates-app/dashboard.template.html
               (tidak menimpa dashboard yang sudah ada kecuali --force)
  board-upgrade-ui  perbarui tampilan HTML/CSS/JS dashboard ke versi template
               terbaru sambil menjaga blok #job-data dan semua tab riset user
               tetap 100% utuh (otomatis backup + verifikasi sha256)
  mark         tandai lowongan sudah terlihat, dari file hasil search. Dengan
               --status sekalian mencatat keputusan (`disaring`/`kedaluwarsa`)
  backlog      keluarkan lowongan yang ada di state tapi belum pernah dinilai,
               dibaca dari disk, tanpa mencari ulang ke portal. READ ONLY
  status       ringkasan state: new, ranked, disaring, dilamar, dilewati
               (+ --backfill, + --pangkas untuk rotasi ke arsip)
  health       cek portal masih hidup atau parsernya sudah busuk

Contoh:
  python3 job_hunt.py search -q "creative lead" --days 14
  python3 job_hunt.py search -q "videographer" --portal linkedin --format table
  python3 job_hunt.py search -q creative -l "Bandung, Indonesia"   # kota lain, sekali jalan
  python3 job_hunt.py search --portal kalibrr                     # sapu Kalibrr, sekali per run
  python3 job_hunt.py detail --portal linkedin --id 4439812712
  python3 job_hunt.py detail --portal kalibrr --id 273400
  python3 job_hunt.py health
  python3 job_hunt.py status
  python3 job_hunt.py backlog --umur-maks 14 --limit 20 --format table

  Di Windows pakai `python`, bukan `python3`.

Area:
  Default --area jakarta-tangsel (Jakarta, Tangerang Selatan, Tangerang). Satu area
  dijalankan sebagai beberapa query karena tiap portal mengenali nama tempat yang
  berbeda: LinkedIn 2 query (Jakarta, Tangerang Selatan), Jobstreet 2 query
  (Jakarta, Banten), Kalibrr 1 sapuan (Indonesia, sebab filter kotanya
  diabaikan server). Hasilnya SELALU disaring ulang di sisi klien, karena filter
  lokasi portal bisa diabaikan diam-diam. "BSD" dan "Bintaro" bukan nama yang
  dikenali portal mana pun, keduanya terjaring lewat pencarian Tangerang Selatan.
  Kota Tangerang tidak lagi dicari terpisah di LinkedIn, sebab query itu kembar
  dengan Jakarta (17 September 2026), lowongannya tetap masuk lewat hasil Jakarta.

Plafon hasil:
  Tanpa --limit, tiap portal memakai plafonnya sendiri (limit_bawaan): LinkedIn 150,
  Jobstreet 120, Kalibrr 4000 (cukup untuk seluruh katalog, batas aman 80
  halaman, sapuan berhenti sendiri di `count` server). Angkanya beda karena biaya satu request beda-beda: Jobstreet 30
  hasil sekali tembak, LinkedIn cuma 10. --limit yang diisi user menang untuk semua
  portal, dan jumlah halaman LinkedIn ikut plafon itu, bukan angka mati. Berapa pun
  plafonnya, meta output selalu memberi tahu kalau hasil terpotong (`terpotong`,
  `total_tersedia_portal`, `total_tersedia_lengkap`, `plafon_terpakai`), supaya
  papan tidak pernah tampak lengkap padahal cuma sebagian. LinkedIn juga menyetor
  `sebab_berhenti` per query: `habis` berarti portalnya yang kehabisan, sehingga
  `total_tersedia` di baris itu angka nyata; `plafon` berarti kita yang berhenti
  duluan, jadi sisanya tidak diketahui.

  Terpotong belum tentu rugi. Portal yang ekornya sudah pernah diuji punya kunci di
  data/job-hunt/uji-ekor.json, berkas PER REPO yang tidak ikut disalin
  ke repo lain, dan tiap baris terpotong dinilai lewat `potongan_dinilai`: `aman`
  (uji masih berlaku dan ekornya terbukti nyaris kosong), `basi` (uji sudah lewat
  umur, perlu diulang), atau None (belum pernah diuji, berkasnya tidak ada, atau
  barisnya memang tidak terpotong). `terpotong` tetap fakta mentah dan tidak
  pernah dilunakkan; `terpotong_perlu_perhatian` yang memisahkan pemotongan yang perlu ditindak dari
  pemotongan yang sudah terbukti tidak merugikan.

Prescreen:
  Judul lowongan disaring di dalam alat (KATA_ROLE dan KATA_TOLAK) supaya agent tidak
  perlu membaca ratusan judul yang jelas tidak relevan. Daftar katanya tidak lagi
  duduk di dalam kode: dibaca dari data/job-hunt/profil-prescreen.json.
  Cadangan bawaan di file ini sengaja kosong, jadi profil yang hilang atau rusak
  menghentikan `search` sebelum menyentuh portal. Sumber yang benar-benar dipakai
  selalu diumumkan di meta `profil_prescreen`. Yang gugur tidak
  dibuang diam-diam, semuanya dilaporkan di field `dibuang_prescreen`. Matikan dengan
  --tanpa-prescreen. Kunci opsional `frasa_abaikan` di profil berisi frasa yang
  dihapus dari judul sebelum dicocokkan ke kata peran dan judul sasaran (kata
  tolak tetap ke judul utuh), untuk nama institusi yang kebetulan memuat kata
  peran, contohnya "Multimedia Nusantara".

Kembar lintas portal:
  Hasil `search` dan `backlog` yang judul ternormalisasinya sama dengan entri
  state dari PORTAL LAIN, dan perusahaannya terbaca sama (kata pertama sama atau
  satu nama memuat yang lain, setelah PT, Tbk, dan tanda baca dibuang), membawa
  field `kembar_di_state` berisi kunci state kembarnya. Label saja, tidak ada yang
  dibuang. Jumlahnya di meta `berlabel_kembar_di_state`. Kembar yang sama-sama
  baru di run yang sama tidak terlihat di situ; `mark` (juga `--dry-run`)
  membandingkan semua file input satu sama lain dan melaporkannya sebagai
  kelompok kunci di field `kembar_di_input`.

Papan lowongan:
  Blok <script id="job-data"> di dashboard HANYA boleh ditulis oleh `board-merge`.
  Mengeditnya dengan tangan, dengan sed, atau dengan skrip lain dilarang, termasuk
  saat `board-merge` gagal. Pada 1 September 2026 blok itu ditulis tangan dan
  laporannya tetap mengaku memakai board-merge; ketahuannya cuma dari bentuk
  pembungkus blok. Tiap penulisan sekarang dicadangkan ke dashboard.backup-*.html,
  lalu dibaca ulang dari disk dan dicocokkan (jumlah dan kumpulan id). Kalau tidak
  cocok, papan dikembalikan ke isi semula dan perintah keluar dengan exit code
  bukan nol. Output sukses selalu memuat "verifikasi": "lolos"; kalau field itu
  tidak ada, papan tidak diperbarui. File input yang memuat satu saja id bukan
  `portal:id` ditolak utuh sebelum apa pun ditulis, juga di `--dry-run`.
  Sejak 12 Oktober 2026 tiap penulisan sah juga menyimpan salinan blok berikut
  sha256-nya ke `job-data.sah.json` (papan_sidik.py). Hook jaga-job-data.py
  memeriksa sidik itu sesudah tiap tool call dan mengembalikan blok yang diubah
  di luar alat ini. Membatalkan merge = `board-restore --dari [cadangan]`, BUKAN
  `cp`, sebab `cp` akan langsung dikembalikan pagar.

Status lowongan:
  new < ranked/disaring < dilamar/dilewati/kedaluwarsa. Alat hanya boleh MENAIKKAN
  status, tidak pernah menurunkan, sebab `dilamar` dan `dilewati` datang dari centang
  user di dashboard dan tidak ada salinannya di tempat lain. Status asing ikut kebal.
  Aturannya satu tempat saja, PERINGKAT_STATUS dan naikkan_status().
  `disaring` = ditolak agent di Gate 4 sebelum sempat diskor. `dilewati` = ditolak
  user di dashboard setelah diskor. Keduanya penolakan, tapi oleh pihak yang berbeda
  pada tahap yang berbeda, jadi jangan dicampur.

Rotasi state:
  seen-jobs.json tumbuh tanpa batas. `status --pangkas` memindahkan entri berstatus
  `disaring` dan `kedaluwarsa` yang `first_seen`-nya lebih tua dari --umur-arsip hari
  (bawaan 60) ke seen-jobs-arsip.json. Hanya dua status itu yang boleh pindah:
  `ranked` duduk di papan, `dilamar` dan `dilewati` adalah keputusan user yang tidak
  ada salinannya, dan `new` masih antre dinilai. Entri yang tanggal tutupnya
  belum lewat (Kalibrr) ikut ditahan. Apa pun yang sedang duduk di papan
  juga ditahan, dan karena penjagaan itu butuh daftar id papan, `--pangkas` MENOLAK
  jalan kalau papan tidak terbaca. Urutan penulisannya cadangan, arsip,
  state, lalu kedua file dibaca ulang dan jumlahnya dicocokkan. Konsekuensi yang
  diterima sadar: entri yang sudah diarsipkan berhenti memblokir hasil pencarian,
  jadi lowongan lebih tua dari ambang yang masih terpasang bisa muncul lagi sebagai
  baru. Lowongan seumur itu praktis selalu sudah dicabut.

Dedup:
  Yang dikunci dari hasil pencarian adalah lowongan yang SUDAH DINILAI, bukan yang
  PERNAH TERLIHAT. Status `new` cuma berarti "pernah muncul di hasil pencarian", dan
  itu bukan alasan memblokirnya selamanya. Sampai 1 September 2026 `split_new` cuma
  melihat keberadaan kunci, akibatnya 769 lowongan yang belum pernah dinilai terkubur
  permanen, semuanya masih dalam jendela 14 hari. Sekarang `search` melaporkan tiga
  angka terpisah, `baru`, `diulang`, dan `sudah_dinilai`, dan yang tampil adalah dua
  yang pertama. Yang sudah terlanjur terkubur dipulangkan lewat `backlog`.

Catatan penting:
  Akses otomatis ke halaman publik LinkedIn melanggar ToS mereka. Skrip ini untuk
  pemakaian pribadi dengan volume rendah. Endpoint Jobstreet dan Kalibrr tidak
  terdokumentasi resmi dan bisa berubah sewaktu-waktu, itulah gunanya `health`.
"""

import argparse
import collections
import html as htmllib
import json
import os
import random
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

# Sidik jari blok #job-data untuk hook `.claude/hooks/jaga-job-data.py`. Kalau
# modulnya tidak ada (salinan job_hunt.py di repo lain tanpa hook itu), papan
# tetap ditulis seperti biasa, cuma tanpa sidik. Hook-nya sendiri juga mati
# tanpa modul ini, jadi keduanya tidak pernah saling bertengkar.
try:
    import papan_sidik
except ImportError:
    papan_sidik = None

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
STATE_PATH = os.path.join(REPO, "data", "job-hunt", "seen-jobs.json")
PROFIL_PRESCREEN_PATH = os.path.join(REPO, "data", "job-hunt",
                                     "profil-prescreen.json")
UJI_EKOR_PATH = os.path.join(REPO, "data", "job-hunt", "uji-ekor.json")
ARSIP_PATH = os.path.join(REPO, "data", "job-hunt",
                          "seen-jobs-arsip.json")
TEMPLATE_BOARD_PATH = os.path.join(REPO, "templates-app",
                                   "dashboard.template.html")

BROWSER_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)


class PortalError(Exception):
    """Portal gagal merespons dengan benar."""


# --------------------------------------------------------------------------
# HTTP
# --------------------------------------------------------------------------

def fetch(url, headers=None, data=None, timeout=20, max_retries=4):
    """GET/POST dengan exponential backoff untuk 429 dan 5xx."""
    hdrs = {
        "User-Agent": BROWSER_UA,
        "Accept-Language": "id-ID,id;q=0.9,en;q=0.8",
    }
    if headers:
        hdrs.update(headers)
    body = data.encode("utf-8") if isinstance(data, str) else data

    delay = 0.6
    last = None
    for attempt in range(max_retries + 1):
        req = urllib.request.Request(url, data=body, headers=hdrs)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (429, 500, 502, 503, 504) and attempt < max_retries:
                time.sleep(delay + random.random() * 0.4)
                delay = min(delay * 2, 8)
                continue
            raise PortalError(f"HTTP {e.code} {e.reason}") from e
        except (urllib.error.URLError, TimeoutError) as e:
            last = e
            # Sertifikat yang gagal diverifikasi tidak sembuh kalau diulang, dan
            # sebabnya hampir selalu bundle CA Python lokal, bukan portal (BUG-004).
            if isinstance(getattr(e, "reason", None), ssl.SSLCertVerificationError):
                raise PortalError(
                    "verifikasi TLS lokal gagal, BUKAN portal rusak. Bundle CA "
                    f"Python ini ({sys.executable}) kemungkinan belum terpasang, "
                    f"coba /usr/bin/python3: {e.reason}") from e
            if attempt < max_retries:
                time.sleep(delay + random.random() * 0.4)
                delay = min(delay * 2, 8)
                continue
            raise PortalError(f"koneksi gagal: {e}") from e
    raise PortalError(f"gagal setelah {max_retries} percobaan: {last}")


def strip_html(raw):
    """Buang tag, pertahankan jeda baris dari <br>, </p>, </li>."""
    if not raw:
        return None
    txt = re.sub(r"<\s*br\s*/?>", "\n", raw, flags=re.I)
    txt = re.sub(r"</(p|li|ul|ol|div|h[1-6])>", "\n", txt, flags=re.I)
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = htmllib.unescape(txt)
    txt = re.sub(r"[ \t]+", " ", txt)
    txt = re.sub(r"\n\s*\n\s*\n+", "\n\n", txt)
    return txt.strip() or None


def norm_ws(text):
    """Rapikan spasi. Jobstreet memakai non-breaking space di label gaji
    ("Rp\\xa08.000.000"), yang bikin pencarian teks dan tampilan meleset."""
    if not text:
        return None
    return re.sub(r"\s+", " ", str(text).replace("\xa0", " ")).strip() or None


def label_of(value):
    """Ambil teks dari field yang bentuknya tidak konsisten antar endpoint.

    Jobstreet mengirim workTypes sebagai list string di REST tapi objek tunggal
    {"label": "Full time"} di GraphQL, dan label sendiri kadang dibungkus lagi
    jadi {"text": "..."}. Fungsi ini menelan semua bentuk itu supaya perubahan
    skema tidak bikin skrip meledak.
    """
    if value is None:
        return None
    if isinstance(value, str):
        return norm_ws(value)
    if isinstance(value, dict):
        for key in ("label", "text", "name", "displayText", "description"):
            if key in value:
                got = label_of(value[key])
                if got:
                    return got
        return None
    if isinstance(value, (list, tuple)):
        parts = [label_of(v) for v in value]
        return ", ".join(p for p in parts if p) or None
    return None


def iso_date(value):
    """Normalisasi berbagai bentuk tanggal ke YYYY-MM-DD. None kalau gagal."""
    if not value:
        return None
    s = str(value).strip()
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", s)
    if m:
        return m.group(0)
    return None


def days_ago(date_str):
    """Umur lowongan dalam HARI KALENDER menurut jam lokal. 0 = diposting hari ini,
    1 = kemarin, dan seterusnya. None kalau tanggal tidak terbaca.

    Dulu ini membandingkan datetime UTC, dan hasilnya meleset satu hari buat pembaca
    di WIB: lowongan yang diposting hari ini justru dihitung berumur -1, sehingga
    jendela "14 hari" diam-diam melar jadi 16 hari kalender. Perbandingan tanggal
    lokal ke tanggal lokal menghilangkan pergeseran itu.

    Nilai negatif tetap mungkin muncul (portal di zona waktu lebih awal bisa
    menandai lowongan dengan tanggal besok). Itu lowongan paling segar, jadi
    pemanggil harus memperlakukannya sebagai lolos, bukan dibuang.
    """
    d = iso_date(date_str)
    if not d:
        return None
    try:
        posted = datetime.strptime(d, "%Y-%m-%d").date()
    except ValueError:
        return None
    return (datetime.now().date() - posted).days


# --------------------------------------------------------------------------
# Portal: LinkedIn
# --------------------------------------------------------------------------

class LinkedIn:
    name = "linkedin"
    label = "LinkedIn"
    # 10 hasil per request, jadi 150 = 15 halaman. Tetap yang paling mahal per
    # hasil, tapi 50 terlalu dangkal: diukur 17 September 2026, 9 keyword inti
    # punya 1.308 lowongan di Jakarta dalam jendela 14 hari, dan plafon 50 cuma
    # menjangkau sekitar 34 persen. Request yang dihemat dari pembuangan query
    # "Tangerang" yang kembar dibelanjakan ke kedalaman ini.
    limit_bawaan = 150
    SEARCH = "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search"
    DETAIL = "https://www.linkedin.com/jobs-guest/jobs/api/jobPosting"
    # Query sentinel untuk health check. Kalau ini nol hasil, parser/endpoint bermasalah.
    SENTINEL = {"query": "manager", "location": "Jakarta, Indonesia"}
    HEADERS = {
        "User-Agent": "Mozilla/5.0 (compatible; recruiter-job-hunt/1.0)",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "X-Requested-With": "XMLHttpRequest",
    }

    def search(self, query, location, days, limit):
        loc = location or "Indonesia"
        out = []
        # True hanya kalau LinkedIn sendiri yang kehabisan hasil, bukan kalau
        # plafon kita yang memutus duluan.
        habis = False
        # 10 hasil per halaman, ambil halaman berikutnya sampai limit terpenuhi.
        # Batas halaman IKUT plafon (pembulatan ke atas), bukan angka mati. Sampai
        # 17 September 2026 angkanya `range(0, 10)`, jadi plafon di atas 100 diam
        # diam tertahan di 100 dan meta malah melaporkan `terpotong: false`.
        maks_halaman = -(-limit // 10)
        for page in range(maks_halaman):
            params = {"location": loc, "start": page * 10}
            if query:
                params["keywords"] = query
            if days and days > 0:
                # Jendela native LinkedIn berbasis DETIK, jadi jendelanya bergulir
                # per jam: r1209600 berarti "1209600 detik terakhir dihitung dari
                # menit ini", bukan "14 hari kalender". `apply_date_filter` memakai
                # HARI KALENDER termasuk hari ini. Akibatnya `total_tersedia` dan
                # `terpotong` dari LinkedIn tidak sebanding dengan portal lain,
                # sebab yang dihitung bukan rentang yang sama. Dibiarkan karena
                # aman: filter internal lebih ketat daripada jendela native ini,
                # jadi tidak ada hasil kedaluwarsa yang lolos ke papan.
                params["f_TPR"] = f"r{days * 86400}"
            url = f"{self.SEARCH}?{urllib.parse.urlencode(params)}"
            page_cards = self._parse_cards(fetch(url, headers=self.HEADERS))
            if not page_cards:
                habis = True  # halaman kosong, benar benar tidak ada sisa
                break
            out.extend(page_cards)
            if len(page_cards) < 10:
                habis = True  # halaman pendek, ini halaman terakhir yang dipunya
                break
            if len(out) >= limit:
                break
            time.sleep(0.8)  # jaga volume tetap rendah
        hasil = out[:limit]
        # Plafon ikut memotong, jadi yang kita pegang bukan lagi seluruh stok
        # portal. "habis" tidak boleh dipakai walau LinkedIn sempat menunjukkan
        # ujungnya, kalau tidak `terpotong` akan mengaku lengkap padahal bukan.
        if len(out) > limit:
            habis = False
        # Endpoint guest LinkedIn tidak pernah menyebut jumlah totalnya. Tapi kalau
        # dia yang kehabisan, yang sudah terkumpul ITULAH totalnya, dan itu angka
        # nyata. Kalau kita yang berhenti di plafon, tetap None supaya tidak ada
        # yang mengira angkanya berarti "cuma segini yang ada".
        return hasil, {
            "total_tersedia": len(out) if habis else None,
            "diambil": len(hasil),
            "sebab_berhenti": "habis" if habis else "plafon",
        }

    def _parse_cards(self, page_html):
        results = []
        for chunk in re.split(r'data-entity-urn="urn:li:jobPosting:', page_html)[1:]:
            m = re.match(r"^(\d+)", chunk)
            if not m:
                continue
            job_id = m.group(1)

            title = None
            t = re.search(r'class="base-search-card__title"[^>]*>([\s\S]*?)</h3>', chunk, re.I)
            if t:
                title = strip_html(t.group(1))
            if not title:
                continue

            company = None
            company_url = None
            sub = re.search(r'class="base-search-card__subtitle"[^>]*>([\s\S]*?)</h4>', chunk, re.I)
            if sub:
                a = re.search(r'href="([^"]+)"', sub.group(1))
                if a:
                    company_url = htmllib.unescape(a.group(1)).split("?")[0]
                company = strip_html(sub.group(1))

            loc_m = re.search(r'class="job-search-card__location"[^>]*>([\s\S]*?)</span>', chunk, re.I)
            dt_m = re.search(r'listdate[^"]*"[^>]*datetime="([^"]+)"', chunk, re.I)
            link = re.search(r'class="base-card__full-link[^"]*"[^>]*href="([^"]+)"', chunk, re.I)
            url = htmllib.unescape(link.group(1)).split("?")[0] if link else \
                f"https://www.linkedin.com/jobs/view/{job_id}"

            results.append({
                "portal": self.name,
                "id": job_id,
                "title": title,
                "company": company,
                "company_url": company_url,
                "location": strip_html(loc_m.group(1)) if loc_m else None,
                "posted": iso_date(dt_m.group(1)) if dt_m else None,
                "salary": None,
                "work_arrangement": None,
                "teaser": None,
                "url": url,
            })
        return results

    def detail(self, job_id):
        job_id = str(job_id)
        if "/" in job_id:
            m = re.search(r"(\d{6,})", job_id)
            job_id = m.group(1) if m else job_id
        page = fetch(f"{self.DETAIL}/{job_id}", headers=self.HEADERS)

        desc = None
        d = re.search(r'class="show-more-less-html__markup[^"]*"[^>]*>([\s\S]*?)</div>', page, re.I)
        if not d:
            d = re.search(r'class="description__text[^"]*"[^>]*>([\s\S]*?)</section>', page, re.I)
        if d:
            desc = strip_html(d.group(1))

        criteria = {}
        for c in re.finditer(
            r'class="description__job-criteria-subheader"[^>]*>([\s\S]*?)</h3>'
            r'[\s\S]*?class="description__job-criteria-text[^"]*"[^>]*>([\s\S]*?)</span>',
            page, re.I,
        ):
            criteria[(strip_html(c.group(1)) or "").lower()] = strip_html(c.group(2))

        # Banner "no longer accepting applications" hanya dicari di area top card,
        # karena teks itu sering dikutip di dalam deskripsi lowongan.
        cut = re.search(r'class="(?:show-more-less-html__markup|description__text)', page, re.I)
        topcard = page[: cut.start()] if cut else page
        closed = re.search(r"closed-job__flavor|no longer accepting applications", topcard, re.I)

        title = re.search(
            r'class="(?:top-card-layout__title|topcard__title)[^"]*"[^>]*>([\s\S]*?)</h[12]>', page, re.I)
        org = re.search(r'class="topcard__org-name-link[^"]*"[^>]*>([\s\S]*?)</a>', page, re.I)

        return {
            "portal": self.name,
            "id": job_id,
            "title": strip_html(title.group(1)) if title else None,
            "company": strip_html(org.group(1)) if org else None,
            "url": f"https://www.linkedin.com/jobs/view/{job_id}",
            "description": desc,
            "seniority": criteria.get("seniority level"),
            "employment_type": criteria.get("employment type"),
            "job_function": criteria.get("job function"),
            "industries": criteria.get("industries"),
            # False = banner tutup terlihat. True = banner tidak ditemukan, yang
            # bukan bukti lowongan masih buka (markup bisa berubah).
            "is_active": not bool(closed),
        }


# --------------------------------------------------------------------------
# Portal: Jobstreet (SEEK)
# --------------------------------------------------------------------------

class Jobstreet:
    name = "jobstreet"
    label = "Jobstreet"
    # 30 hasil per request, jadi 120 = 4 halaman. Portal termurah per hasil dan
    # yang paling sering punya 150 sampai 600 hasil untuk satu keyword dalam 14
    # hari, jadi plafonnya paling tinggi.
    limit_bawaan = 120
    # Hasil uji ekor portal ini TIDAK disimpan di kelas, sebab angkanya milik
    # profil repo yang mengukurnya, sedangkan kelas ini dipakai lebih dari satu
    # repo. Tempatnya uji-ekor.json, lihat muat_uji_ekor().
    #
    # BUG-005 (14 Desember 2026): host Asia (id/sg/my.jobstreet.com, hk.jobsdb.com)
    # menolak urllib dengan HTTP 403 Cloudflare pada /api/jobsearch/v5/search,
    # sementara host terpadu SEEK (au.seek.com) menerima siteKey=ID-Main dan
    # locale=id-ID dengan katalog Indonesia yang identik lewat urllib biasa.
    # URL kartu dan GraphQL detail tetap di id.jobstreet.com.
    SEARCH = "https://au.seek.com/api/jobsearch/v5/search"
    GRAPHQL = "https://id.jobstreet.com/graphql"
    SENTINEL = {"query": "manager", "location": "Jakarta"}

    def search(self, query, location, days, limit):
        # SENGAJA tanpa sortmode, artinya urut RELEVANSI (default Jobstreet).
        #
        # Dulu di sini ada sortmode=ListedDate, dan itu keliru. `dateRange` sudah
        # mengurus rentang waktunya, jadi menyortir ulang per tanggal cuma bikin
        # kita mengambil "N paling baru" dan bukan "N paling relevan". Satu keyword
        # bisa punya 150 sampai 600 hasil dalam 14 hari, jadi bedanya besar.
        # Diukur 31 Agustus 2026 untuk keyword "creative lead": dengan relevansi,
        # Content Creator Lead ada di posisi 1 dan Social Media & Creative Content
        # Manager di posisi 5. Dengan ListedDate keduanya jatuh ke 31 dan 59, dan
        # lima teratas berubah jadi iklan massal yang tidak relevan.
        params = {
            "siteKey": "ID-Main",
            "sourcesystem": "houston",
            "locale": "id-ID",
            "pageSize": 30,
        }
        if query:
            params["keywords"] = query
        if location:
            params["where"] = location
        if days and days > 0:
            params["dateRange"] = days

        out = []
        total_tersedia = None
        # Jobstreet membatasi pageSize, jadi ambil halaman berikutnya sampai limit
        # terpenuhi. Sebelumnya hanya halaman 1 yang diambil, sehingga --limit di
        # atas 30 diam-diam tidak berpengaruh. Batas halaman 8 (240 hasil) supaya
        # plafon 120 benar-benar bisa dicapai, dan --limit manual yang lebih besar
        # masih terlayani.
        for page in range(1, 9):
            params["page"] = page
            raw = fetch(f"{self.SEARCH}?{urllib.parse.urlencode(params)}",
                        headers={"Accept": "application/json"})
            try:
                payload = json.loads(raw)
            except json.JSONDecodeError as e:
                raise PortalError(f"respons bukan JSON: {e}") from e
            if total_tersedia is None:
                total_tersedia = self._total_tersedia(payload)
            rows = payload.get("data", []) or []
            if not rows:
                break
            out.extend(self._parse(rows))
            if len(out) >= limit:
                break
            time.sleep(0.6)
        hasil = out[:limit]
        return hasil, {"total_tersedia": total_tersedia, "diambil": len(hasil)}

    @staticmethod
    def _total_tersedia(payload):
        """Jumlah SELURUH hasil yang punya Jobstreet untuk query ini, bukan yang
        kita ambil. Inilah yang membuat pemotongan kelihatan.

        Nama fieldnya tidak dijamin stabil antar versi API, jadi tiga kandidat
        dicoba berurutan. Kalau ketiganya kosong, kembalikan None dan biarkan
        pemanggil bilang "tidak tahu". Menebak angka di sini akan menghasilkan
        laporan cakupan yang terdengar pasti padahal karangan.
        """
        kandidat = [payload.get("totalCount")]
        ringkas = payload.get("summary")
        if isinstance(ringkas, dict):
            kandidat.append(ringkas.get("totalCount"))
        kandidat.append(payload.get("totalJobCount"))
        for n in kandidat:
            if isinstance(n, int) and not isinstance(n, bool):
                return n
            if isinstance(n, float):
                return int(n)
        return None

    def _parse(self, rows):
        out = []
        for j in rows:
            locs = j.get("locations") or []
            # workArrangements = {"data":[...],"displayText":"Hybrid"}, workTypes = ["Full time"].
            # Bentuknya beda antara REST dan GraphQL, jadi keduanya lewat label_of.
            arrangement = " · ".join(x for x in (
                label_of(j.get("workTypes")), label_of(j.get("workArrangements"))) if x) or None
            out.append({
                "portal": self.name,
                "id": str(j.get("id")),
                "title": j.get("title"),
                "company": j.get("companyName") or label_of(j.get("advertiser")),
                "company_url": None,
                "location": label_of(locs[0]) if locs else None,
                "posted": iso_date(j.get("listingDate")),
                "salary": norm_ws(j.get("salaryLabel")),
                "work_arrangement": arrangement,
                "teaser": norm_ws(j.get("teaser")),
                "url": f"https://id.jobstreet.com/id/job/{j.get('id')}",
            })
        return out

    def detail(self, job_id):
        body = json.dumps({
            "operationName": "jobDetails",
            "variables": {
                "jobId": str(job_id),
                "jobDetailsViewedCorrelationId": "job-hunt",
                "sessionId": "job-hunt",
                "zone": "asia-4",
                "locale": "id-ID",
                "languageCode": "id",
                "countryCode": "ID",
                "timezone": "Asia/Jakarta",
            },
            "query": """query jobDetails($jobId: ID!) {
              jobDetails(id: $jobId) {
                job {
                  title
                  content(platform: WEB)
                  listedAt { dateTimeUtc }
                  salary { label }
                  workTypes { label }
                  location { label }
                  advertiser { name }
                }
              }
            }""",
        })
        raw = fetch(self.GRAPHQL, headers={"Content-Type": "application/json",
                                          "Accept": "application/json"}, data=body)
        payload = json.loads(raw)
        job = (((payload.get("data") or {}).get("jobDetails") or {}).get("job")) or {}
        if not job:
            raise PortalError("jobDetails kosong, id salah atau lowongan sudah dicabut")
        listed = job.get("listedAt") or {}
        return {
            "portal": self.name,
            "id": str(job_id),
            "title": job.get("title"),
            "company": label_of(job.get("advertiser")),
            "url": f"https://id.jobstreet.com/id/job/{job_id}",
            "description": strip_html(job.get("content")),
            "location": label_of(job.get("location")),
            "salary": label_of(job.get("salary")),
            "employment_type": label_of(job.get("workTypes")),
            "posted": iso_date(listed.get("dateTimeUtc")),
            "is_active": True,  # GraphQL menolak id yang sudah dicabut
        }


# --------------------------------------------------------------------------
# Portal: Kalibrr
# --------------------------------------------------------------------------

class Kalibrr:
    """Portal SAPU BERSIH. Tidak ada pencarian kata kunci sama sekali.

    Temuan uji 12 Oktober 2026 yang membentuk kelas ini:
      - Pencarian kata (`text=`) cocok ke kata mana saja DAN ke isi deskripsi.
        "producer" memunculkan Product Manager, "head of creative" 505 hasil yang
        kebanyakan IT, tanda kutip tidak membantu. Keyword tidak berguna di sini.
      - Filter kota (`city=`) diabaikan server: Jakarta dan Tangerang memberi
        himpunan yang sama persis. `country=Indonesia` berfungsi, tanpa itu ikut
        lowongan Filipina. Jadi penyaringan area WAJIB di sisi klien.
      - Seluruh katalog Indonesia kecil: 1.364 lowongan aktif, sekitar 28
        request pada 50 per halaman. Menyapu semuanya lebih murah dan lebih
        lengkap daripada menebak keyword.
      - Nilai tambahnya nyata: lowongan Kompas Gramedia dan Tribun Network
        (Creative Producer, Video Grapher, Content Producer) banyak yang cuma
        dipasang di sini.
      - Banyak lowongan tayang Juli sampai Agustus tapi masih dibuka sampai
        November. Karena itu tiap hasil membawa `closes`, dan apply_date_filter
        meloloskannya selama tanggal tutupnya belum lewat.

    `sapu_bersih` dibaca cmd_search: portal ini dilewati pada `search -q X`
    dengan --portal all, dan peringatan "lebih dari separuh hasil di luar
    area" tidak berlaku untuknya, sebab sapuan nasional memang sengaja.
    `KUNCI_JUDUL_SASARAN` menunjuk daftar kata di profil-prescreen.json yang
    menyaring judul sebelum prescreen. Daftarnya milik profil repo, bukan
    milik kelas ini, supaya kode tetap identik antar repo.
    """
    name = "kalibrr"
    label = "Kalibrr"
    sapu_bersih = True
    KUNCI_JUDUL_SASARAN = "kalibrr_judul_sasaran"
    # Cukup untuk seluruh katalog (1.364 per 12 Oktober 2026). Kalau katalog
    # tumbuh melewati angka ini, meta tetap melapor `terpotong`.
    # Dinaikkan dari 2000 ke 4000 pada 18 November 2026 (BUG-003): katalog
    # sudah 2.110 per 17 November 2026. Sapuan tetap berhenti sendiri begitu
    # offset melewati `count` dari server, jadi plafon ini cuma pagar atas.
    limit_bawaan = 4000
    PER_HALAMAN = 50   # di atas 50 server tetap membalas maksimal 50
    MAKS_HALAMAN = 80  # batas aman, 80 x 50 = 4000
    SEARCH = "https://www.kalibrr.id/kjs/job_board/search"
    # Halaman publik lowongan. Tidak ada endpoint JSON untuk detail
    # (/kjs/job_board/jobs/{id} membalas 404), jadi detail dibaca dari
    # <script id="__NEXT_DATA__"> di halaman ini.
    HALAMAN = "https://www.kalibrr.id/id-ID/c/{code}/jobs/{id}/{slug}"
    SENTINEL = {"query": None, "location": "Indonesia"}
    # Field mentah yang wajib ada. Kalau salah satunya hilang dari seluruh
    # halaman, judul, saringan area, atau aturan umur diam-diam berhenti bekerja.
    FIELD_KUNCI = ("name", "google_location", "activation_date", "application_end_date")

    def __init__(self):
        # Sapuan disimpan per proses. Dipanggil berapa kali pun di proses yang
        # sama, katalog cuma disapu sekali.
        self._sapuan = {}

    def search(self, query, location, days, limit):
        # `query` dan `days` sengaja diabaikan. Kata kunci tidak berguna di
        # portal ini, dan umur disaring apply_date_filter memakai `closes`.
        negara = location or "Indonesia"
        simpan = self._sapuan.get(negara)
        if simpan and (simpan["habis"] or simpan["batas"] >= limit):
            hasil = simpan["rows"][:limit]
            habis = simpan["habis"] and len(simpan["rows"]) <= limit
            return hasil, {"total_tersedia": simpan["total"], "diambil": len(hasil),
                           "sebab_berhenti": "habis" if habis else "plafon",
                           "permintaan": 0}

        out, ids, total, habis, permintaan = [], set(), None, False, 0
        maks_halaman = min(self.MAKS_HALAMAN, -(-limit // self.PER_HALAMAN))
        for page in range(maks_halaman):
            payload = self._halaman(negara, page * self.PER_HALAMAN, self.PER_HALAMAN)
            permintaan += 1
            if total is None:
                n = payload.get("count")
                total = n if isinstance(n, int) and not isinstance(n, bool) else None
            rows = payload.get("jobs") or []
            if not rows:
                habis = True
                break
            for j in rows:
                # Katalog bisa bergeser selama paging (lowongan baru tayang di
                # depan), jadi id yang sama bisa muncul di dua halaman.
                jid = str(j.get("id"))
                if jid in ids:
                    continue
                ids.add(jid)
                out.append(self._parse(j))
            if len(rows) < self.PER_HALAMAN:
                habis = True
                break
            if total is not None and (page + 1) * self.PER_HALAMAN >= total:
                habis = True  # offset sudah melewati jumlah yang diakui server
                break
            if len(out) >= limit:
                break
            time.sleep(0.6)
        if len(out) > limit:
            habis = False
        self._sapuan[negara] = {"rows": out, "total": total, "habis": habis,
                                "batas": limit}
        hasil = out[:limit]
        return hasil, {"total_tersedia": total, "diambil": len(hasil),
                       "sebab_berhenti": "habis" if habis else "plafon",
                       "permintaan": permintaan}

    def _halaman(self, negara, offset, limit):
        params = {"limit": limit, "offset": offset, "country": negara,
                  "sort_field": "activation_date", "sort_direction": "desc"}
        raw = fetch(f"{self.SEARCH}?{urllib.parse.urlencode(params)}",
                    headers={"Accept": "application/json"})
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError as e:
            raise PortalError(f"respons bukan JSON: {e}") from e
        if not isinstance(payload, dict):
            raise PortalError("respons JSON bukan objek")
        return payload

    def cek_sehat(self):
        """(hasil_terurai, catatan). Satu halaman, lalu periksa field mentah.

        Pemeriksaan umum di cmd_health cuma melihat hasil yang sudah diurai, dan
        pengurai yang menelan field hilang jadi None akan tetap tampak sehat.
        Di sini yang diperiksa bentuk mentahnya."""
        payload = self._halaman("Indonesia", 0, self.PER_HALAMAN)
        rows = payload.get("jobs") or []
        catatan = []
        if not isinstance(payload.get("count"), int):
            catatan.append("field count hilang, total katalog tidak diketahui")
        for f in self.FIELD_KUNCI:
            if rows and not any(j.get(f) for j in rows if isinstance(j, dict)):
                catatan.append(f"field {f} kosong atau hilang di semua hasil")
        if rows and not any(self._parse(j).get("location") for j in rows):
            catatan.append("lokasi (city, region) tidak terbaca, saringan area tidak bekerja")
        return [self._parse(j) for j in rows[:5]], catatan

    @staticmethod
    def _ambil(j, *nama):
        """Search memakai snake_case, __NEXT_DATA__ memakai camelCase."""
        for n in nama:
            if isinstance(j, dict) and j.get(n) is not None:
                return j[n]
        return None

    def _lokasi(self, j):
        gl = self._ambil(j, "google_location", "googleLocation") or {}
        ac = self._ambil(gl, "address_components", "addressComponents") or {}
        bagian = [norm_ws(ac.get("city")), norm_ws(ac.get("region"))]
        return ", ".join(b for b in bagian if b) or None

    def _gaji(self, j):
        """Label gaji, HANYA kalau perusahaan memilih menampilkannya.

        69 dari 1.364 lowongan (12 Oktober 2026) membawa angka gaji dengan
        salary_shown false. Angka itu tidak tampil di halaman Kalibrr, jadi
        tidak bisa diperiksa user, dan sengaja tidak dibawa ke kartu."""
        if self._ambil(j, "salary_shown", "salaryShown") is not True:
            return None
        bawah = self._ambil(j, "base_salary", "baseSalary")
        atas = self._ambil(j, "maximum_salary", "maximumSalary")

        def angka(v):
            return isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0

        mata = self._ambil(j, "salary_currency", "salaryCurrency") or "IDR"

        def rp(v):
            teks = f"{int(v):,}".replace(",", ".")
            return f"Rp{teks}" if mata == "IDR" else f"{mata} {teks}"

        if angka(bawah) and angka(atas):
            label = rp(atas) if bawah == atas else f"{rp(bawah)} - {rp(atas)}"
        elif angka(atas):
            label = f"maks {rp(atas)}"
        elif angka(bawah):
            label = rp(bawah)
        else:
            return None
        per = {"month": "per bulan", "day": "per hari", "hour": "per jam",
               "year": "per tahun", "week": "per minggu"}.get(
                   self._ambil(j, "salary_interval", "salaryInterval"))
        return f"{label} {per}" if per else label

    def _pengaturan(self, j):
        bagian = [norm_ws(self._ambil(j, "tenure"))]
        if self._ambil(j, "is_hybrid", "isHybrid") is True:
            bagian.append("Hybrid")
        if self._ambil(j, "is_work_from_home", "isWorkFromHome") is True:
            bagian.append("Remote")
        return " · ".join(b for b in bagian if b) or None

    @staticmethod
    def _cuplikan(desc, maks=220):
        """Awal deskripsi sebagai cuplikan. Deskripsi Kalibrr ikut di hasil
        search dan biasanya langsung dibuka dengan isi pekerjaan, jadi ini
        bahan skor sementara tingkat satu yang sah."""
        teks = norm_ws(strip_html(desc))
        if not teks or len(teks) <= maks:
            return teks
        potong = teks[:maks].rsplit(" ", 1)[0]
        return potong.rstrip(" ,.;:") + "..."

    def _url(self, jid, code, slug):
        if not (jid and code and slug):
            return f"https://www.kalibrr.id/id-ID/c/job/jobs/{jid}/job"
        return self.HALAMAN.format(code=urllib.parse.quote(str(code)), id=jid,
                                   slug=urllib.parse.quote(str(slug)))

    def _parse(self, j):
        perusahaan = j.get("company") or {}
        jid = str(j.get("id"))
        return {
            "portal": self.name,
            "id": jid,
            "title": norm_ws(j.get("name")),
            "company": norm_ws(j.get("company_name")) or label_of(perusahaan.get("name")),
            "company_url": None,
            "location": self._lokasi(j),
            "posted": iso_date(j.get("activation_date")),
            # Tanggal tutup lamaran. apply_date_filter, backlog, dan pangkas
            # memakai ini, bukan umur tayang. Dibaca sebagai tanggal UTC apa
            # adanya: Kalibrr menyimpan "tutup 18 Desember" sebagai
            # 2026-12-18T17:00:00Z, yaitu tengah malam WIB menjelang 19 Desember.
            "closes": iso_date(j.get("application_end_date")),
            "salary": self._gaji(j),
            "work_arrangement": self._pengaturan(j),
            "teaser": self._cuplikan(j.get("description")),
            "url": self._url(jid, perusahaan.get("code"), j.get("slug")),
        }

    def detail(self, job_id):
        m = re.search(r"(\d+)", str(job_id))
        if not m:
            raise PortalError(f"id Kalibrr tidak terbaca: {job_id}")
        jid = m.group(1)
        # Kode perusahaan dan slug tidak dipegang di sini, dan server Kalibrr
        # mengalihkan ke alamat kanonis selama id-nya benar (diuji 12 Oktober
        # 2026). id yang tidak ada dibalas 404.
        page = fetch(self.HALAMAN.format(code="job", id=jid, slug="job"),
                     headers={"Accept": "text/html"})
        nd = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', page, re.S)
        if not nd:
            raise PortalError("__NEXT_DATA__ tidak ketemu, markup Kalibrr kemungkinan berubah")
        try:
            props = (json.loads(nd.group(1)).get("props") or {}).get("pageProps") or {}
        except (json.JSONDecodeError, AttributeError) as e:
            raise PortalError(f"__NEXT_DATA__ bukan JSON yang dikenal: {e}") from e
        job = props.get("job") or {}
        if not job:
            raise PortalError("pageProps.job kosong, id salah atau lowongan sudah dicabut")
        perusahaan = job.get("company") or {}
        desc = job.get("description") or ""
        kual = job.get("qualifications") or ""
        gabung = desc + ("<br><br>Kualifikasi:<br>" + kual if kual else "")
        return {
            "portal": self.name,
            "id": jid,
            "title": norm_ws(job.get("name")),
            "company": label_of(perusahaan.get("name")),
            "url": self._url(jid, perusahaan.get("code"), job.get("slug")),
            "description": strip_html(gabung),
            "location": self._lokasi(job),
            "salary": self._gaji(job),
            "employment_type": norm_ws(job.get("tenure")),
            "posted": iso_date(job.get("activationDate")),
            "closes": iso_date(job.get("applicationEndDate")),
            # isExpired dari halaman itu sendiri, bukan tebakan dari tanggal.
            "is_active": props.get("isExpired") is not True,
        }


PORTALS = {p.name: p() for p in (LinkedIn, Jobstreet, Kalibrr)}

# --------------------------------------------------------------------------
# Area pencarian
# --------------------------------------------------------------------------
# Tiap portal mengenali nama tempat yang berbeda, jadi satu area = beberapa query.
# Temuan dari pengujian langsung (31 Agustus 2026):
#   - LinkedIn TIDAK mengenali "Jabodetabek". Filternya diabaikan diam-diam dan
#     yang keluar lowongan Amerika Serikat. Karena itu preset hanya memakai nama
#     yang terbukti dikenali, dan hasilnya TETAP disaring ulang di sisi klien.
#   - Jobstreet lemah di "Tangerang Selatan" (hasilnya balik ke Jakarta) tapi
#     akurat di "Banten". "BSD" dan "Bintaro" mengembalikan nol di semua portal,
#     itu bukan nama tempat yang dikenali portal mana pun.
#   - Dealls TIDAK punya filter lokasi sama sekali (portal ini sudah
#     dinonaktifkan). Param city/location/cityId diterima server lalu diabaikan.
#     Satu-satunya cara: saring di sisi klien.

AREAS = {
    "jakarta-tangsel": {
        "label": "Jakarta, Tangerang Selatan, Tangerang",
        "query": {
            "linkedin": ["Jakarta, Indonesia",
                         "Tangerang Selatan, Banten, Indonesia"],
            "jobstreet": ["Jakarta", "Banten"],
            "kalibrr": ["Indonesia"],
        },
        "izinkan": ["jakarta", "jkt", "dki", "tangerang", "tangsel", "bsd", "bintaro",
                    "serpong", "alam sutera", "pamulang", "ciputat", "bumi serpong",
                    "gading serpong", "banten", "cengkareng", "kebayoran", "kemayoran",
                    "senayan", "sudirman", "kuningan", "menteng", "cilandak",
                    "penjaringan", "pasarrebo", "tanah abang"],
        "tolak": ["serang", "cilegon", "pandeglang", "lebak", "merak", "anyer"],
    },
    "jabodetabek": {
        "label": "Jabodetabek (Jakarta, Bogor, Depok, Tangerang, Bekasi)",
        "query": {
            "linkedin": ["Jakarta, Indonesia",
                         "Tangerang Selatan, Banten, Indonesia",
                         "Bekasi, West Java, Indonesia"],
            "jobstreet": ["Jakarta", "Banten", "Jawa Barat"],
            "kalibrr": ["Indonesia"],
        },
        "izinkan": ["jakarta", "jkt", "dki", "tangerang", "tangsel", "bsd", "bintaro",
                    "serpong", "alam sutera", "pamulang", "ciputat", "gading serpong",
                    "bogor", "depok", "bekasi", "cikarang", "cibubur", "sentul",
                    "karawang", "jabodetabek", "banten"],
        "tolak": ["serang", "cilegon", "pandeglang", "lebak", "merak", "anyer",
                  "bandung", "cirebon", "tasikmalaya", "garut", "sukabumi", "purwakarta"],
    },
    "bandung": {
        "label": "Bandung Raya (Bandung, Cimahi)",
        "query": {
            "linkedin": ["Bandung, West Java, Indonesia"],
            "jobstreet": ["Bandung"],
            "kalibrr": ["Indonesia"],
        },
        "izinkan": ["bandung", "cimahi", "lembang", "jatinangor", "sumedang",
                    "padalarang", "soreang", "cileunyi"],
        "tolak": ["jakarta", "surabaya", "bekasi", "cikarang", "bogor", "cirebon"],
    },
    "surabaya": {
        "label": "Surabaya Raya (Surabaya, Sidoarjo, Gresik)",
        "query": {
            "linkedin": ["Surabaya, East Java, Indonesia"],
            "jobstreet": ["Surabaya"],
            "kalibrr": ["Indonesia"],
        },
        "izinkan": ["surabaya", "sidoarjo", "gresik", "waru", "rungkut"],
        "tolak": ["malang", "kediri", "jember", "banyuwangi", "madiun", "jakarta"],
    },
    "yogyakarta": {
        "label": "Yogyakarta (Kota Yogyakarta, Sleman, Bantul)",
        "query": {
            "linkedin": ["Yogyakarta, Indonesia"],
            "jobstreet": ["Yogyakarta"],
            "kalibrr": ["Indonesia"],
        },
        "izinkan": ["yogyakarta", "jogja", "diy", "sleman", "bantul", "kulon progo", "gunungkidul"],
        "tolak": ["semarang", "solo", "surakarta", "jakarta", "surabaya"],
    },
    "semarang": {
        "label": "Semarang Raya (Semarang, Ungaran, Kendal)",
        "query": {
            "linkedin": ["Semarang, Central Java, Indonesia"],
            "jobstreet": ["Semarang"],
            "kalibrr": ["Indonesia"],
        },
        "izinkan": ["semarang", "ungaran", "kendal", "salatiga", "demak"],
        "tolak": ["yogyakarta", "solo", "surakarta", "tegal", "purwokerto", "jakarta"],
    },
    "bali": {
        "label": "Bali (Denpasar, Badung, Gianyar)",
        "query": {
            "linkedin": ["Bali, Indonesia"],
            "jobstreet": ["Bali"],
            "kalibrr": ["Indonesia"],
        },
        "izinkan": ["bali", "denpasar", "badung", "kuta", "seminyak", "canggu",
                    "ubud", "gianyar", "sanur", "nusa dua", "jimbaran", "tabanan"],
        "tolak": ["lombok", "mataram", "jakarta", "surabaya"],
    },
    "medan": {
        "label": "Medan Raya (Medan, Deli Serdang, Binjai)",
        "query": {
            "linkedin": ["Medan, North Sumatra, Indonesia"],
            "jobstreet": ["Medan"],
            "kalibrr": ["Indonesia"],
        },
        "izinkan": ["medan", "deli serdang", "binjai", "lubuk pakam", "sumatera utara", "north sumatra"],
        "tolak": ["pekanbaru", "padang", "palembang", "batam", "jakarta"],
    },
    "makassar": {
        "label": "Makassar Raya (Makassar, Gowa, Maros)",
        "query": {
            "linkedin": ["Makassar, South Sulawesi, Indonesia"],
            "jobstreet": ["Makassar"],
            "kalibrr": ["Indonesia"],
        },
        "izinkan": ["makassar", "gowa", "maros", "sulawesi selatan", "south sulawesi"],
        "tolak": ["manado", "kendari", "palu", "jakarta", "surabaya"],
    },
    "indonesia-remote": {
        "label": "Seluruh Indonesia (khusus Remote / WFH)",
        "query": {
            "linkedin": ["Indonesia"],
            "jobstreet": ["Indonesia"],
            "kalibrr": ["Indonesia"],
        },
        "izinkan": ["indonesia", "remote", "work from home", "wfh"],
        "tolak": [],
        "semua_indonesia": True,
    },
    "indonesia-all": {
        "label": "Seluruh Indonesia (terbuka semua kota / relokasi)",
        "query": {
            "linkedin": ["Indonesia"],
            "jobstreet": ["Indonesia"],
            "kalibrr": ["Indonesia"],
        },
        "izinkan": ["indonesia"],
        "tolak": [],
        "semua_indonesia": True,
    },
}
AREA_DEFAULT = "jakarta-tangsel"


def muat_area_profil(path=PROFIL_PRESCREEN_PATH):
    """Baca `area_default` dan `area_custom` opsional dari profil-prescreen.json.

    Kalau profil memuat `area_custom` yang sah (punya query, izinkan, tolak),
    daftarkan sebagai preset `"custom"` di AREAS. Kembalikan nama area default
    aktif (tetap jatuh ke AREA_DEFAULT kalau tidak diatur atau tidak dikenal).
    """
    if not os.path.exists(path):
        return AREA_DEFAULT
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return AREA_DEFAULT
    if not isinstance(data, dict):
        return AREA_DEFAULT

    custom = data.get("area_custom")
    if isinstance(custom, dict):
        q = custom.get("query")
        iz = custom.get("izinkan")
        tl = custom.get("tolak", [])
        if isinstance(q, dict) and isinstance(iz, list) and iz and isinstance(tl, list):
            q_bersih = {}
            for portal_k in ("linkedin", "jobstreet", "kalibrr"):
                val = q.get(portal_k)
                if isinstance(val, list) and val and all(isinstance(x, str) for x in val):
                    q_bersih[portal_k] = val
            if q_bersih:
                q_bersih.setdefault("kalibrr", ["Indonesia"])
                AREAS["custom"] = {
                    "label": str(custom.get("label") or "Area Custom"),
                    "query": q_bersih,
                    "izinkan": [str(x).lower() for x in iz],
                    "tolak": [str(x).lower() for x in tl],
                    "semua_indonesia": bool(custom.get("semua_indonesia", False)),
                }

    dipilih = data.get("area_default")
    if isinstance(dipilih, str) and dipilih in AREAS:
        return dipilih
    return AREA_DEFAULT


AREA_DEFAULT = muat_area_profil()


# --------------------------------------------------------------------------
# Prescreen judul
# --------------------------------------------------------------------------
# Setelah plafon dinaikkan, satu keyword bisa mengembalikan ~120 hasil dan bukan
# 50. Kalau agent harus membaca semuanya, satu run membengkak jadi puluhan ribu
# token untuk membuang judul yang jelas tidak relevan. Jadi ALAT yang menyaring.
#
# Disengaja hanya menyentuh JUDUL, bukan deskripsi. Judul murah, tersedia untuk
# semua portal, dan cukup untuk memisahkan "Sales Executive" dari "Content Lead".
# Penyaringan yang butuh nuansa (level, jenis perusahaan, Talent Pool) tetap
# tugas agent lewat rubrik, bukan tugas daftar kata di sini.
#
# Yang gugur TIDAK dibuang diam-diam, semuanya keluar di `dibuang_prescreen`
# supaya penyaringan yang keliru bisa langsung ketahuan dan diperbaiki.

# Daftar kata milik sebuah profil TIDAK BOLEH tinggal di dalam kode. Kode ini
# dipakai lebih dari satu repo, dan profil repo lain tidak boleh diam-diam
# mewarisi daftar milik repo ini. Karena itu dua cadangan di bawah sengaja
# KOSONG sejak 19 September 2026. Sampai hari itu keduanya berisi profil satu
# repo, dan yang menahan isinya dari repo lain cuma satu `if` di gerbang
# PROFIL_PRESCREEN_HILANG.
#
# Cadangan kosong berarti tanpa profil yang sah, TIDAK ADA judul yang lolos
# prescreen. Itu disengaja dan tidak pernah terjadi diam-diam: `search`
# berhenti di gerbang sebelum sampai ke prescreen, dan `sumber` berbunyi
# `bawaan (kosong...)`, bukan menyamar jadi daftar yang bekerja. Daftar kata
# tiap repo tempatnya di profil-prescreen.json repo itu sendiri.
KATA_ROLE_BAWAAN = []

# Dicocokkan dengan BATAS KATA, bukan potongan, dan bekerja sebagai TAMBAHAN
# atas KATA_ROLE di atas: judul lolos kalau kena salah satu dari dua daftar.
# Lahir 18 September 2026 untuk singkatan yang mustahil dicocokkan sebagai
# potongan. "pr" sebagai potongan akan meloloskan "Project Manager", "Property
# Manager", dan "Sprint Review", sementara sebagai kata utuh dia persis menangkap
# "Senior PR Manager SEA" dan "PR Specialist", dua judul yang selama ini gugur di
# ALAT sebelum agent sempat menilai. Cadangannya sengaja KOSONG, sama seperti
# KATA_TOLAK_UTUH_BAWAAN: profil repo lain tidak boleh diam-diam mewarisi
# singkatan milik repo ini.
KATA_ROLE_UTUH_BAWAAN = []

# Menang atas KATA_ROLE. "Live Streaming Host Creative" harus gugur meski
# mengandung "creative".
# Empat daftar di blok ini adalah CADANGAN, dipakai hanya kalau
# profil-prescreen.json tidak ada atau tidak sah. KATA_ROLE_BAWAAN dan daftar
# ini kosong, alasannya di atas KATA_ROLE_BAWAAN.
KATA_TOLAK_BAWAAN = []

# Dicocokkan sebagai KATA UTUH, bukan potongan. "intern" sebagai
# potongan ikut menjatuhkan "Internal" dan "International", dan itu
# bukan dugaan: "Internal & Eksternal Communication Manager" memang
# pernah gugur karenanya. "cook" sebagai potongan menjatuhkan
# "Cooking content creator". Magang ditutup lewat "magang", "internship",
# dan "trainee" sebagai potongan kata di `kata_tolak` profil, bukan di sini.
KATA_TOLAK_UTUH_BAWAAN = ["intern", "cook"]

# Frasa yang DIHAPUS dari judul sebelum judul dicocokkan ke kata peran
# (kata_role, kata_role_utuh) dan ke daftar judul sasaran. Lahir 12 Oktober
# 2026 untuk nama institusi yang kebetulan memuat kata peran: "Librarian at
# Multimedia Nusantara School" dan "Admission Officer at Universitas Multimedia
# Nusantara" lolos cuma lewat kata "multimedia" di nama sekolahnya. Menghapus
# "multimedia" dari daftar peran akan ikut membuang Multimedia Designer;
# menambah "multimedia nusantara" ke kata tolak akan ikut membuang "ELearning
# Video Editor_Universitas Multimedia Nusantara" yang justru sasaran. Menghapus
# frasanya dari judul membuat judul itu dinilai dari sisa katanya saja.
# Kata tolak TIDAK memakai judul yang sudah dibuang frasanya, dia tetap
# dicocokkan ke judul utuh. Cadangannya kosong: tanpa kunci di profil, tidak
# ada frasa yang diabaikan.
FRASA_ABAIKAN_BAWAAN = []


def muat_profil_prescreen(path=PROFIL_PRESCREEN_PATH):
    """(kata_role, kata_role_utuh, kata_tolak, kata_tolak_utuh, frasa_abaikan,
    sumber). Tidak pernah melempar exception.

    File profil yang hilang atau rusak menjatuhkan alat ke daftar bawaan dan
    mengaku lewat `sumber`, bukan mematikan seluruh alat. Daftar bawaan
    kata_role dan kata_tolak kosong sejak 19 September 2026, jadi `sumber`
    selain "file" selalu diawali "bawaan (kosong". Isi file dan isi
    bawaan TIDAK PERNAH digabung: salah satu, bukan campuran. Kalau boleh
    bercampur, dua repo tidak bisa lagi dibandingkan dan daftar yang benar-benar
    jalan tidak bisa dipastikan dari mana pun.

    "kata_role" dan "kata_tolak" tetap wajib ada dan tidak boleh kosong.
    "kata_tolak_utuh" dan "kata_role_utuh" opsional: file yang tidak memuatnya
    sah dan menghasilkan daftar KOSONG, bukan daftar cadangan, supaya profil repo
    lain yang belum mengenal kunci ini tetap jalan apa adanya tanpa diam-diam
    mewarisi kata milik repo ini. List kosong yang ditulis sengaja juga sah.
    Kalau kuncinya ada tapi bukan list atau memuat elemen bukan string, itu file
    tidak sah, dan seperti biasa SEMUA daftar sama-sama jatuh ke cadangan.

    "frasa_abaikan" juga opsional dengan aturan yang sama, ditambah satu:
    string kosong atau spasi saja ikut membuat file tidak sah, sebab frasa
    kosong tidak mengabaikan apa pun dan cuma bisa berarti salah ketik.
    """
    bawaan = (list(KATA_ROLE_BAWAAN), list(KATA_ROLE_UTUH_BAWAAN),
              list(KATA_TOLAK_BAWAAN), list(KATA_TOLAK_UTUH_BAWAAN),
              list(FRASA_ABAIKAN_BAWAAN))
    if not os.path.exists(path):
        return bawaan + ("bawaan (kosong)",)
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        return bawaan + ("bawaan (kosong, file tidak sah: %s)" % type(e).__name__,)
    if not isinstance(data, dict):
        return bawaan + ("bawaan (kosong, file tidak sah: bukan objek)",)
    keluar = []
    for kunci in ("kata_role", "kata_tolak"):
        if kunci not in data:
            return bawaan + ("bawaan (kosong, file tidak sah: %s hilang)" % kunci,)
        nilai = data[kunci]
        if not isinstance(nilai, list):
            return bawaan + ("bawaan (kosong, file tidak sah: %s bukan list)" % kunci,)
        if not nilai:
            return bawaan + ("bawaan (kosong, file tidak sah: %s kosong)" % kunci,)
        if any(not isinstance(k, str) for k in nilai):
            return bawaan + (
                "bawaan (kosong, file tidak sah: %s memuat elemen bukan string)" % kunci,)
        keluar.append([k.lower() for k in nilai])
    opsional = {}
    for kunci in ("kata_role_utuh", "kata_tolak_utuh"):
        nilai = data.get(kunci, [])
        if not isinstance(nilai, list):
            return bawaan + ("bawaan (kosong, file tidak sah: %s bukan list)" % kunci,)
        if any(not isinstance(k, str) for k in nilai):
            return bawaan + (
                "bawaan (kosong, file tidak sah: %s memuat elemen bukan string)" % kunci,)
        opsional[kunci] = [k.lower() for k in nilai]
    frasa = data.get("frasa_abaikan", [])
    if not isinstance(frasa, list):
        return bawaan + ("bawaan (kosong, file tidak sah: frasa_abaikan bukan list)",)
    if any(not isinstance(k, str) or not k.strip() for k in frasa):
        return bawaan + ("bawaan (kosong, file tidak sah: frasa_abaikan memuat "
                         "elemen bukan string atau string kosong)",)
    return (keluar[0], opsional["kata_role_utuh"], keluar[1],
            opsional["kata_tolak_utuh"], [k.lower() for k in frasa], "file")


(KATA_ROLE, KATA_ROLE_UTUH, KATA_TOLAK, KATA_TOLAK_UTUH, FRASA_ABAIKAN,
 PROFIL_PRESCREEN_SUMBER) = muat_profil_prescreen()


def judul_untuk_peran(judul):
    """Judul huruf kecil yang frasa_abaikan-nya sudah dibuang, khusus untuk
    dicocokkan ke kata peran dan daftar judul sasaran. Frasa diganti SPASI,
    bukan dihapus, supaya kata di kiri dan kanannya tidak menyatu."""
    low = (judul or "").lower()
    for f in FRASA_ABAIKAN:
        low = low.replace(f, " ")
    return low


def lolos_prescreen(judul):
    """True kalau judul cocok dengan profil peran di profil-prescreen.json.

    Aturan: mengandung minimal satu kata peran DAN tidak satu pun kata tolak.
    Kata peran datang dari dua daftar yang dijumlahkan, bukan dipilih salah satu:
    KATA_ROLE dicocokkan sebagai POTONGAN, KATA_ROLE_UTUH dengan BATAS KATA.
    Daftar utuh itu untuk singkatan yang mustahil jadi potongan: "pr" sebagai
    potongan meloloskan "Project Manager", "Property Manager", dan "Sprint
    Review", sebagai kata utuh dia cuma menangkap "PR" yang memang berdiri
    sendiri. Kata tolak tetap MENANG atas keduanya, jadi "PR Sales Executive"
    tetap gugur.
    Kata tolak dicocokkan dengan dua cara yang sengaja berbeda. KATA_TOLAK
    dicocokkan sebagai POTONGAN, supaya satu entri sekalian menutup turunannya:
    "sales" ikut menjatuhkan "Salesperson". KATA_TOLAK_UTUH dicocokkan dengan
    BATAS KATA, untuk kata pendek yang kebetulan jadi bagian kata lain yang
    tidak ada hubungannya: "intern" tidak boleh menjatuhkan "Internal" atau
    "International". Keduanya perlu hidup berdampingan sebab satu cara saja
    selalu salah di satu sisi, potongan saja membuang judul yang sah, kata utuh
    saja meloloskan turunan yang seharusnya ikut gugur.
    Kata peran dicocokkan ke judul yang FRASA_ABAIKAN-nya sudah dibuang, kata
    tolak ke judul utuh. Lihat catatan di atas FRASA_ABAIKAN_BAWAAN.
    Judul kosong gugur, karena tidak ada yang bisa dinilai.
    """
    low = (judul or "").lower()
    if any(t in low for t in KATA_TOLAK):
        return False
    if any(re.search(r"\b" + re.escape(t) + r"\b", low) for t in KATA_TOLAK_UTUH):
        return False
    peran = judul_untuk_peran(judul)
    if any(r in peran for r in KATA_ROLE):
        return True
    return any(re.search(r"\b" + re.escape(r) + r"\b", peran) for r in KATA_ROLE_UTUH)


def prescreen(jobs):
    """(lolos, gugur). Dijalankan SETELAH dedup dan SEBELUM split_new, supaya
    yang gugur tidak ikut menghabiskan jatah state dedup dan tidak dihitung
    sebagai "baru"."""
    lolos, gugur = [], []
    for j in jobs:
        (lolos if lolos_prescreen(j.get("title")) else gugur).append(j)
    return lolos, gugur


# Saringan judul SASARAN, khusus portal sapu bersih (sekarang cuma Kalibrr).
# Prescreen biasa memang sudah daftar putih, tapi isinya sengaja lebar
# ("digital", "marketing", "production") karena biasanya ia menyaring hasil
# yang SUDAH dipersempit kata kunci portal. Sapuan tanpa kata kunci membawa
# semua bidang, dan daftar lebar itu meloloskan puluhan "Marketing Agency
# Car Branch" dan "Digital Banking Advisor". Daftar sasaran yang lebih sempit
# dipasang DI DEPAN prescreen, bukan menggantikannya: kata tolak tetap menang.
#
# Daftarnya tinggal di profil-prescreen.json, di kunci yang ditunjuk
# `KUNCI_JUDUL_SASARAN` kelas portalnya, dengan alasan yang sama seperti
# kata_role: kode ini dipakai lebih dari satu repo. Tidak ada cadangan di
# dalam kode. Kunci yang hilang menghentikan `search` di gerbang depan.
def muat_judul_sasaran(kunci, path=PROFIL_PRESCREEN_PATH):
    """(daftar, sebab). `daftar` None kalau tidak sah, dan `sebab` menyebut
    keadaan mana yang terjadi. Tidak pernah melempar exception.

    Sah HANYA kalau kuncinya ada, berupa list, tidak kosong, dan semua
    elemennya string. List kosong ditolak, sebab artinya tidak ada judul yang
    lolos dan hasilnya tampak sepi tanpa error, persis jebakan yang ditutup
    PROFIL_PRESCREEN_HILANG."""
    if not os.path.exists(path):
        return None, "profil-prescreen.json tidak ada"
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        return None, "profil-prescreen.json tidak terbaca (%s)" % type(e).__name__
    if not isinstance(data, dict):
        return None, "profil-prescreen.json bukan objek"
    if kunci not in data:
        return None, "kunci %s tidak ada" % kunci
    nilai = data[kunci]
    if not isinstance(nilai, list):
        return None, "kunci %s bukan list" % kunci
    if not nilai:
        return None, "kunci %s kosong" % kunci
    if any(not isinstance(k, str) or not k.strip() for k in nilai):
        return None, "kunci %s memuat elemen bukan string atau string kosong" % kunci
    return [k.lower() for k in nilai], None


def saring_judul_sasaran(jobs, sasaran):
    """(lolos, gugur). `sasaran` memetakan nama portal ke daftar kata.

    Lowongan dari portal yang tidak punya daftar lewat tanpa disentuh, jadi
    hasil LinkedIn dan Jobstreet tidak pernah melewati saringan ini. Kata
    dicocokkan sebagai POTONGAN, sama seperti kata_role, supaya "animat"
    menangkap Animator dan Animation, dan ke judul yang frasa_abaikan-nya
    sudah dibuang, sama seperti kata_role."""
    lolos, gugur = [], []
    for j in jobs:
        daftar = sasaran.get(j.get("portal"))
        if daftar is None:
            lolos.append(j)
            continue
        low = judul_untuk_peran(j.get("title"))
        (lolos if any(k in low for k in daftar) else gugur).append(j)
    return lolos, gugur


def cocok_area(lokasi, area):
    """True kalau lokasi masuk area. Lowongan tanpa lokasi dibiarkan lolos,
    karena tidak semua portal mengisi field itu dan membuangnya akan menghapus
    lowongan yang sebenarnya valid. Penyaringan akhir tetap di tangan agent."""
    if not lokasi:
        return True
    low = lokasi.lower()
    if any(t in low for t in area["tolak"]):
        return False
    if area.get("semua_indonesia"):
        return True
    return any(i in low for i in area["izinkan"])


# Pengaman universal: semua portal di sini melayani pasar Indonesia, jadi hasil
# berlokasi luar negeri selalu berarti filter lokasi portal diabaikan diam-diam.
# Jalan BAHKAN saat preset area dimatikan lewat --location, karena justru di mode
# itulah jebakannya paling mudah lolos tanpa ketahuan.
#
# Ini DAFTAR-PUTIH, bukan daftar-hitam. Daftar-hitam nama negara selalu bocor:
# "Honolulu Metropolitan Area" dan "Area Metropolitan Memphis" lolos begitu saja
# karena tidak menyebut nama negaranya. Daftar-putih gagal ke arah yang aman,
# dan tiap pembuangan selalu dilaporkan dengan contohnya supaya kota Indonesia
# yang belum terdaftar langsung kelihatan dan bisa ditambahkan.
INDONESIA = [
    "indonesia", "remote", "jakarta", "jkt", "dki", "bogor", "depok", "tangerang",
    "tangsel", "bekasi", "banten", "serang", "cilegon", "bandung", "cimahi",
    "bandung barat", "jawa", "west java", "central java", "east java", "yogyakarta",
    "jogja", "diy", "semarang", "solo", "surakarta", "magelang", "salatiga",
    "surabaya", "sidoarjo", "malang", "gresik", "kediri", "jember", "madiun",
    "bali", "denpasar", "badung", "ubud", "lombok", "mataram", "ntb", "ntt",
    "medan", "sumatra", "sumatera", "batam", "riau", "pekanbaru", "padang",
    "palembang", "lampung", "bengkulu", "jambi", "aceh", "banda aceh",
    "kalimantan", "balikpapan", "samarinda", "pontianak", "banjarmasin",
    "sulawesi", "makassar", "manado", "palu", "kendari", "gorontalo",
    "papua", "jayapura", "maluku", "ambon", "ternate", "bsd", "bintaro",
    "serpong", "alam sutera", "pamulang", "ciputat", "karawang", "purwakarta",
    "sukabumi", "cirebon", "tasikmalaya", "garut", "subang",
    # Ditambahkan 12 Oktober 2026. Tanpa ini "Nusa Tenggara" jatuh ke ASING lewat
    # potongan "usa" di "nUSA", dan sapuan nasional Kalibrr membunyikan alarm
    # luar negeri palsu untuk Ende, Bima, Sumbawa, dan Sikka. Daftar ini
    # diperiksa lebih dulu, jadi cukup ditambah di sini.
    "nusa tenggara",
    # Ditambahkan 18 November 2026 (BUG-001). Lowongan "Cikarang" tanpa nama
    # provinsi sebelumnya terbaca tidak_dikenal.
    "cikarang", "nusa dua", "nusa penida",
]


# Bukti positif luar negeri. Dipakai HANYA untuk lokasi yang tidak dikenali sebagai
# Indonesia, jadi daftar ini boleh tidak lengkap tanpa merusak apa pun.
ASING = [
    "amerika serikat", "united states", "usa", "singapore", "singapura", "malaysia",
    "philippines", "filipina", "vietnam", "thailand", "india", "australia",
    "united kingdom", "germany", "jerman", "france", "prancis", "netherlands",
    "belanda", "canada", "kanada", "japan", "jepang", "korea", "china", "tiongkok",
    "hong kong", "taiwan", "new zealand", "uni emirat", "emirates", "saudi",
    "california", "texas", "florida", "new york", "illinois", "indiana", "ohio",
    "georgia", "arizona", "colorado", "michigan", "virginia", "washington",
    "london", "los angeles", "san francisco", "chicago", "boston", "seattle",
    "austin", "miami", "memphis", "honolulu", "dubai", "sydney", "melbourne",
]


def klasifikasi_lokasi(lokasi):
    """indonesia | asing | tidak_dikenal.

    Urutannya penting. Allowlist Indonesia diperiksa DULU supaya nama daerah yang
    kebetulan mirip kata asing tidak pernah salah buang. Baru setelah itu bukti
    positif luar negeri. Sisanya dibiarkan lewat sebagai tidak_dikenal, karena
    membuang berdasarkan ketidaktahuan pernah menghapus Kemayoran, Cicendo, dan
    Lembang yang jelas-jelas Indonesia.
    """
    low = (lokasi or "").lower().strip()
    if not low:
        return "tidak_dikenal"
    if any(k in low for k in INDONESIA):
        return "indonesia"
    # Kata asing dicocokkan sebagai KATA UTUH, bukan potongan kata. Sampai 18
    # November 2026 "usa" cocok di dalam "pUSAt" dan "NUSA", sehingga Cikarang
    # Pusat dan Nusa Dua dibuang sebagai luar negeri (BUG-001).
    if any(re.search(r"\b" + re.escape(a) + r"\b", low) for a in ASING):
        return "asing"
    return "tidak_dikenal"


def deteksi_luar_negeri(jobs):
    """(asing, tidak_dikenal). Hanya `asing` yang dibuang."""
    asing, ragu = [], []
    for j in jobs:
        k = klasifikasi_lokasi(j.get("location"))
        if k == "asing":
            asing.append(j)
        elif k == "tidak_dikenal" and j.get("location"):
            ragu.append(j)
    return asing, ragu


def apply_area_filter(jobs, area):
    """Saring hasil di sisi klien. WAJIB jalan untuk semua portal, bukan hanya
    yang tidak punya filter lokasi. Filter portal bisa diabaikan diam-diam, dan
    hasil yang salah tanpa error jauh lebih berbahaya daripada error."""
    if not area:
        return jobs, []
    kept, dropped = [], []
    for j in jobs:
        (kept if cocok_area(j.get("location"), area) else dropped).append(j)
    return kept, dropped
PORTAL_NONAKTIF = {
    "dealls": "Dealls dinonaktifkan 2 September 2026 atas keputusan user. "
              "Deskripsi lengkap lowongan tidak terjangkau: endpoint detail "
              "API balas 404, halaman publiknya balas 403 ke pengambil "
              "otomatis. Lowongannya tidak pernah bisa diskor.",
    "glints": "Glints dinonaktifkan 2 September 2026 atas keputusan user. "
              "Firewall menolak akses otomatis (403 di API dan halaman HTML) "
              "dan jalur paste manual tidak dipakai lagi.",
}


# --------------------------------------------------------------------------
# Pipeline
# --------------------------------------------------------------------------

def keadaan_tutup(closes, hari_ini=None):
    """"buka", "tutup", atau None kalau tanggal tutupnya tidak ada atau tidak
    terbaca.

    SATU-SATUNYA tempat aturan tanggal tutup ditulis. apply_date_filter,
    backlog, dan pangkas semuanya bertanya ke sini, supaya tiga pintu itu tidak
    pernah berbeda pendapat soal lowongan yang sama. Tanggal tutup hari ini
    masih dihitung buka: lamaran ditutup di ujung hari itu, bukan di awalnya.
    None berarti pemanggil jatuh ke aturan umur tayang biasa.
    """
    d = iso_date(closes)
    if not d:
        return None
    try:
        tutup = datetime.strptime(d, "%Y-%m-%d").date()
    except ValueError:
        return None
    return "buka" if tutup >= (hari_ini or datetime.now().date()) else "tutup"


def apply_date_filter(jobs, days):
    """Saring sisi klien. Wajib dijalankan untuk SEMUA portal, bukan hanya yang
    tidak punya filter native. Filter native bisa diam-diam berhenti bekerja, dan
    lowongan tanpa tanggal tidak boleh lolos begitu saja sebagai 'baru'.

    `days` dibaca sebagai JUMLAH HARI KALENDER TERMASUK HARI INI. Jadi days=14
    berarti hari ini plus 13 hari sebelumnya, umur 0 sampai 13. Batas lama dulu
    `age > days` yang berarti 15 nilai umur, dan digabung pergeseran UTC hasilnya
    16 hari kalender untuk sesuatu yang dilabeli 14.

    Mengembalikan TIGA keranjang: (kept, kedaluwarsa, tanpa_tanggal). Dua sebab
    buang sengaja dipisah karena artinya jauh berbeda. Lowongan yang umurnya
    lewat batas adalah hasil kerja normal penyaringan. Lowongan yang tanggalnya
    tidak terbaca sama sekali adalah kecurigaan terhadap parser portalnya.
    Selama keduanya dilebur jadi satu angka `dibuang_karena_lewat_umur`, portal
    yang parser tanggalnya jebol terlihat persis sama dengan portal yang sehat,
    dan labelnya pun bohong sebab yang dibuang belum tentu tua.

    Catatan basis waktu: jendela `days` di sini dihitung dalam HARI KALENDER,
    sementara filter native LinkedIn (`f_TPR`) dihitung dalam DETIK. Lihat
    komentar di dekat `params["f_TPR"]` untuk akibat dan alasan kenapa beda itu
    dibiarkan.

    Lowongan yang membawa `closes` (tanggal tutup lamaran, saat ini cuma
    Kalibrr) TIDAK dinilai dari umur tayangnya. Dia lolos selama tanggal
    tutupnya hari ini atau sesudahnya, dan masuk keranjang kedaluwarsa kalau
    tanggal itu sudah lewat. Lowongan tanpa `closes` memakai jendela `days`
    seperti biasa, jadi LinkedIn dan Jobstreet tidak tersentuh aturan ini.
    """
    if not days or days <= 0:
        return jobs, [], []
    kept, kedaluwarsa, tanpa_tanggal = [], [], []
    for j in jobs:
        tutup = keadaan_tutup(j.get("closes"))
        if tutup:
            (kept if tutup == "buka" else kedaluwarsa).append(j)
            continue
        age = days_ago(j.get("posted"))
        # Tanggal tidak terbaca. Tetap tidak lolos sebagai 'baru', tapi masuk
        # keranjang sendiri supaya tidak dilaporkan seolah-olah kedaluwarsa.
        if age is None:
            tanpa_tanggal.append(j)
        # Umur negatif = tanggal portal lebih maju dari tanggal lokal. Itu lowongan
        # paling segar, jangan dibuang.
        elif age > days - 1:
            kedaluwarsa.append(j)
        else:
            kept.append(j)
    return kept, kedaluwarsa, tanpa_tanggal


def peringatan_tanpa_tanggal(pool, tanpa_tanggal, ambang=0.2):
    """Kembalikan kalimat peringatan kalau ada portal yang lebih dari `ambang`
    bagian hasilnya tidak punya tanggal terbaca, atau None kalau semua portal
    wajar. Rasio dihitung PER PORTAL terhadap jumlah hasil portal itu di pool,
    bukan terhadap seluruh pool, sebab yang mau ketahuan adalah parser portal
    mana yang rusak. Portal kecil yang jebol total akan tenggelam kalau
    pembaginya seluruh pool.
    """
    from collections import Counter

    def nama_portal(j):
        return str(j.get("portal") or "").strip() or "?"

    total = Counter(nama_portal(j) for j in pool)
    hilang = Counter(nama_portal(j) for j in tanpa_tanggal)
    bagian = []
    for portal, n in total.items():
        h = hilang.get(portal, 0)
        # LEBIH BESAR, bukan lebih besar atau sama dengan. Tepat di ambang masih
        # dianggap wajar, jadi peringatan cuma keluar kalau memang lewat batas.
        if n and h / n > ambang:
            bagian.append(f"{portal} {h} dari {n} hasil ({round(h / n * 100)} persen)")
    if not bagian:
        return None
    return ("Parser tanggal kemungkinan rusak: " + ", ".join(bagian)
            + " tidak punya tanggal terbaca.")


def jendela_tanggal(days):
    """(tanggal_terlama, tanggal_terbaru) untuk `days`, supaya rentangnya bisa
    ditampilkan apa adanya dan tidak perlu ditebak pembacanya."""
    hari_ini = datetime.now().date()
    return ((hari_ini - timedelta(days=days - 1)).isoformat(), hari_ini.isoformat())


def kunci_lowongan(j):
    """Kunci state untuk satu lowongan, apa pun skema filenya.

    Hasil `search` memakai portal + id terpisah ("linkedin", "4460218474").
    File shortlist memakai id yang sudah bergabung ("linkedin:4460218474").
    Sampai 1 September 2026 mark_seen selalu menempelkan portal di depan,
    jadi input shortlist menghasilkan kunci dobel "linkedin:linkedin:..."
    dan lowongan yang benar-benar diskor tidak pernah tertandai.
    """
    ident = str(j.get("id") or "").strip()
    portal = str(j.get("portal") or "").strip()
    # Adapter Jobstreet memakai str(j.get("id")) tanpa penjagaan,
    # jadi id yang hilang datang sebagai string "None", bukan string kosong.
    # Tanpa baris ini semuanya menumpuk di satu kunci "jobstreet:None".
    if ident.lower() in ("none", "null", "nan"):
        ident = ""
    if not ident:
        return None
    if ":" in ident:
        return ident
    return f"{portal}:{ident}" if portal else ident


def dedupe(jobs):
    """Buang duplikat dalam satu run, tapi selamatkan isinya. Kunci: portal+id,
    lalu company+title.

    Kunci kedua menggabungkan lowongan yang sama yang dipasang di lebih dari
    satu portal. Pemenangnya selalu yang muncul duluan di pool, dan urutan pool
    mengikuti urutan portal, jadi praktis selalu LinkedIn. Persoalannya adapter
    LinkedIn SELALU mengisi salary, work_arrangement, dan teaser dengan None,
    sementara Jobstreet mengisinya beneran. Membuang yang kalah begitu saja
    berarti tiap kembar lintas portal ikut menghapus label gaji yang sebetulnya
    sudah di tangan. Karena itu field kosong di pemenang diisi dari yang kalah,
    field yang sudah terisi tidak pernah ditimpa, dan urutan hasil tidak
    bergeser sedikit pun.
    """
    GABUNG = ("salary", "work_arrangement", "teaser")

    def kosong(v):
        return v is None or (isinstance(v, str) and not v.strip())

    def gabungkan(pemenang, kalah):
        for k in GABUNG:
            if kosong(pemenang.get(k)) and not kosong(kalah.get(k)):
                pemenang[k] = kalah[k]
        portal_kalah = kalah.get("portal")
        a = str(pemenang.get("portal") or "").strip().lower()
        b = str(portal_kalah or "").strip().lower()
        # Portal sama berarti duplikat di dalam satu portal, bukan kembar lintas
        # portal, jadi tidak ada yang perlu dicatat. Portal kosong juga dilewat
        # sebab namanya tidak memberi tahu apa pun ke pembaca.
        if not b or b == a:
            return
        daftar = pemenang.setdefault("portal_kembar", [])
        if portal_kalah not in daftar:
            daftar.append(portal_kalah)

    # Dict, bukan set, sebab yang kalah tidak cuma dibuang: pemenangnya harus
    # bisa ditemukan lagi untuk menerima field yang cuma dimiliki si kalah.
    seen_keys, seen_pairs, out = {}, {}, []
    for j in jobs:
        # Lowongan tanpa id tetap dibawa terus, hanya tidak ikut pengecekan
        # kunci. Membuangnya di sini berarti hasil pencarian raib diam-diam,
        # dan itu lebih buruk daripada satu duplikat yang masih kelihatan.
        key = kunci_lowongan(j)
        pair = ((j.get("company") or "").lower().strip(),
                (j.get("title") or "").lower().strip())
        pemenang = None
        if key is not None and key in seen_keys:
            pemenang = seen_keys[key]
        elif pair[0] and pair in seen_pairs:
            pemenang = seen_pairs[pair]
        if pemenang is not None:
            gabungkan(pemenang, j)
            continue
        if key is not None:
            seen_keys[key] = j
        seen_pairs[pair] = j
        out.append(j)
    return out


def load_state(path=STATE_PATH):
    if not os.path.exists(path):
        return {"seen": {}}
    try:
        with open(path, encoding="utf-8") as f:
            state = json.load(f)
        state.setdefault("seen", {})
        return state
    except (json.JSONDecodeError, OSError):
        return {"seen": {}}


def save_state(state, path=STATE_PATH):
    """Tulis lewat file sementara lalu rename, sama seperti `tulis_papan`. State
    ini menyimpan ratusan entri termasuk catatan `dilamar` yang tidak ada
    salinannya di tempat lain, dan penulisan langsung akan merusaknya kalau
    proses mati di tengah."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, path)


def split_new(jobs, state):
    """Pisah lowongan jadi TIGA keranjang: (belum_pernah, diulang, sudah_dinilai).

      belum_pernah  kuncinya tidak ada di state sama sekali
      diulang       ada di state tapi sudah_dinilai() False, artinya cuma pernah
                    lewat di hasil pencarian dan belum pernah dinilai. Dia masih
                    antre, jadi WAJIB ikut muncul lagi
      sudah_dinilai sisanya, dan cuma inilah yang memang harus disaring keluar

    Sampai 1 September 2026 fungsi ini hanya melihat KEBERADAAN kunci, bukan
    statusnya, sehingga lowongan yang cuma numpang lewat ikut diblokir permanen.
    Hari itu ada 769 lowongan seperti itu dan semuanya masih dalam jendela
    14 hari, jadi yang hilang bukan arsip basi tapi lowongan yang masih hidup.
    """
    seen = state.get("seen", {})
    belum_pernah, diulang, dinilai = [], [], []
    for j in jobs:
        # Tanpa kunci tidak ada yang bisa dicocokkan ke state, jadi dianggap
        # belum pernah. Lebih baik muncul dua kali daripada hilang sebelum dilihat.
        key = kunci_lowongan(j)
        entry = seen.get(key) if key is not None else None
        if entry is None:
            belum_pernah.append(j)
        elif sudah_dinilai(entry):
            dinilai.append(j)
        else:
            diulang.append(j)
    return belum_pernah, diulang, dinilai


# Kembar lintas portal. Kunci state adalah `portal:id`, jadi lowongan yang sama
# di Kalibrr dan di Jobstreet tercatat sebagai dua entri, dan split_new
# menganggap yang kedua baru. Diukur 12 Oktober 2026: 19 dari 54 hasil Kalibrr
# punya kembar di state di bawah portal lain, termasuk Content Specialist di
# Kitabisa yang sudah `dilamar` lewat LinkedIn. Alat TIDAK membuang kembar,
# cuma melabelinya, sebab kembar perusahaan dan judul belum tentu lowongan yang
# sama (penempatan atau periode bisa beda) dan keputusan itu milik agent.
def normalkan_perusahaan(nama):
    """Nama perusahaan untuk PEMBANDINGAN: huruf kecil, tanda baca jadi spasi,
    token "pt" dan "tbk" dibuang. "PT. Passion Abadi Korpora" dan "Passion
    Abadi Korpora" jadi sama."""
    return " ".join(t for t in normalkan_judul(nama).split() if t not in ("pt", "tbk"))


def perusahaan_sama(a, b):
    """True kalau dua nama perusahaan terbaca satu perusahaan.

    Sengaja longgar, sebab tiap portal menulis nama yang sama dengan cara lain:
    "Astro Technologies Indonesia" di Kalibrr adalah "Astro Indonesia" di
    Jobstreet, "Howel and Co" di LinkedIn adalah "Howel and Co Indonesia" di
    Jobstreet. Sama kalau kata pertamanya sama, atau satu nama memuat yang lain.
    Longgarnya aman karena dipakai BERSAMA judul yang harus sama persis, dan
    hasilnya cuma label. Nama kosong di salah satu sisi tidak pernah sama."""
    a, b = normalkan_perusahaan(a), normalkan_perusahaan(b)
    if not a or not b:
        return False
    return a.split()[0] == b.split()[0] or a in b or b in a


def tandai_kembar_di_state(jobs, state):
    """Isi `kembar_di_state` (daftar kunci state, terurut) pada lowongan yang
    judul ternormalisasinya sama dengan entri state dari PORTAL LAIN dan
    perusahaannya terbaca sama (perusahaan_sama). Kembalikan jumlah lowongan
    yang dilabeli.

    Field itu hanya ditulis kalau kembarnya ada, jadi lowongan tanpa kembar
    tidak berubah bentuk. TIDAK membuang apa pun dan TIDAK menyentuh state.
    Entri dari portal yang sama dan entri lowongan itu sendiri tidak dihitung:
    kembar di dalam satu portal sudah diurus dedupe, dan kunci yang sama adalah
    lowongan itu sendiri, bukan kembarannya."""
    indeks = {}
    for kunci, entry in ((state or {}).get("seen") or {}).items():
        if not isinstance(entry, dict):
            continue
        t = normalkan_judul(entry.get("title"))
        if not t:
            continue
        portal = str(entry.get("portal") or pecah_kunci(kunci, entry)[0])
        indeks.setdefault(t, []).append((kunci, portal, entry.get("company")))
    dilabeli = 0
    for j in jobs:
        t = normalkan_judul(j.get("title"))
        if not t or t not in indeks:
            continue
        sendiri = kunci_lowongan(j)
        portal = str(j.get("portal") or "")
        kembar = sorted(k for k, p, c in indeks[t]
                        if p != portal and k != sendiri
                        and perusahaan_sama(c, j.get("company")))
        if kembar:
            j["kembar_di_state"] = kembar
            dilabeli += 1
    return dilabeli


def kembar_di_input(jobs):
    """Kelompok kunci (terurut) dari lowongan di `jobs` yang kembar lintas portal
    SATU SAMA LAIN, dengan aturan yang sama persis dengan tandai_kembar_di_state.

    Ada karena tandai_kembar_di_state hanya melihat state SEBELUM run. Dua kembar
    yang sama-sama lahir di run yang sama, lewat keyword berbeda, lolos dari label
    itu dan dari dedupe (BUG-002, Traveloka 16 November 2026). Dipakai `mark`,
    yang membaca semua file run sekaligus. Tidak mengubah `jobs`."""
    semu, salinan = {"seen": {}}, []
    for j in jobs:
        kunci = kunci_lowongan(j)
        if kunci is None:
            continue
        # Dua skema file (search dan shortlist) dibaca sama, label lama dibuang.
        c = {k: v for k, v in j.items() if k != "kembar_di_state"}
        c["title"] = j.get("title") or j.get("posisi")
        c["company"] = j.get("company") or j.get("perusahaan")
        c["portal"] = j.get("portal") or kunci.split(":", 1)[0]
        semu["seen"][kunci] = {"title": c["title"], "company": c["company"],
                               "portal": c["portal"]}
        salinan.append(c)
    tandai_kembar_di_state(salinan, semu)
    # Digabung jadi komponen terhubung, supaya lowongan yang kembar di tiga
    # portal masuk SATU kelompok, bukan beberapa pasangan yang tumpang tindih.
    tetangga = {kunci_lowongan(c): set(c["kembar_di_state"])
                for c in salinan if c.get("kembar_di_state")}
    kelompok, sudah = [], set()
    for awal in sorted(tetangga):
        if awal in sudah:
            continue
        antre, komp = [awal], set()
        while antre:
            k = antre.pop()
            if k not in komp:
                komp.add(k)
                antre.extend(tetangga.get(k, ()))
        sudah |= komp
        kelompok.append(sorted(komp))
    return kelompok


def mark_seen(jobs, state):
    """Tandai lowongan sebagai sudah terlihat.

    Dua skema file dibaca sekaligus. Hasil `search` memakai title/company/posted,
    file shortlist memakai posisi/perusahaan/tanggal. Tanpa cadangan itu, entri
    state dari shortlist lahir buta identitas dan tidak bisa dicocokkan dengan
    apa pun di kemudian hari.
    """
    today = datetime.now().strftime("%Y-%m-%d")
    for j in jobs:
        key = kunci_lowongan(j)
        if key is None:
            continue
        entry = state["seen"].get(key, {})
        # Dibaca SEBELUM loop di bawah menimpa `posted`. Entri lama yang belum
        # punya `posted_tertinggi` memakai `posted`-nya sebagai nilai awal.
        tertinggi_lama = iso_date(entry.get("posted_tertinggi"))
        dasar_tertinggi = tertinggi_lama or iso_date(entry.get("posted"))
        posted_masuk = iso_date(j.get("posted") or j.get("tanggal"))
        # Nilai kosong TIDAK boleh menimpa isi lama. Satu run yang skemanya beda
        # tidak pantas menghapus judul dan nama perusahaan yang sudah tercatat.
        # `teaser`, `salary`, dan `work_arrangement` ikut disimpan sejak 18
        # September 2026. Tanpa ini seluruh cuplikan Jobstreet hangus begitu
        # lowongannya masuk antrean, dan 293 kartu Jobstreet di backlog hari ini
        # akan dinilai dari judul saja padahal cuplikannya dulu benar-benar
        # pernah ada di tangan sistem.
        for field, nilai in (("title", j.get("title") or j.get("posisi")),
                             ("company", j.get("company") or j.get("perusahaan")),
                             ("url", j.get("url")),
                             ("portal", j.get("portal")),
                             ("posted", j.get("posted") or j.get("tanggal")),
                             ("teaser", j.get("teaser")),
                             ("salary", j.get("salary")),
                             ("work_arrangement", j.get("work_arrangement"))):
            if nilai or field not in entry:
                entry[field] = nilai
        # Tanggal tutup ditulis HANYA kalau ada, bukan lewat loop di atas yang
        # menulis None untuk field yang belum ada. Tanpa pengecualian ini tiap
        # entri LinkedIn dan Jobstreet ikut kemasukan "closes": null. Dipakai
        # backlog dan pangkas, supaya lowongan lama yang masih dibuka tidak
        # dibuang dari antrean dan tidak dipindah ke arsip. File shortlist
        # menyebutnya `tutup`.
        tutup = iso_date(j.get("closes") or j.get("tutup"))
        if tutup:
            entry["closes"] = tutup
        # `posted_tertinggi` adalah tanggal posting TERBARU yang pernah terlihat
        # untuk id ini, dan HANYA dipakai deteksi_iklan_berubah. `posted` di atas
        # tetap ditimpa apa adanya, jadi cara umur dihitung tidak berubah.
        # Field ini cuma bisa naik: ditulis kalau belum ada, atau kalau tanggal
        # yang masuk lebih baru. Nilai awalnya yang lebih baru di antara `posted`
        # lama dan tanggal yang masuk, bukan tanggal yang masuk begitu saja,
        # supaya entri lama yang pertama kali terlihat dengan tanggal MUNDUR
        # tidak lahir dengan pembanding yang sudah turun.
        calon = max((d for d in (dasar_tertinggi, posted_masuk) if d), default=None)
        if calon and (tertinggi_lama is None or calon > tertinggi_lama):
            entry["posted_tertinggi"] = calon
        entry.setdefault("first_seen", today)
        entry.setdefault("status", "new")
        state["seen"][key] = entry
    return state


# Urutan status, dipakai supaya status hanya bisa NAIK, tidak pernah turun.
# `dilamar` dan `dilewati` datang dari centang user di dashboard dan
# `kedaluwarsa` juga keputusan sadar, jadi ketiganya kebal terhadap alat ini.
# `new` dan `baru` adalah dua ejaan untuk hal yang sama: alat menulis `new`,
# dashboard dan server menulis `baru`. Keduanya diperlakukan identik.
# `disaring` sejajar dengan `ranked`, bukan di atasnya. Bedanya dengan
# `dilewati`: `dilewati` adalah keputusan USER di dashboard atas lowongan yang
# sudah diskor, `disaring` adalah keputusan AGENT di Gate 4 (Talent Pool, mass
# posting, agensi rekrutmen) atas lowongan yang tidak pernah sampai ke skoring.
# Menaruhnya di 1 memang MENURUNKAN peringkatnya dari PERINGKAT_ASING (99), dan
# itu disengaja: di 99 dia kebal terhadap segalanya termasuk `dilamar`, padahal
# user harus tetap bisa melamar lowongan yang tadinya disaring keliru. Di 1 dia
# kebal terhadap `ranked` (skoring tidak boleh membatalkan penyaringan sadar)
# tapi masih bisa dinaikkan ke `dilamar` dan `dilewati`.
# `dikira` artinya kartu sudah punya skor SEMENTARA dan sudah duduk di papan,
# tapi JD-nya belum pernah dibaca. Angkanya 0,5 dan bukan 0 atau 1 karena tiga
# hal sekaligus: di bawah `ranked` dan `disaring` supaya tidak pernah menimpa
# keputusan sadar, di atas `new` supaya naikkan_status benar-benar bisa
# menaikkannya (fungsi itu memakai perbandingan lebih kecil, jadi 0 ke 0 tidak
# jalan), dan tetap di bawah 1 supaya sudah_dinilai mengembalikan False dan
# kartunya TETAP antre untuk JD.
PERINGKAT_STATUS = {"new": 0, "baru": 0, "dikira": 0.5, "ranked": 1, "disaring": 1,
                    "dilewati": 2, "dilamar": 2, "kedaluwarsa": 2}
PERINGKAT_ASING = 99  # status tak dikenal dianggap keputusan manusia, jangan disentuh
ALASAN_MAKS = 200  # sebab penyaringan harus muat dibaca sekali lihat, bukan esai


def peringkat(status):
    return PERINGKAT_STATUS.get(status, PERINGKAT_ASING)


def sudah_dinilai(entry):
    """True kalau lowongan ini sudah pernah melewati penilaian manusia.

    Status `new` dan `baru` artinya cuma "pernah muncul di hasil pencarian",
    dan itu bukan alasan untuk memblokirnya selamanya. Sampai 1 September
    2026 `split_new` memblokir apa pun yang kuncinya ada di state, sehingga
    769 lowongan yang belum pernah dinilai terkubur permanen.
    """
    return peringkat((entry or {}).get("status", "new")) >= 1


# Dua nilai ini persis yang dikenal mutuDari() di dashboard.html. Aturannya
# disamakan dengan papan dengan sengaja: nilai lain, termasuk field yang tidak
# ada sama sekali, dibaca sebagai `penuh`. Kalau dua tempat ini berbeda
# pendapat, kartu yang sama akan berstatus `dikira` di state sementara papan
# menampilkannya sebagai skor penuh, dan tidak ada error yang membunyikannya.
MUTU_SEMENTARA = ("sementara-cuplikan", "sementara-judul")


def mutu_sementara(j):
    """True kalau kartu ini berskor SEMENTARA, yaitu JD-nya belum dibaca."""
    return (j or {}).get("mutu_skor") in MUTU_SEMENTARA


# Judul yang berubah di bawah id yang sama adalah cara portal memberi tahu bahwa
# iklannya diperbarui. Kunci state adalah id, bukan judul, jadi tanpa penanganan
# di sini versi barunya terkubur permanen di balik keputusan atas versi lamanya.
# Terukur di audit 17 September 2026: dari 132 id yang ditemukan ulang, 4 berubah
# judul dan 2 di antaranya berstatus `disaring`. Kasus nyatanya jobstreet:94300734,
# masuk state 31 Agustus 2026 sebagai "Graphic Designer Staff", disaring 2
# September dengan alasan level, lalu iklannya terbit ulang sebagai "Multimedia
# Specialist", yaitu justru keluarga peran yang sedang dicari.
def normalkan_judul(judul):
    """Bentuk judul untuk PEMBANDINGAN, bukan untuk ditampilkan.

    Beda huruf besar kecil, spasi ganda, dan tanda baca adalah riasan portal,
    bukan perubahan lowongan, dan tidak boleh membangkitkan entri yang sudah
    diputuskan. "Graphic Designer  Staff" dan "GRAPHIC DESIGNER (STAFF)" sama.

    Tanda baca diganti SPASI, bukan dihapus, supaya "Designer/Editor" tidak
    menyatu jadi "designereditor" lalu terbaca beda dari "Designer Editor".
    Huruf beraksen sengaja dipertahankan, sebab \\w di Python 3 sadar unicode:
    membuangnya akan membuat "Cafe" dan "Café" terbaca beda, persis kebalikan
    dari yang dikerjakan fungsi ini.
    """
    return " ".join(re.sub(r"[_\W]+", " ", str(judul or "").lower()).split())


# Tanggal posting yang bergeser di bawah id yang sama adalah bentuk lain dari
# iklan yang diperbarui, dan jauh lebih sering daripada judul: dari 132 id yang
# ditemukan ulang di audit 17 September 2026, 4 berubah judul dan 15 bergeser
# tanggalnya. Kerusakannya sama persis: lowongan yang dipasang ulang dengan
# tanggal baru sebetulnya hidup lagi, tapi kalau id-nya pernah `disaring`, versi
# barunya tidak akan pernah terlihat.
#
# Ambang dan arahnya keputusan pemilik repo 19 September 2026. Pergeseran
# dihitung HANYA kalau tanggal baru LEBIH BARU dari yang tersimpan DAN
# selisihnya LEBIH DARI 7 hari. Tanggal yang MUNDUR tidak dihitung sama sekali:
# iklan tidak bisa dipasang mundur, jadi tanggal yang mengecil adalah
# ketidakkonsistenan portal, bukan iklan baru, dan membangkitkan entri karenanya
# cuma membanjiri antrean dengan lowongan basi. Geseran maju 7 hari atau kurang
# juga tidak dihitung, itu masih dalam jangkauan portal menyegarkan iklan yang
# sama.
#
# Pembandingnya `posted_tertinggi`, bukan `posted`. `posted` ikut turun kalau
# portal mengembalikan tanggal yang lebih tua, sehingga portal yang bolak-balik
# 09-15, 09-05, 09-15 akan terbaca "maju 10 hari" di langkah ketiga dan
# membangkitkan entri yang sama berulang kali. Dengan `posted_tertinggi`, satu
# lompatan maju cuma bisa membangkitkan entri SEKALI.
# Diukur 19 September 2026 dari seluruh file raw yang ada (run 2026-09-01,
# 09-04, 09-17, 09-18): 143 id muncul di lebih dari satu run dan cuma 2 yang
# tanggalnya berbeda, dua-duanya maju 14 dan 16 hari dan dua-duanya memang
# iklan yang dipasang ulang. Nol kasus bolak-balik yang terukur. Jadi ini pagar
# pencegahan, bukan perbaikan atas masalah yang sedang berjalan.
GESER_TANGGAL_MIN_HARI = 7


def tanggal_maju(lama, baru):
    """Berapa hari `baru` lebih baru dari `lama`, HANYA kalau melewati ambang.

    None kalau salah satu tanggal kosong atau tidak terbaca, kalau tanggalnya
    mundur, atau kalau majunya GESER_TANGGAL_MIN_HARI hari atau kurang. Tanggal
    kosong di salah satu sisi bukan bukti pergeseran, sama seperti judul kosong.
    """
    a, b = iso_date(lama), iso_date(baru)
    if not a or not b:
        return None
    try:
        selisih = (datetime.strptime(b, "%Y-%m-%d")
                   - datetime.strptime(a, "%Y-%m-%d")).days
    except ValueError:
        return None
    return selisih if selisih > GESER_TANGGAL_MIN_HARI else None


def deteksi_iklan_berubah(jobs, state):
    """Entri state yang iklannya diperbarui portal: judul berubah, tanggal
    posting maju lebih dari GESER_TANGGAL_MIN_HARI hari, atau dua-duanya.

    READ ONLY, tidak menyentuh state sama sekali. WAJIB dipanggil SEBELUM
    mark_seen, sebab mark_seen menimpa `title`, `posted`, dan menaikkan
    `posted_tertinggi`, dan sesudah itu perubahannya tidak bisa dilihat lagi
    oleh siapa pun.

    Judul dan tanggal diperiksa di SATU pass ini, bukan dua fungsi terpisah.
    Urutan terhadap mark_seen adalah bagian yang paling gampang salah, dan satu
    fungsi berarti cuma satu urutan yang harus dijaga.

    Satu id menghasilkan SATU temuan. `sebab` bernilai "judul", "tanggal", atau
    "judul+tanggal". `judul_lama` dan `judul_baru` selalu ada, apa pun
    sebabnya, supaya pembaca laporan lama tidak pecah. `posted_lama` dan
    `posted_baru` hanya ada kalau sebabnya memuat tanggal. `posted_lama` adalah
    tanggal PEMBANDING, yaitu `posted_tertinggi`, atau `posted` untuk entri lama
    yang belum punya field itu, sebab itulah yang menjelaskan kenapa entrinya
    dianggap berubah.

    `tindakan` diputuskan di sini supaya pemanggilnya tidak perlu menafsirkan
    status sendiri, dan aturannya SAMA untuk kedua sebab:
      dibangkitkan  entri `disaring`. Penilaian lamanya berlaku untuk iklan yang
                    LAIN, jadi entri ini kembali ke `new` untuk dinilai ulang.
      dilaporkan    entri yang sudah dinilai di luar `disaring`, yaitu `ranked`,
                    `dilamar`, `dilewati`, `kedaluwarsa`, dan status asing.
                    TIDAK disentuh, cuma dilaporkan. Menurunkan status di sini
                    akan menghapus keputusan sadar manusia, dan kerusakan itu
                    lebih besar daripada iklan yang basi.
      sudah_antre   entri `new`, `baru`, atau `dikira` (peringkat di bawah 1).
                    Memang sudah akan muncul lagi, jadi tidak ada yang perlu
                    dikerjakan.
    """
    seen = state.get("seen", {})
    temuan, sudah = [], set()
    for j in jobs:
        key = kunci_lowongan(j)
        if key is None or key in sudah:
            continue
        entry = seen.get(key)
        if entry is None:
            continue
        sebab = []
        judul_lama = entry.get("title")
        judul_baru = j.get("title") or j.get("posisi")
        # Judul kosong di salah satu sisi bukan bukti perubahan, cuma bukti data
        # yang tidak lengkap. Membangkitkan entri karenanya akan membanjiri
        # antrean dengan lowongan yang judulnya memang tidak pernah tercatat.
        if (judul_lama and judul_baru
                and normalkan_judul(judul_lama) != normalkan_judul(judul_baru)):
            sebab.append("judul")
        # Entri yang belum punya `posted_tertinggi` (semua entri sebelum 19
        # September 2026) memakai `posted` sebagai nilai awal. Lahirnya field
        # itu sendiri BUKAN perubahan, pembandingnya tetap tanggal yang sama.
        posted_lama = entry.get("posted_tertinggi") or entry.get("posted")
        posted_baru = j.get("posted") or j.get("tanggal")
        if tanggal_maju(posted_lama, posted_baru) is not None:
            sebab.append("tanggal")
        if not sebab:
            continue
        sudah.add(key)
        status = entry.get("status", "new")
        if status == "disaring":
            tindakan = "dibangkitkan"
        elif peringkat(status) >= 1:
            tindakan = "dilaporkan"
        else:
            tindakan = "sudah_antre"
        t = {"id": key, "sebab": "+".join(sebab),
             "judul_lama": judul_lama, "judul_baru": judul_baru}
        if "tanggal" in sebab:
            t["posted_lama"] = posted_lama
            t["posted_baru"] = posted_baru
        t["status_sebelum"] = status
        t["tindakan"] = tindakan
        temuan.append(t)
    return temuan


def bangkitkan_iklan_berubah(state, temuan):
    """Kembalikan entri `disaring` yang iklannya diperbarui ke `new`.

    Ini satu-satunya tempat di alat yang MENURUNKAN status, dan penurunannya
    sengaja dikunci ke satu status saja. `dilamar`, `dilewati`, `kedaluwarsa`,
    dan status asing tidak pernah sampai ke sini sebab `tindakan` mereka bukan
    `dibangkitkan`. Status entri diperiksa ULANG di bawah sebagai penjagaan
    kedua, kalau-kalau state bergeser antara deteksi dan penulisan.

    Alasan penyaringan lama dipindah ke `alasan_sebelumnya`, tidak dihapus:
    alasan itu masih benar untuk iklan yang lama, dia cuma berhenti berlaku
    untuk iklan yang baru.

    Jejaknya ditulis per sebab. Judul lama ke `judul_sebelumnya`, tanggal lama
    ke `posted_sebelumnya` bersama stempel `posted_diubah`, sejajar dengan
    `status_diubah`. Dua-duanya diambil dari TEMUAN, bukan dari entri, sebab
    pemanggil menjalankan fungsi ini SESUDAH mark_seen, dan saat itu entri
    sudah memegang judul dan tanggal yang baru. Tanpa jejak tanggal, pertanyaan
    "kenapa lowongan ini muncul lagi" tidak bisa dijawab bulan depan.
    """
    stempel = datetime.now().strftime("%Y-%m-%d %H:%M")
    seen = state.get("seen", {})
    dibangkitkan = []
    for t in temuan:
        if t.get("tindakan") != "dibangkitkan":
            continue
        entry = seen.get(t["id"])
        if entry is None or entry.get("status") != "disaring":
            continue
        # Temuan tanpa `sebab` cuma bisa datang dari versi sebelum 19 September
        # 2026, yang hanya mendeteksi judul.
        sebab = set((t.get("sebab") or "judul").split("+"))
        entry["status"] = "new"
        entry["status_diubah"] = stempel
        kalimat = []
        if "judul" in sebab:
            entry["judul_sebelumnya"] = t["judul_lama"]
            kalimat.append("judul berubah")
        if "tanggal" in sebab:
            entry["posted_sebelumnya"] = t.get("posted_lama")
            entry["posted_diubah"] = stempel
            kalimat.append(f"tanggal posting maju lebih dari "
                           f"{GESER_TANGGAL_MIN_HARI} hari")
        entry["dibangkitkan_pada"] = stempel
        entry["dibangkitkan_sebab"] = " dan ".join(kalimat) + " di bawah id yang sama"
        if entry.get("alasan"):
            entry["alasan_sebelumnya"] = entry.pop("alasan")
        entry.pop("alasan_dicatat", None)
        dibangkitkan.append(t["id"])
    return dibangkitkan


# Nama lama, dipertahankan supaya pemanggil yang belum tahu soal tanggal tidak
# pecah. Keduanya sekarang menangani judul DAN tanggal.
deteksi_judul_berubah = deteksi_iklan_berubah
bangkitkan_judul_berubah = bangkitkan_iklan_berubah


def naikkan_status(state, ids, status_baru="ranked"):
    """Naikkan status entri di state. TIDAK PERNAH menurunkan.

    Kenapa ada: sampai 1 September 2026 `board-merge` menulis lowongan berskor ke
    papan tapi membiarkan statusnya `new` di state. Kegagalannya senyap, papan
    tetap terlihat benar sementara state tertinggal, dan hitungan "berapa yang
    baru" jadi menyesatkan. Sekarang papan dan state bergerak bersama.

    Kembalikan (naik, tetap, hilang): id yang statusnya dinaikkan, status lama
    yang dipertahankan karena sudah lebih tinggi, dan id yang tidak ada di state.
    """
    stempel = datetime.now().strftime("%Y-%m-%d %H:%M")
    target = peringkat(status_baru)
    seen = state.setdefault("seen", {})
    naik, tetap, hilang = [], [], []
    for i in ids:
        entry = seen.get(i)
        if entry is None:
            hilang.append(i)
            continue
        lama = entry.get("status", "new")
        if peringkat(lama) < target:
            entry["status"] = status_baru
            entry["status_diubah"] = stempel
            naik.append(i)
        else:
            tetap.append(lama)
    return naik, tetap, hilang


# Dipakai ringkas_status dan cmd_status supaya daftar status yang dihitung
# terpisah cuma ditulis di satu tempat. `disaring` WAJIB berdiri sendiri, tidak
# boleh dilebur ke `lainnya`: dia jawaban atas pertanyaan "berapa yang sudah
# kutolak sadar", dan itu beda pertanyaan dengan "berapa yang belum kunilai".
STATUS_DIHITUNG = ("new", "dikira", "ranked", "disaring", "dilamar", "dilewati",
                   "kedaluwarsa")


def ringkas_status(seen):
    """Angka per status, terpisah. `new` yang bercampur dengan yang sudah diskor
    bikin pertanyaan "berapa lowongan baru" dijawab dengan angka yang salah."""
    c = collections.Counter(v.get("status", "new") for v in seen.values())
    dikenal = {
        "new": c.get("new", 0) + c.get("baru", 0),
        # Wajib ada di dict ini, bukan cuma di STATUS_DIHITUNG. Pencetak tabel
        # di cmd_status membaca tiap kunci STATUS_DIHITUNG langsung dari sini,
        # jadi kunci yang absen bukan berarti tercetak nol, melainkan KeyError.
        "dikira": c.get("dikira", 0),
        "ranked": c.get("ranked", 0),
        "disaring": c.get("disaring", 0),
        "dilamar": c.get("dilamar", 0),
        "dilewati": c.get("dilewati", 0),
        "kedaluwarsa": c.get("kedaluwarsa", 0),
    }
    lain = {k: v for k, v in c.items()
            if k not in STATUS_DIHITUNG + ("baru",)}
    if lain:
        dikenal["lainnya"] = lain
    dikenal["total"] = sum(c.values())
    return dikenal


# --------------------------------------------------------------------------
# Output
# --------------------------------------------------------------------------

def render_table(jobs):
    if not jobs:
        return "Tidak ada hasil."
    rows = [f"{'PORTAL':<10} {'TANGGAL':<11} {'POSISI':<44} {'PERUSAHAAN':<28} LOKASI"]
    rows.append("-" * 118)
    for j in jobs:
        rows.append(
            f"{j['portal']:<10} {(j.get('posted') or '-'):<11} "
            f"{(j.get('title') or '-')[:43]:<44} "
            f"{(j.get('company') or '-')[:27]:<28} "
            f"{(j.get('location') or '-')[:26]}"
        )
    return "\n".join(rows)


def hitung_terpotong(info, total, diambil, plafon):
    """Apakah hasil satu query terpotong.

    Portal yang tahu sebab berhentinya sendiri (LinkedIn) dipercaya duluan:
    `habis` berarti portal yang kehabisan, jadi tidak ada sisa, dan `plafon`
    berarti kita yang berhenti duluan, jadi pasti masih ada sisa. Portal yang
    tidak menyetor sebab (Jobstreet) memakai rumus lama: ada sisa yang diakui
    portal, atau berhenti persis di plafon.
    """
    sebab = info.get("sebab_berhenti")
    if sebab == "habis":
        return False
    if sebab == "plafon":
        return True
    return bool((total is not None and total > diambil) or diambil >= plafon)


# Umur maksimum sebuah uji ekor sebelum dianggap basi. Pasar kerja bergerak, jadi
# bukti yang dipakai untuk menenangkan alarm juga punya masa berlaku.
UJI_EKOR_KEDALUWARSA_HARI = 45
# Batas "layak baru" di ekor yang masih boleh disebut aman. Di atas ini, ekornya
# menyumbang cukup banyak sehingga pemotongan pantas dibunyikan lagi.
UJI_EKOR_AMBANG_LAYAK_BARU = 2


# Uji ekor tinggal di berkas terpisah, uji-ekor.json, dan SENGAJA tidak di
# profil-prescreen.json. Profil prescreen dijaga PROFIL_PRESCREEN_HILANG, yang
# MENGHENTIKAN `search` sebelum menyentuh portal kalau berkasnya tidak sah. Itu
# benar untuk daftar kata yang menentukan apa yang dibuang, tapi terlalu keras
# untuk uji ekor, yang cuma menentukan NADA laporan. Berkas terpisah yang
# ketiadaannya berarti None turun kualitasnya dengan anggun: pencarian tetap
# jalan, dan baris terpotong memakai kalimat lama yang jujur.
#
# Sampai 19 September 2026 angka ini atribut kelas Jobstreet, dan itu ranjau
# untuk repo lain: kelasnya ikut tersalin, lalu repo yang ekornya tidak pernah
# diukur ikut melaporkan "pemotongan dinilai aman" berdasarkan bukti milik
# profil lain.
def muat_uji_ekor(path=UJI_EKOR_PATH):
    """(peta, peringatan). Tidak pernah melempar exception.

    `peta` memetakan nama portal ke entri uji ekornya (dict). Berkas yang tidak
    ada atau portal yang tidak punya kunci berarti belum pernah diuji: portalnya
    tidak muncul di peta, peringatannya None, dan tidak ada yang perlu diumumkan.

    Berkas yang ADA tapi tidak terbaca (JSON rusak, bukan objek) atau entri
    portal yang bukan objek itu beda: semuanya tetap diperlakukan None, tapi
    `peringatan` berisi satu kalimat untuk meta.peringatan. Diam di situ akan
    membuat laporan berubah nada tanpa ada yang tahu sebabnya.
    """
    if not os.path.exists(path):
        return {}, None
    nama = os.path.basename(path)
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        return {}, (f"{nama} ada tapi tidak terbaca ({type(e).__name__}), semua "
                    "baris terpotong dinilai seperti belum pernah diuji ekornya.")
    if not isinstance(data, dict):
        return {}, (f"{nama} ada tapi isinya bukan objek, semua baris terpotong "
                    "dinilai seperti belum pernah diuji ekornya.")
    peta, rusak = {}, []
    for kunci, nilai in data.items():
        if kunci == "meta":
            continue
        if isinstance(nilai, dict):
            peta[kunci] = nilai
        else:
            rusak.append(kunci)
    if rusak:
        return peta, (f"{nama}: entri {', '.join(sorted(rusak))} bukan objek, portal "
                      "itu dinilai seperti belum pernah diuji ekornya.")
    return peta, None


def umur_uji_hari(tanggal, hari_ini=None):
    """Umur uji ekor dalam hari kalender. None kalau tanggalnya tidak terbaca.

    Dipisah dari days_ago() supaya uji bisa memalsukan "hari ini" di sini tanpa
    ikut menggeser filter umur lowongan, yang memakai days_ago().
    """
    d = iso_date(tanggal)
    if not d:
        return None
    try:
        diuji = datetime.strptime(d, "%Y-%m-%d").date()
    except ValueError:
        return None
    return ((hari_ini or datetime.now().date()) - diuji).days


def nilai_potongan(uji, terpotong, hari_ini=None):
    """Nilai satu baris terpotong memakai entri uji ekor portalnya.

    `uji` adalah entri portal itu dari muat_uji_ekor(), atau None kalau portalnya
    tidak punya entri. Fungsi ini sengaja tidak menerima portal: dia tidak boleh
    tahu apa pun soal uji ekor selain yang dibaca dari berkas repo yang memakainya.

    "aman"  portal punya uji ekor yang masih berlaku DAN ekornya terbukti nyaris
            kosong, jadi berhenti di plafon tidak berarti kehilangan.
    "basi"  ujinya ada tapi sudah lewat umur, jadi bukti lamanya tidak boleh lagi
            dipakai menenangkan pembaca.
    None    belum pernah diuji (LinkedIn, atau repo tanpa uji-ekor.json), entrinya
            tidak sah, tanggal ujinya tidak terbaca, ekornya terbukti menyumbang
            lebih dari ambang, atau barisnya memang tidak terpotong sama sekali.

    Urutannya disengaja: `layak_baru` di atas ambang diperiksa SEBELUM umur, sebab
    uji yang masih segar tapi hasilnya buruk bukan "aman" dan juga bukan "basi",
    itu bukti bahwa pemotongan memang merugikan. None membuat baris itu memakai
    kalimat peringatan lama dan tetap dihitung perlu perhatian.

    Fungsi ini TIDAK mengubah makna `terpotong`. 120 dari 665 tetap terpotong,
    yang ditambahkan cuma penilaiannya.
    """
    if not terpotong:
        return None
    if not uji or not isinstance(uji, dict):
        return None
    layak_baru = uji.get("layak_baru")
    # Angka yang bukan angka (teks, boolean) dari berkas yang disunting tangan
    # berarti None, bukan TypeError yang mematikan `search` di tengah jalan.
    if isinstance(layak_baru, bool) or not isinstance(layak_baru, (int, float)):
        return None
    if layak_baru > UJI_EKOR_AMBANG_LAYAK_BARU:
        return None
    umur = umur_uji_hari(uji.get("tanggal"), hari_ini)
    if umur is None:
        return None
    return "aman" if umur <= UJI_EKOR_KEDALUWARSA_HARI else "basi"


def cmd_search(args):
    # Gerbang paling depan, sebelum satu request pun berangkat. Sampai 19
    # September 2026 prescreen yang jatuh ke daftar cadangan menyaring judul
    # memakai profil repo LAIN, dan `search` bukan perintah yang cuma membaca:
    # hasilnya dipakai menandai state, sehingga lowongan yang benar bisa
    # tertulis `disaring` secara PERMANEN. Sejak cadangannya dikosongkan,
    # bahayanya berganti rupa tapi tidak hilang: tanpa profil, SEMUA judul gugur
    # di prescreen dan hasil pencarian tampak sepi tanpa error apa pun. Alasannya
    # sama dengan yang sudah tertulis di apply_area_filter: hasil yang salah
    # tanpa error jauh lebih berbahaya daripada error.
    #
    # Sengaja HANYA `search`. `status`, `backlog`, `mark`, `board-merge`, dan
    # `detail` tidak memakai prescreen sama sekali, dan justru merekalah alat
    # yang dipakai memeriksa serta membereskan state kalau ada yang telanjur
    # kacau. Mematikan mereka di gerbang ini akan mengunci pintu perbaikan dari
    # dalam. `--tanpa-prescreen` juga lolos, karena di jalur itu daftar katanya
    # memang tidak dipakai.
    if PROFIL_PRESCREEN_SUMBER != "file" and not args.tanpa_prescreen:
        print(json.dumps({
            "error": "profil prescreen tidak terbaca, search dihentikan sebelum "
                     "menyentuh portal. Daftar kata CADANGAN di dalam alat "
                     "sengaja kosong, sebab daftar kata milik sebuah profil tidak "
                     "boleh diwarisi repo lain. Menjalankan search tanpa profil "
                     "akan menggugurkan SEMUA judul di prescreen, dan hasilnya "
                     "tampak sepi tanpa error apa pun. Perbaiki dulu file "
                     "profilnya. `status`, `backlog`, `mark`, `board-merge`, dan "
                     "`detail` tetap bisa dijalankan untuk memeriksa keadaan.",
            "code": "PROFIL_PRESCREEN_HILANG",
            "path": PROFIL_PRESCREEN_PATH,
            "sumber": PROFIL_PRESCREEN_SUMBER,
        }, ensure_ascii=False), file=sys.stderr)
        return 1

    portal_dilewati = {}
    if args.portal == "all":
        targets = list(PORTALS.values())
        # Portal sapu bersih tidak ikut pencarian ber-keyword. /loker memanggil
        # `search` sekali per keyword, satu proses per keyword, jadi kalau
        # Kalibrr ikut di sini katalog yang sama disapu ulang 11 kali, sekitar
        # 300 request untuk hasil identik yang lalu muncul 11 kali di 11 file.
        # Dia disapu SEKALI per run lewat `--portal kalibrr` tanpa -q.
        # Lokasi bebas (-l) juga tidak didukung: Kalibrr cuma mengenal negara,
        # dan area klien hanya ada di preset.
        if args.query or args.location:
            for p in [p for p in targets if getattr(p, "sapu_bersih", False)]:
                targets.remove(p)
                portal_dilewati[p.name] = (
                    "portal sapu bersih tanpa kata kunci, disapu sekali per run lewat "
                    "`search --portal %s` tanpa -q dan tanpa -l" % p.name)
    elif args.portal in PORTALS:
        targets = [PORTALS[args.portal]]
        if args.location and getattr(targets[0], "sapu_bersih", False):
            print(json.dumps({
                "error": "%s tidak mendukung lokasi bebas (-l). Portal ini cuma "
                         "mengenal negara, dan saringan kotanya hidup di preset "
                         "area. Pakai --area." % targets[0].label,
                "code": "LOKASI_TIDAK_DIDUKUNG"}, ensure_ascii=False), file=sys.stderr)
            return 1
    elif args.portal in PORTAL_NONAKTIF:
        print(json.dumps({"error": PORTAL_NONAKTIF[args.portal],
                          "code": "PORTAL_NONAKTIF"}), file=sys.stderr)
        return 1
    else:
        print(json.dumps({"error": f"portal tidak dikenal: {args.portal}",
                          "code": "BAD_PORTAL"}), file=sys.stderr)
        return 1

    # --location eksplisit menang atas preset area. Kalau tidak diisi, pakai
    # preset: tiap portal dapat daftar nama tempat yang memang dia kenali.
    area = None if args.location else AREAS.get(args.area)
    if not args.location and args.area and area is None:
        print(json.dumps({"error": f"area tidak dikenal: {args.area}",
                          "tersedia": sorted(AREAS)}), file=sys.stderr)
        return 1

    # Gerbang kedua, masih sebelum satu request pun berangkat: portal sapu
    # bersih wajib punya daftar judul sasaran di profil repo ini. Tanpa itu ada
    # dua kemungkinan dan dua-duanya buruk: seluruh sapuan nasional jatuh ke
    # prescreen yang lebar, atau, kalau daftarnya kosong, tidak ada judul yang
    # lolos dan hasilnya tampak sepi tanpa error. `--tanpa-prescreen` lolos,
    # sebab di jalur itu saringan judul memang dimatikan seluruhnya.
    judul_sasaran = {}
    if not args.tanpa_prescreen:
        for p in targets:
            kunci = getattr(p, "KUNCI_JUDUL_SASARAN", None)
            if not kunci:
                continue
            daftar, sebab = muat_judul_sasaran(kunci)
            if daftar is None:
                print(json.dumps({
                    "error": "daftar judul sasaran %s tidak terbaca, search dihentikan "
                             "sebelum menyentuh portal. %s menyapu seluruh katalog tanpa "
                             "kata kunci, jadi judulnya wajib disaring daftar sasaran "
                             "milik profil repo ini sebelum prescreen. Tambahkan kunci "
                             "\"%s\" (list kata, tidak boleh kosong) di "
                             "profil-prescreen.json." % (p.label, p.label, kunci),
                    "code": "JUDUL_SASARAN_HILANG",
                    "portal": p.name, "kunci": kunci, "sebab": sebab,
                    "path": PROFIL_PRESCREEN_PATH,
                }, ensure_ascii=False), file=sys.stderr)
                return 1
            judul_sasaran[p.name] = daftar

    pool, errors, rincian = [], [], []
    # Dibaca dari uji-ekor.json repo ini, dikunci nama portal yang benar benar
    # dipakai, supaya kalimat peringatan tetap cocok dengan portal yang barusan
    # jalan. Berkas yang tidak ada berarti semua portal None, bukan error.
    uji_ekor, pesan_uji_ekor = muat_uji_ekor()
    uji_ekor_portal = {p.name: uji_ekor.get(p.name) for p in targets}
    for portal in targets:
        # --limit yang diisi user menang untuk semua portal. Kalau tidak diisi,
        # tiap portal pakai plafonnya sendiri, karena biaya satu request beda-beda.
        plafon = args.limit if args.limit else portal.limit_bawaan
        lokasi_list = ([args.location] if args.location
                       else area["query"].get(portal.name, [None]) if area else [None])
        for lokasi in lokasi_list:
            try:
                hasil, info = portal.search(args.query, lokasi, args.days, plafon)
            except PortalError as e:
                errors.append({"portal": portal.name, "lokasi": lokasi, "error": str(e)})
                # BUG-006: query yang gagal wajib ikut di `rincian`, sebab semua
                # field ringkasan dihitung dari sini. Tanpa baris ini hasil yang
                # kehilangan seluruh Jakarta terbaca lengkap. `terpotong` true:
                # alat berhenti sebelum hasil habis, sisanya tidak diketahui.
                rincian.append({
                    "portal": portal.name, "label": portal.label, "lokasi": lokasi,
                    "plafon": plafon, "total_tersedia": None, "diambil": 0,
                    "sebab_berhenti": "gagal", "terpotong": True,
                    "potongan_dinilai": None, "error": str(e),
                })
            else:
                pool.extend(hasil)
                total = info.get("total_tersedia")
                diambil = info.get("diambil", len(hasil))
                terpotong = hitung_terpotong(info, total, diambil, plafon)
                rincian.append({
                    "portal": portal.name,
                    "label": portal.label,
                    "lokasi": lokasi,
                    "plafon": plafon,
                    "total_tersedia": total,
                    "diambil": diambil,
                    # Dibawa apa adanya supaya laporan bisa membedakan "portalnya
                    # yang habis" dari "kita yang berhenti di plafon". None untuk
                    # portal yang tidak menyetorkannya.
                    "sebab_berhenti": info.get("sebab_berhenti"),
                    "terpotong": terpotong,
                    # Penilaian atas pemotongan, BUKAN pengganti `terpotong`.
                    # Lihat nilai_potongan(): aman, basi, atau None.
                    "potongan_dinilai": nilai_potongan(
                        uji_ekor_portal.get(portal.name), terpotong),
                })
                # Jumlah request yang benar-benar dikirim. Hanya portal yang
                # menyetorkannya (Kalibrr) yang mendapat field ini, supaya baris
                # LinkedIn dan Jobstreet tetap berbentuk sama seperti sebelumnya.
                if info.get("permintaan") is not None:
                    rincian[-1]["permintaan"] = info["permintaan"]
            if len(lokasi_list) > 1:
                time.sleep(0.6)  # jaga volume tetap rendah saat multi-lokasi

    kept, kedaluwarsa, tanpa_tanggal = apply_date_filter(pool, args.days)
    # Lowongan bertanggal tutup yang tayang lebih tua dari jendela tapi masih
    # dibuka. Dihitung terpisah supaya laporan bisa bilang berapa yang selamat
    # KARENA aturan tanggal tutup, bukan dilebur ke angka lolos biasa.
    lolos_karena_masih_buka = sum(
        1 for j in kept if keadaan_tutup(j.get("closes")) == "buka"
        and args.days and (days_ago(j.get("posted")) or 0) > args.days - 1)
    sudah_tutup = sum(1 for j in kedaluwarsa if keadaan_tutup(j.get("closes")) == "tutup")
    asing, lokasi_ragu = deteksi_luar_negeri(kept)
    if asing:
        # Selalu dibuang, apa pun modenya. Portal ini semua melayani pasar Indonesia,
        # jadi hasil luar negeri tidak pernah benar, cuma tanda filter diabaikan.
        buang = {id(j) for j in asing}
        kept = [j for j in kept if id(j) not in buang]
    kept, luar_area = apply_area_filter(kept, area)
    # Corong portal sapu bersih, dihitung per tahap supaya laporan bisa bilang
    # di tahap mana sapuan nasional menyusut. Portal lain tidak dihitung.
    nama_sapu = {p.name for p in targets if getattr(p, "sapu_bersih", False)}

    def hitung_sapu(daftar):
        return sum(1 for j in daftar if j.get("portal") in nama_sapu)

    corong_sapu = {"lolos_umur": hitung_sapu(pool) - hitung_sapu(kedaluwarsa)
                   - hitung_sapu(tanpa_tanggal),
                   "lolos_area": hitung_sapu(kept)}
    kept = dedupe(kept)
    jumlah_setelah_dedup = len(kept)  # dicatat SEBELUM prescreen, biar labelnya jujur
    gugur_prescreen, gugur_sasaran = [], []
    if not args.tanpa_prescreen:
        # Judul sasaran DULU, baru prescreen. Hanya menyentuh portal yang punya
        # daftar (sapu bersih), hasil portal lain lewat tanpa disentuh.
        if judul_sasaran:
            kept, gugur_sasaran = saring_judul_sasaran(kept, judul_sasaran)
            corong_sapu["lolos_judul_sasaran"] = hitung_sapu(kept)
        kept, gugur_prescreen = prescreen(kept)
    corong_sapu["lolos_prescreen"] = hitung_sapu(kept)
    kept.sort(key=lambda j: (j.get("posted") or ""), reverse=True)

    state = load_state(args.state)
    # Dijalankan SEBELUM split_new (yang membaca status) dan sebelum mark_seen
    # (yang menimpa judul DAN tanggal posting lama dengan yang baru). Urutan ini
    # bukan selera, di luar urutan ini perubahan judul maupun pergeseran
    # tanggalnya sudah tidak terlihat lagi oleh siapa pun.
    perubahan_iklan = deteksi_iklan_berubah(kept, state)
    belum_pernah, diulang, dinilai = split_new(kept, state)
    # Entri `disaring` yang iklannya diperbarui berhenti dihitung "sudah
    # dinilai", sebab yang dinilai dulu adalah iklan yang lain. Dia pindah ke
    # `diulang`, BUKAN ke `baru`: kuncinya memang sudah pernah terlihat, dan
    # menghitungnya sebagai baru akan membuat angka `baru` berbohong.
    bangkit = {t["id"] for t in perubahan_iklan if t["tindakan"] == "dibangkitkan"}
    if bangkit:
        pindah = [j for j in dinilai if kunci_lowongan(j) in bangkit]
        dinilai = [j for j in dinilai if kunci_lowongan(j) not in bangkit]
        diulang = diulang + pindah
        diulang.sort(key=lambda j: (j.get("posted") or ""), reverse=True)
    # Yang dikunci adalah yang SUDAH DINILAI, bukan yang PERNAH TERLIHAT.
    # `diulang` masih antre penilaian, jadi dia ikut tampil sampai benar-benar
    # dinilai. `--hanya-baru` mengembalikan perilaku lama, untuk cek cepat saja.
    if args.include_seen:
        shown = kept
    elif args.hanya_baru:
        shown = belum_pernah
    else:
        shown = belum_pernah + diulang
        shown.sort(key=lambda j: (j.get("posted") or ""), reverse=True)

    # Label kembar lintas portal, dibaca dari state SEBELUM mark_seen menambah
    # hasil run ini ke dalamnya. Label saja, tidak ada yang dibuang.
    tandai_kembar_di_state(kept, state)

    if args.mark_seen:
        state = mark_seen(kept, state)
        bangkitkan_iklan_berubah(state, perubahan_iklan)
        save_state(state, args.state)

    # Angka total dari portal dijumlahkan lintas query. Satu area = beberapa query
    # lokasi, jadi ini "berapa hasil yang portal akui punya untuk semua query yang
    # dijalankan", bukan jumlah lowongan unik. Rinciannya tetap dibawa apa adanya
    # di `rincian_portal` supaya bisa dibaca per query.
    total_diakui = [r["total_tersedia"] for r in rincian if r["total_tersedia"] is not None]
    # Satu baris yang totalnya tidak diketahui sudah cukup membuat jumlah di atas
    # jadi batas bawah, bukan total. Tanpa tanda ini, `total_tersedia_portal` yang
    # separuh terisi gampang dibaca sebagai "segini yang ada".
    total_lengkap = bool(rincian) and all(r["total_tersedia"] is not None for r in rincian)

    meta = {
        "query": args.query,
        "area": area["label"] if area else None,
        "location": args.location,
        "days": args.days,
        "rentang_tanggal": jendela_tanggal(args.days) if args.days else None,
        "portals": [p.name for p in targets],
        "total_ditemukan": len(pool),
        "total_tersedia_portal": sum(total_diakui) if total_diakui else None,
        # False berarti angka di atas cuma batas bawah: ada query yang portalnya
        # tidak memberi tahu totalnya. Sebutkan "minimal" kalau melaporkannya.
        "total_tersedia_lengkap": total_lengkap,
        "terpotong": any(r["terpotong"] for r in rincian),
        # `terpotong` menjawab "ada yang dipotong?", field ini menjawab "ada
        # pemotongan yang perlu ditindak?". Baris yang dinilai `aman` punya bukti
        # bahwa ekornya kosong, jadi tidak ikut membunyikan alarm. Papan boleh
        # disebut tidak lengkap HANYA kalau field ini true.
        "terpotong_perlu_perhatian": any(
            r["terpotong"] and r["potongan_dinilai"] != "aman" for r in rincian),
        # Dict, bukan satu angka, karena tiap portal punya plafon sendiri dan
        # `--portal all` menjalankan ketiganya sekaligus.
        "plafon_terpakai": {r["portal"]: r["plafon"] for r in rincian},
        "rincian_portal": rincian,
        "dibuang_karena_lewat_umur": len(kedaluwarsa),
        "dibuang_karena_tanpa_tanggal": len(tanpa_tanggal),
        "dibuang_karena_luar_area": len(luar_area),
        "dibuang_karena_luar_negeri": len(asing),
        "dibuang_karena_prescreen": len(gugur_prescreen),
        "prescreen_aktif": not args.tanpa_prescreen,
        "profil_prescreen": PROFIL_PRESCREEN_SUMBER,
        "lokasi_tidak_dikenal": len(lokasi_ragu),
        "setelah_dedup": jumlah_setelah_dedup,
        "setelah_prescreen": len(kept),
        # Tiga angka TERPISAH, jangan pernah dilebur. Seluruh sebab bug 769
        # lowongan terkubur adalah dua hal berbeda yang dipaksa jadi satu angka.
        "baru": len(belum_pernah),
        "diulang": len(diulang),
        "sudah_dinilai": len(dinilai),
        "sudah_pernah_muncul": len(diulang) + len(dinilai),
        # Berapa hasil yang TAMPIL membawa `kembar_di_state`. Sudah terhitung di
        # `baru` atau `diulang`, bukan tambahan di luarnya. Kartu berlabel
        # tidak dinilai ulang, lihat TASK 6.
        "berlabel_kembar_di_state": sum(1 for j in shown if j.get("kembar_di_state")),
        # Iklan diperbarui di bawah id yang sama. Tiga angka TERPISAH: berganti
        # judul, tanggal maju lebih dari ambang, dan yang dikembalikan ke
        # antrean. Temuan `judul+tanggal` terhitung di dua angka pertama, jadi
        # keduanya tidak boleh dijumlahkan. `dikembalikan_ke_antrean` sudah ikut
        # terhitung di `diulang` di atas. Rinciannya dibawa utuh, tiap temuan
        # membawa `sebab`, sebab entri yang sudah dinilai sengaja TIDAK disentuh
        # dan cuma bisa ditindak manusia yang membacanya.
        "judul_berubah": sum(1 for t in perubahan_iklan if "judul" in t["sebab"]),
        "tanggal_bergeser": sum(1 for t in perubahan_iklan if "tanggal" in t["sebab"]),
        "dikembalikan_ke_antrean": len(bangkit),
        # Nama lama untuk angka yang sama dengan `dikembalikan_ke_antrean`,
        # dipertahankan supaya pembaca lama tidak pecah. Sejak 19 September 2026
        # isinya mencakup kebangkitan karena tanggal, bukan cuma judul.
        "judul_berubah_dibangkitkan": len(bangkit),
        # Namanya tetap, isinya SEMUA temuan (judul, tanggal, atau dua-duanya).
        "judul_berubah_rincian": perubahan_iklan,
        "hanya_baru": bool(args.hanya_baru),
        "state_diperbarui": bool(args.mark_seen),
        "errors": errors,
        "portal_nonaktif": dict(PORTAL_NONAKTIF),
    }
    # Tiga blok di bawah hanya muncul kalau relevan, supaya meta pencarian
    # LinkedIn dan Jobstreet biasa tetap berbentuk sama seperti sebelumnya.
    if portal_dilewati:
        meta["portal_dilewati"] = portal_dilewati
    # Judul yang gugur di saringan sasaran PADAHAL lolos kata_role prescreen.
    # Cuma ini yang dilaporkan per judul, sebab inilah yang mungkin keliru
    # tersaring (contoh nyata 12 Oktober 2026: "Freelance Copywriter"). Sisanya,
    # ratusan judul yang gugur di dua daftar sekaligus, cukup dihitung.
    perlu_dicek = [j for j in gugur_sasaran if lolos_prescreen(j.get("title"))]
    if nama_sapu:
        meta["sapu_bersih"] = {
            "portal": sorted(nama_sapu),
            "query_diabaikan": bool(args.query),
            "disapu": sum(r["diambil"] for r in rincian if r["portal"] in nama_sapu),
            "permintaan": sum(r.get("permintaan") or 0 for r in rincian
                              if r["portal"] in nama_sapu),
            **corong_sapu,
            "judul_sasaran": ("file" if judul_sasaran else
                              "mati (--tanpa-prescreen)"),
            "dibuang_karena_judul_sasaran": len(gugur_sasaran),
            "judul_sasaran_perlu_dicek": len(perlu_dicek),
        }
    if any(keadaan_tutup(j.get("closes")) for j in pool):
        meta["aturan_umur_tanggal_tutup"] = (
            "lowongan yang membawa tanggal tutup lolos selama tanggal itu belum lewat, "
            "berapa pun umur tayangnya. Jendela %s hari hanya untuk lowongan tanpa "
            "tanggal tutup. `rentang_tanggal` tidak berlaku untuk mereka." % args.days)
        meta["lolos_karena_masih_buka"] = lolos_karena_masih_buka
        meta["dibuang_karena_sudah_tutup"] = sudah_tutup

    # Peringatan dikumpulkan dulu baru digabung, karena bisa datang dari dua sebab
    # yang berbeda (hasil terpotong dan filter lokasi diabaikan) dan keduanya harus
    # sampai ke pembaca, bukan saling menimpa.
    peringatan = []
    if pesan_uji_ekor:
        # Berkas uji ekor yang ada tapi rusak diumumkan duluan, sebab dialah yang
        # menjelaskan kenapa baris terpotong di bawahnya berbunyi alarm.
        peringatan.append(pesan_uji_ekor)
    for r in rincian:
        if not r["terpotong"]:
            continue
        di = f" ({r['lokasi']})" if r["lokasi"] else ""
        if r["sebab_berhenti"] == "gagal":
            peringatan.append(
                f"{r['label']} '{args.query}'{di}: query GAGAL ({r['error']}), "
                "nol hasil diambil dari lokasi ini. Papan ini tidak lengkap untuk "
                "keyword tersebut, ulangi keyword ini setelah jeda.")
            continue
        dinilai = r["potongan_dinilai"]
        uji = uji_ekor_portal.get(r["portal"]) or {}
        # Kalimat lama, dipertahankan PERSIS untuk baris yang belum pernah diuji
        # ekornya. Dua bentuk, tergantung portal mengaku punya total atau tidak.
        if r["total_tersedia"] is not None:
            kalimat_lama = (
                f"{r['label']} '{args.query}'{di}: diambil {r['diambil']} dari "
                f"{r['total_tersedia']} hasil tersedia. Papan ini tidak lengkap "
                "untuk keyword tersebut.")
        else:
            kalimat_lama = (
                f"{r['label']} '{args.query}'{di}: diambil {r['diambil']}, persis "
                f"plafon {r['plafon']}, dan portal tidak memberi tahu totalnya. "
                "Anggap masih ada sisa, papan ini tidak lengkap untuk keyword tersebut.")

        if dinilai == "aman":
            # Terpotong, tapi ekornya sudah diukur dan terbukti nyaris kosong, jadi
            # kalimatnya melapor apa adanya dan bukan membunyikan alarm. Angka ujinya
            # ikut ditulis supaya pembaca bisa menilai sendiri, bukan disuruh percaya.
            # "urut relevansi" penting: yang ditinggalkan adalah ujung daftar yang
            # paling tidak relevan, bukan potongan acak.
            if r["total_tersedia"] is not None:
                pembuka = (f"{r['label']} '{args.query}'{di}: diambil {r['diambil']} "
                           f"dari {r['total_tersedia']} (urut relevansi).")
            else:
                pembuka = (f"{r['label']} '{args.query}'{di}: diambil {r['diambil']}, "
                           f"persis plafon {r['plafon']} (urut relevansi).")
            peringatan.append(
                f"{pembuka} Uji ekor {uji.get('tanggal')}: urutan {uji.get('rentang')} "
                f"hanya {uji.get('layak_baru')} lowongan layak baru dari "
                f"{uji.get('kartu_ekor')} kartu, pemotongan dinilai aman.")
        elif dinilai == "basi":
            # Bukti lama tidak dibuang, tapi juga tidak dipakai menenangkan pembaca.
            peringatan.append(
                f"{kalimat_lama} Uji ekor terakhir {uji.get('tanggal')} sudah lewat "
                f"{UJI_EKOR_KEDALUWARSA_HARI} hari, jalankan ulang audit ekor.")
        else:
            peringatan.append(kalimat_lama)

    if perubahan_iklan:
        # Dua sebab disebut terpisah, bukan dijumlahkan. Satu angka gabungan
        # menyembunyikan mana yang sebenarnya terjadi, padahal pergeseran
        # tanggal jauh lebih sering daripada ganti judul.
        n_lapor = sum(1 for t in perubahan_iklan if t["tindakan"] == "dilaporkan")
        n_judul = meta["judul_berubah"]
        n_tanggal = meta["tanggal_bergeser"]
        n_dua = sum(1 for t in perubahan_iklan if t["sebab"] == "judul+tanggal")
        kalimat = (f"Iklan diperbarui portal di bawah id yang sama: {n_judul} "
                   f"berganti judul, {n_tanggal} tanggal postingnya maju lebih "
                   f"dari {GESER_TANGGAL_MIN_HARI} hari")
        if n_dua:
            kalimat += f" ({n_dua} kena dua-duanya, terhitung di kedua angka)"
        ekor = ("" if args.mark_seen or not bangkit else
                ", jalankan `mark` dari file hasil ini untuk menuliskannya")
        bagian = [kalimat,
                  f"{len(bangkit)} entri `disaring` dikembalikan ke antrean{ekor}"]
        if n_lapor:
            bagian.append(f"{n_lapor} entri yang sudah dinilai sengaja TIDAK "
                          "disentuh, periksa sendiri di judul_berubah_rincian")
        peringatan.append(". ".join(bagian) + ".")

    pesan_tanpa_tanggal = peringatan_tanpa_tanggal(pool, tanpa_tanggal)
    if pesan_tanpa_tanggal:
        peringatan.append(pesan_tanpa_tanggal)

    if asing:
        from collections import Counter
        meta["peringatan_luar_negeri"] = (
            f"{len(asing)} hasil berlokasi di luar Indonesia dan dibuang. Nama lokasi "
            "yang kamu pakai kemungkinan tidak dikenali portal, sehingga filternya "
            "diabaikan diam-diam. Contoh: "
            + ", ".join(l for l, _ in Counter(
                (j.get("location") or "?") for j in asing).most_common(4)))

    # Kalau sebagian besar hasil justru di luar area, kemungkinan besar portal
    # mengabaikan filter lokasinya (kasus "Jabodetabek" di LinkedIn). Ini harus
    # kelihatan, bukan lewat begitu saja sebagai hasil yang tampak wajar.
    # Portal sapu bersih tidak dihitung: dia menyapu seluruh Indonesia DENGAN
    # SENGAJA, jadi separuh lebih hasilnya memang selalu di luar area, dan
    # mengikutkannya membuat alarm ini berbunyi tiap run sampai tidak dipercaya.
    pool_cek = [j for j in pool if j.get("portal") not in nama_sapu]
    luar_cek = [j for j in luar_area if j.get("portal") not in nama_sapu]
    if pool_cek and len(luar_cek) > len(pool_cek) * 0.5:
        peringatan.append(
            f"{len(luar_cek)} dari {len(pool_cek)} hasil di luar area dan dibuang. "
            "Kemungkinan filter lokasi portal diabaikan. Cek nama lokasi di preset area.")
        if len(luar_cek):
            from collections import Counter
            meta["contoh_lokasi_dibuang"] = [
                l for l, _ in Counter(
                    (j.get("location") or "?") for j in luar_cek).most_common(5)]

    # Pengganti alarm di atas untuk portal sapu bersih. Yang berbahaya di sana
    # bukan banyaknya hasil di luar area, tapi lokasi yang TIDAK TERBACA:
    # cocok_area meloloskan lowongan tanpa lokasi, jadi kalau pengurai lokasi
    # rusak, seluruh sapuan nasional lolos saringan area tanpa suara.
    for nama in sorted(nama_sapu):
        punya = [j for j in pool if j.get("portal") == nama]
        tanpa = sum(1 for j in punya if not j.get("location"))
        if punya and tanpa / len(punya) > 0.2:
            peringatan.append(
                f"{nama} {tanpa} dari {len(punya)} hasil tanpa lokasi terbaca. Lowongan "
                "tanpa lokasi lolos saringan area, jadi hasil dari seluruh Indonesia "
                "kemungkinan ikut masuk. Cek pengurai google_location.")

    if peringatan:
        meta["peringatan"] = " ".join(peringatan)

    # Ringkas, bukan objek penuh. Tujuannya cuma supaya penyaringan yang keliru
    # bisa ketahuan, bukan untuk dipakai ulang sebagai hasil.
    dibuang_prescreen = [{"title": j.get("title"), "company": j.get("company"),
                          "portal": j.get("portal")} for j in gugur_prescreen]

    if args.format == "table":
        print(render_table(shown))
        rt = meta.get("rentang_tanggal")
        print(f"\nArea: {meta['area'] or meta['location'] or 'semua'}")
        if rt:
            print(f"Rentang: {rt[0]} sampai {rt[1]} ({args.days} hari kalender, termasuk hari ini)")
        print(f"{meta['baru']} baru, {meta['diulang']} diulang (pernah terlihat, "
              f"belum dinilai), {meta['sudah_dinilai']} sudah dinilai, dari "
              f"{meta['setelah_prescreen']} hasil lolos "
              f"({meta['setelah_dedup']} setelah dedup). Dibuang: "
              f"{meta['dibuang_karena_lewat_umur']} lewat {args.days} hari, "
              f"{meta['dibuang_karena_tanpa_tanggal']} tanpa tanggal terbaca, "
              f"{meta['dibuang_karena_luar_area']} di luar area, "
              f"{meta['dibuang_karena_prescreen']} tidak lolos prescreen judul.")
        # "minimal" wajib muncul kalau ada query yang totalnya tidak diketahui,
        # kalau tidak angkanya terbaca sebagai seluruh stok portal.
        n_tersedia = meta["total_tersedia_portal"]
        teks_tersedia = "?" if n_tersedia is None else (
            f"{n_tersedia}" if meta["total_tersedia_lengkap"] else f"minimal {n_tersedia}")
        print(f"Diambil {meta['total_ditemukan']} dari "
              f"{teks_tersedia}"
              f" hasil yang diakui portal. Plafon: "
              + ", ".join(f"{k} {v}" for k, v in meta["plafon_terpakai"].items()))
        sb = meta.get("sapu_bersih")
        if sb:
            print(f"Sapu bersih {', '.join(sb['portal'])}: disapu {sb['disapu']} "
                  f"({sb['permintaan']} request), lolos umur {sb['lolos_umur']}, "
                  f"lolos area {sb['lolos_area']}, lolos judul sasaran "
                  f"{sb.get('lolos_judul_sasaran', '-')}, lolos prescreen "
                  f"{sb['lolos_prescreen']}. {sb['judul_sasaran_perlu_dicek']} judul "
                  "gugur di judul sasaran padahal lolos kata_role (lihat "
                  "judul_sasaran_perlu_dicek di output JSON).")
        if "lolos_karena_masih_buka" in meta:
            print(f"Aturan tanggal tutup: {meta['lolos_karena_masih_buka']} lolos karena "
                  f"masih dibuka walau tayang lebih dari {args.days} hari, "
                  f"{meta['dibuang_karena_sudah_tutup']} dibuang karena sudah tutup.")
        if meta.get("portal_dilewati"):
            for nama, sebab in meta["portal_dilewati"].items():
                print(f"  - {nama} dilewati: {sebab}")
        if meta["berlabel_kembar_di_state"]:
            print(f"{meta['berlabel_kembar_di_state']} hasil punya kembar di state dari "
                  "portal lain (field kembar_di_state di output JSON), tidak dinilai ulang.")
        if meta.get("peringatan_luar_negeri"):
            print(f"  ! {meta['peringatan_luar_negeri']}")
        if meta.get("peringatan"):
            print(f"  ! {meta['peringatan']}")
            if meta.get("contoh_lokasi_dibuang"):
                print(f"    contoh lokasi dibuang: {', '.join(meta['contoh_lokasi_dibuang'])}")
        for e in errors:
            print(f"  ! {e['portal']}: {e['error']}")
    else:
        keluaran = {"meta": meta, "results": shown,
                    "dibuang_prescreen": dibuang_prescreen}
        if nama_sapu:
            keluaran["judul_sasaran_perlu_dicek"] = [
                {"title": j.get("title"), "company": j.get("company"),
                 "portal": j.get("portal")} for j in perlu_dicek]
        print(json.dumps(keluaran, indent=2, ensure_ascii=False))

    return 0 if not (errors and not shown) else 1


def cmd_detail(args):
    if args.portal in PORTAL_NONAKTIF:
        print(json.dumps({"error": PORTAL_NONAKTIF[args.portal],
                          "code": "PORTAL_NONAKTIF"}), file=sys.stderr)
        return 1
    portal = PORTALS.get(args.portal)
    if not portal:
        print(json.dumps({"error": f"portal tidak dikenal: {args.portal}",
                          "code": "BAD_PORTAL"}), file=sys.stderr)
        return 1
    try:
        result = portal.detail(args.id)
    except PortalError as e:
        print(json.dumps({"error": str(e), "code": "DETAIL_FAILED"}), file=sys.stderr)
        return 1

    if args.format == "plain":
        print(f"{result.get('title')} · {result.get('company')}")
        print(result.get("url"))
        for k in ("location", "salary", "employment_type", "seniority", "posted", "closes"):
            if result.get(k):
                print(f"{k}: {result[k]}")
        print()
        print(result.get("description") or "(deskripsi tidak terbaca)")
    else:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


def muat_lowongan(path):
    """Baca daftar lowongan dari file. Menerima tiga bentuk: output `search`
    ({"results": [...]}), file shortlist ({"jobs": [...]}), atau list telanjang."""
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    if isinstance(d, list):
        return d
    for key in ("results", "jobs"):
        if isinstance(d.get(key), list):
            return d[key]
    raise PortalError(f"{path}: tidak ada key 'results' atau 'jobs'")


def cmd_mark(args):
    """Tandai lowongan sebagai sudah terlihat, dari file, BUKAN dari pencarian ulang.

    Kenapa ada: `search --mark-seen` menjalankan pencarian BARU lalu menandai apa
    pun yang dikembalikan saat itu. Portal tidak menjamin hasil yang sama antar
    panggilan. Diuji 31 Agustus 2026, dua panggilan identik ke LinkedIn
    mengembalikan 60 dan 68 lowongan dengan urutan berbeda. Akibatnya lowongan
    yang sudah diskor dan masuk dashboard bisa TIDAK ikut tertandai, lalu muncul
    lagi sebagai "baru" di run berikutnya. Menandai dari file menghapus celah itu:
    yang ditandai persis yang kamu pegang.

    Dengan `--status` perintah ini sekalian mencatat KEPUTUSAN, bukan cuma
    perjumpaan. Sejak `split_new` membaca status, lowongan `new` akan muncul lagi
    tiap run, dan itu benar untuk yang belum dinilai tapi salah untuk yang sudah
    ditolak sadar di Gate 4. Tanpa tempat mencatat penolakan itu, lowongan yang
    sama akan ditolak berulang kali tiap run.
    """
    # Semua penjagaan flag dijalankan SEBELUM state dibaca atau ditulis, supaya
    # panggilan yang salah bentuk tidak meninggalkan jejak apa pun di state.
    if args.alasan is not None and not args.status:
        print(json.dumps({"ok": False, "code": "ALASAN_TANPA_STATUS",
                          "error": "--alasan cuma berlaku bersama --status. Tanpa "
                                   "--status alasannya tidak punya tempat disimpan."},
                         ensure_ascii=False), file=sys.stderr)
        return 1
    if args.status:
        alasan = (args.alasan or "").strip()
        if not alasan:
            print(json.dumps({"ok": False, "code": "ALASAN_WAJIB",
                              "error": f"--alasan wajib diisi kalau --status {args.status} "
                                       "dipakai. Status tanpa sebab bikin keputusan lama "
                                       "tidak bisa ditinjau ulang."},
                             ensure_ascii=False), file=sys.stderr)
            return 1
        if len(alasan) > ALASAN_MAKS:
            print(json.dumps({"ok": False, "code": "ALASAN_TERLALU_PANJANG",
                              "error": f"--alasan {len(alasan)} karakter, maksimal "
                                       f"{ALASAN_MAKS}. Ringkas jadi satu kalimat."},
                             ensure_ascii=False), file=sys.stderr)
            return 1

    state = load_state(args.state)
    semua = []
    for path in args.input:
        try:
            semua.extend(muat_lowongan(path))
        except (OSError, json.JSONDecodeError, PortalError) as e:
            print(json.dumps({"error": f"{path}: {e}"}), file=sys.stderr)
            return 1
    # SEMUA file dibaca dulu, baru state disentuh. Sampai 18 September 2026 tiap
    # file langsung masuk mark_seen di dalam loop, dan itu tidak bisa dipakai
    # lagi: deteksi harus melihat judul dan tanggal posting LAMA, sementara file
    # pertama yang sudah lewat mark_seen akan menimpanya untuk file berikutnya.
    # Perilaku lain tidak berubah, sebab save_state memang baru dipanggil di
    # ujung fungsi.
    total = len(semua)
    # Baris tanpa id dilewati oleh mark_seen, jadi selisih jumlah tidak akan
    # menunjukkannya. Dihitung terpisah supaya kelewatannya kelihatan.
    tanpa_kunci = sum(1 for j in semua if kunci_lowongan(j) is None)
    kunci_terbaca = [k for k in (kunci_lowongan(j) for j in semua) if k is not None]
    perubahan_iklan = deteksi_iklan_berubah(semua, state)
    kembar_input = kembar_di_input(semua)
    sebelum = len(state["seen"])
    state = mark_seen(semua, state)
    baru = len(state["seen"]) - sebelum
    dibangkitkan = bangkitkan_iklan_berubah(state, perubahan_iklan)

    naik, tetap = [], []
    if args.status:
        # mark_seen sudah jalan duluan, jadi identitas lowongan tercatat lebih
        # dulu dan tidak ada entri yang lahir cuma berisi status. naikkan_status
        # TIDAK PERNAH menurunkan, jadi yang sudah `ranked`, `dilamar`,
        # `dilewati`, atau `kedaluwarsa` tidak tersentuh, alasannya pun tidak
        # ditulis: alasan hanya sah untuk keputusan yang benar-benar diambil di
        # perintah ini.
        stempel = datetime.now().strftime("%Y-%m-%d %H:%M")
        naik, tetap, _ = naikkan_status(state, list(dict.fromkeys(kunci_terbaca)),
                                        args.status)
        for i in naik:
            state["seen"][i]["alasan"] = alasan
            state["seen"][i]["alasan_dicatat"] = stempel

    # Status akhir dibaca dari state SESUDAH semua penulisan, bukan ditebak.
    # Penting untuk `mark --status disaring`: entri yang barusan dibangkitkan
    # bisa langsung disaring lagi oleh perintah yang sama, dan laporannya harus
    # mengatakan itu apa adanya, bukan menampilkan kebangkitan yang tidak bertahan.
    for t in perubahan_iklan:
        t["status_sesudah"] = (state["seen"].get(t["id"]) or {}).get("status")
    # Dua sebab dihitung terpisah, sama seperti di `search`. Temuan
    # `judul+tanggal` masuk dua-duanya, jadi angkanya tidak boleh dijumlahkan.
    n_judul = sum(1 for t in perubahan_iklan if "judul" in t["sebab"])
    n_tanggal = sum(1 for t in perubahan_iklan if "tanggal" in t["sebab"])

    if args.dry_run:
        hasil = {"dry_run": True, "file": len(args.input),
                 "lowongan_dibaca": total, "akan_jadi_entri_baru": baru}
        if perubahan_iklan:
            hasil["judul_berubah"] = n_judul
            hasil["tanggal_bergeser"] = n_tanggal
            hasil["akan_dibangkitkan"] = len(dibangkitkan)
            hasil["judul_berubah_rincian"] = perubahan_iklan
        if args.status:
            hasil["dinaikkan_ke_status"] = {args.status: len(naik)}
            hasil["ditolak_karena_lebih_tinggi"] = len(tetap)
        if tanpa_kunci:
            hasil["dilewati_tanpa_kunci"] = tanpa_kunci
        if kembar_input:
            hasil["kembar_di_input"] = kembar_input
        print(json.dumps(hasil, ensure_ascii=False, indent=2))
        return 0

    save_state(state, args.state)
    hasil = {"ok": True, "file": len(args.input), "lowongan_dibaca": total,
             "entri_baru": baru, "total_di_state": len(state["seen"])}
    if perubahan_iklan:
        hasil["judul_berubah"] = n_judul
        hasil["tanggal_bergeser"] = n_tanggal
        hasil["dibangkitkan_dari_disaring"] = len(dibangkitkan)
        hasil["judul_berubah_rincian"] = perubahan_iklan
    if args.status:
        hasil["dinaikkan_ke_status"] = {args.status: len(naik)}
        hasil["ditolak_karena_lebih_tinggi"] = len(tetap)
        hasil["status_lama_dipertahankan"] = sorted(set(tetap))
        hasil["alasan"] = alasan
    if tanpa_kunci:
        hasil["dilewati_tanpa_kunci"] = tanpa_kunci
    if kembar_input:
        hasil["kembar_di_input"] = kembar_input
    print(json.dumps(hasil, ensure_ascii=False, indent=2))
    return 0


def cmd_health(args):
    """Cek portal masih hidup. Scraper busuk diam-diam: portal ganti markup,
    parser tetap sukses dengan hasil kosong atau field null."""
    report = []
    for portal in PORTALS.values():
        row = {"portal": portal.name, "status": "sehat", "catatan": []}
        try:
            # Portal yang punya pemeriksaan mentah sendiri (Kalibrr) memakainya:
            # satu halaman sapuan, lalu field kunci diperiksa sebelum diurai.
            # Catatannya ikut menurunkan status jadi degradasi.
            if hasattr(portal, "cek_sehat"):
                got, catatan_mentah = portal.cek_sehat()
                if catatan_mentah:
                    row["status"] = "degradasi"
                    row["catatan"].extend(catatan_mentah)
            else:
                got, _ = portal.search(portal.SENTINEL["query"],
                                       portal.SENTINEL["location"], 30, 5)
        except PortalError as e:
            row["status"] = "rusak"
            row["catatan"].append(f"query sentinel gagal: {e}")
            report.append(row)
            continue

        if not got:
            row["status"] = "rusak"
            row["catatan"].append("query sentinel mengembalikan nol hasil")
        else:
            if all(not j.get("company") for j in got):
                row["status"] = "degradasi"
                row["catatan"].append("field company kosong di semua hasil")
            if all(not j.get("posted") for j in got):
                row["status"] = "degradasi"
                row["catatan"].append("field tanggal kosong di semua hasil, filter umur tidak bisa jalan")
            if any("&amp;" in (j.get("title") or "") or "<" in (j.get("title") or "") for j in got):
                row["status"] = "degradasi"
                row["catatan"].append("markup mentah bocor ke judul")
            row["contoh"] = f"{got[0].get('title')} · {got[0].get('company')} · {got[0].get('posted')}"
        report.append(row)
        time.sleep(0.5)

    # Portal yang sengaja dimatikan tetap dilaporkan, supaya health tidak diam
    # soal portal yang dulu ada. Statusnya "nonaktif", bukan "rusak": tidak ada
    # yang perlu diperbaiki di sini.
    for nama, sebab in PORTAL_NONAKTIF.items():
        report.append({"portal": nama, "status": "nonaktif", "catatan": [sebab]})

    if args.format == "table":
        for r in report:
            mark = {"sehat": "OK  ", "degradasi": "WARN", "rusak": "GAGAL",
                    "diblokir": "BLOK", "nonaktif": "MATI"}[r["status"]]
            print(f"[{mark}] {r['portal']}")
            for c in r.get("catatan", []):
                print(f"        {c}")
            if r.get("contoh"):
                print(f"        contoh: {r['contoh']}")
    else:
        print(json.dumps({"health": report}, indent=2, ensure_ascii=False))
    return 0 if all(r["status"] in ("sehat", "diblokir", "nonaktif") for r in report) else 1


# --------------------------------------------------------------------------
# Papan lowongan: gabung hasil baru ke dashboard
# --------------------------------------------------------------------------

BOARD_PATH = os.path.join(REPO, "data", "outputs",
                          "career-hq", "dashboard.html")
# Baris baru setelah `>` dan sebelum `</script>` dibikin opsional saat MEMBACA.
# Blok pernah ditulis tangan tanpa baris baru itu, dan regex lama membuat
# `board-merge` gagal total di dashboard hasil editan tangan. Saat MENULIS,
# `tulis_papan` selalu mengembalikan bentuk bakunya, jadi blok yang menempel di
# satu baris tetap jadi tanda blok itu ditulis tangan.
BLOK_RE = re.compile(
    r'(<script type="application/json" id="job-data">\n?)(.*?)(\n?</script>)', re.S)


def baca_papan(path=BOARD_PATH):
    """(html, data, span) dari blok JSON di dashboard."""
    html = open(path, encoding="utf-8").read()
    m = BLOK_RE.search(html)
    if not m:
        raise PortalError("blok <script id=\"job-data\"> tidak ketemu di dashboard")
    data = json.loads(m.group(2).replace("<\\/", "</"))
    data.setdefault("jobs", [])
    return html, data, (m.start(2), m.end(2))


def tulis_papan(html, data, span, path=BOARD_PATH, oleh="board-merge"):
    """Tulis lewat file sementara lalu rename, supaya dashboard tidak pernah
    setengah jadi kalau proses mati di tengah penulisan.

    Pembungkus blok sekalian dinormalkan: `>` lalu baris baru lalu `{`, dan `}`
    lalu baris baru lalu `</script>`. Bentuk inilah yang selalu dihasilkan
    perintah ini, jadi blok yang menempel di satu baris adalah tanda blok itu
    ditulis tangan, bukan lewat board-merge. Persis begitu editan tangan
    1 September 2026 ketahuan.
    """
    blob = json.dumps(data, ensure_ascii=False, indent=2).replace("</", "<\\/")
    depan, belakang = html[:span[0]], html[span[1]:]
    if not depan.endswith("\n"):
        depan += "\n"
    if not belakang.startswith("\n"):
        belakang = "\n" + belakang
    baru = depan + blob + belakang
    tulis_papan_mentah(path, baru, oleh)


def tulis_papan_mentah(path, html, oleh):
    """Satu-satunya tempat file papan benar-benar ditimpa, dipakai tulis_papan,
    pulihkan_papan, dan board-restore. Sesudah file ditulis, isi blok #job-data
    disimpan sebagai versi sah terakhir (`job-data.sah.json`). Tanpa langkah
    itu hook jaga-job-data.py akan menganggap penulisan sah ini editan tangan
    lalu mengembalikannya. Kunci dipasang selama keduanya berlangsung, supaya
    hook dari tool call lain tidak membaca papan di antara dua langkah itu."""
    if papan_sidik is None:
        _tulis_file(path, html)
        return
    with papan_sidik.kunci_tulis(path):
        _tulis_file(path, html)
        try:
            papan_sidik.simpan_sidik(path, html, oleh)
        except ValueError as e:
            # Papan tanpa blok tidak pernah lolos baca_papan, jadi ini mestinya
            # mustahil. Kalau terjadi juga, OSError membuat pemanggil gagal keras.
            raise OSError("sidik jari blok #job-data gagal disimpan: %s" % e)


def _tulis_file(path, isi):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(isi)
    os.replace(tmp, path)


def _ambil(d, *nama):
    """Nilai pertama yang BENAR-BENAR ada di d. Beda dengan rantai `or`: angka 0
    dan string kosong tetap dihitung sebagai jawaban, bukan dilewati."""
    for n in nama:
        if isinstance(d, dict) and d.get(n) is not None:
            return d[n]
    return None


# Key meta lama yang isinya angka atau catatan PER RUN. Sejak 2 September 2026
# semuanya pindah ke blok `run_terakhir`. Kalau salinan lamanya dibiarkan duduk
# di meta atas, angka run 1 September akan menempel di papan selamanya, dan itu
# persis bug yang sedang ditutup. Key di luar daftar ini (misalnya "glints")
# disalin apa adanya karena bukan angka per run.
KUNCI_META_RUN = {
    "run", "tanggal", "sumber", "periode_hari", "days", "umur_maks",
    "portal", "portal_sehat", "portal_bermasalah", "kueri", "keyword",
    "area", "rentang_tanggal", "total_ditemukan", "total_baru_setelah_dedup",
    "dikeluarkan", "jd_diambil", "masuk_papan", "relevan", "diskor",
    "catatan_cakupan", "terlihat", "antre",
}

# Key meta yang pernah sah lalu jadi sampah. Blok #job-data hanya boleh ditulis
# board-merge, jadi key warisan tidak bisa dibuang dengan tangan dan akan menempel
# selamanya kalau tidak ada daftar seperti ini. Isinya sekarang cuma jejak Glints
# dari zaman portal itu masih dianggap jalur paste manual.
#
# `portal_bermasalah` SENGAJA tidak masuk daftar. Dia key yang sah dan hidup di
# `run_terakhir`, tertimpa sendiri oleh meta run berikutnya. Membuangnya di sini
# akan menghapus peringatan yang justru harus terbaca.
KUNCI_META_USANG = {"glints", "catatan_glints"}


def hitung_kumulatif(state, gabungan, id_papan=None):
    """Angka kumulatif SELALU dihitung ulang dari state dan dari isi papan, tidak
    pernah dijumlahkan dari input. Angka yang dihitung ulang tiap kali tidak bisa
    beku, dan pembekuan itulah yang bikin papan menampilkan 78 diskor dari 65
    yang ditemukan.

    `id_papan` adalah id yang akan didudukkan di papan oleh run yang sedang
    berjalan. Kenaikan statusnya baru dikerjakan BELAKANGAN oleh
    cmd_board_merge, jadi kalau angka ini dihitung apa adanya dari state, lowongan
    yang baru saja diskor masih terhitung antre. Pada run 2 September 2026 papan
    berbunyi 38 antre padahal 20, selisihnya persis 18 yang masuk papan run itu.
    Karena itu kenaikannya diproyeksikan di sini, di memori, tanpa menyentuh state
    asli. Aturan proyeksinya disamakan persis dengan naikkan_status: hanya
    menaikkan yang peringkatnya masih di bawah `ranked`, tidak pernah menurunkan
    apa pun, sehingga `disaring`, `dilamar`, `dilewati`, dan `kedaluwarsa` tetap
    utuh walaupun ikut duduk di papan.

    Tujuan proyeksinya dipilih per kartu, sama seperti cmd_board_merge: kartu
    ber-`mutu_skor` sementara diproyeksikan ke `dikira`, bukan ke `ranked`.
    Tanpa itu angka `antre` di kepala dashboard akan mengecil seolah-olah
    ratusan kartu berskor kira-kira sudah selesai dinilai, padahal JD-nya belum
    dibaca satu pun. Mutunya dibaca dari `gabungan`, isi papan run ini."""
    if isinstance(state, dict) and isinstance(state.get("seen"), dict):
        seen = state["seen"]
    else:
        seen = state or {}
    c = collections.Counter((v or {}).get("status", "new") for v in seen.values())
    terlihat = len(seen)

    sementara = {j.get("id") for j in (gabungan or [])
                 if j.get("id") and mutu_sementara(j)}
    # dict.fromkeys, bukan list apa adanya: id kembar di papan tidak boleh
    # menghitung satu lowongan dua kali.
    for i in dict.fromkeys(id_papan or []):
        tujuan = "dikira" if i in sementara else "ranked"
        target = peringkat(tujuan)
        entry = seen.get(i)
        if entry is None:
            # Belum ada di state, jadi cmd_board_merge akan membuatkan entrinya
            # sendiri (jaring pengaman B-02), berstatus sesuai mutu skornya.
            # Ikut menambah `terlihat`, bukan cuma memindahkan hitungan.
            terlihat += 1
            c[tujuan] += 1
            continue
        lama = (entry or {}).get("status", "new")
        if peringkat(lama) < target:
            c[lama] -= 1
            c[tujuan] += 1

    # `dikira` ikut dihitung ANTRE, bukan berdiri di luarnya. Kartu berskor
    # sementara memang sudah punya angka, tapi JD-nya belum dibaca, jadi dia
    # masih menunggu penilaian persis seperti kartu `new`. Mengeluarkannya dari
    # sini akan membuat kepala dashboard berbunyi antrean tinggal sedikit di
    # hari yang justru antreannya paling panjang. Angkanya juga disajikan
    # terpisah supaya kelihatan berapa bagian antrean yang sudah punya perkiraan.
    return {
        "terlihat": terlihat,
        "diskor": len(gabungan),
        "antre": c.get("new", 0) + c.get("baru", 0) + c.get("dikira", 0),
        "dikira": c.get("dikira", 0),
        "disaring": c.get("disaring", 0),
        "dilamar": c.get("dilamar", 0),
        "dilewati": c.get("dilewati", 0),
    }


def gabung_meta(meta_lama, meta_masuk, state, gabungan, baru, id_papan=None):
    """Susun meta papan dari meta file input plus hitungan ulang dari state.

    Kenapa ada: sampai 1 September 2026 board-merge cuma menyentuh
    meta.diperbarui dan meta.diskor, sisanya dibawa apa adanya dari papan lama.
    Karena mengedit blok #job-data dengan tangan dilarang total, field seperti
    total_ditemukan, kueri, dan catatan_cakupan tidak akan pernah berubah lagi.
    Papan pun menampilkan kalimat mustahil.

    Aturan yang dipegang:
    - Angka per run hidup di `run_terakhir`, diisi HANYA dari meta_masuk. Field
      yang tidak ada padanannya diisi None, bukan diwarisi dari run sebelumnya.
      Angka run lama yang menyamar jadi angka run baru persis bug ini.
    - Angka kumulatif dihitung dari state dan dari isi papan, tidak pernah dari
      input, dan memproyeksikan dulu kenaikan status yang akan dilakukan run ini
      lewat `id_papan`.
    - Key asing di meta lama disalin apa adanya, KECUALI yang terdaftar di
      KUNCI_META_USANG. Yang itu dibuang, sebab tidak ada jalan lain
      membersihkannya selain lewat merge.
    - Kalau meta_masuk kosong, `run_terakhir` tidak ditulis ulang sama sekali.
      Ini jalur mundur supaya file input lama tetap jalan.
    """
    hari_ini = datetime.now().strftime("%Y-%m-%d")
    lama = dict(meta_lama or {})

    for usang in KUNCI_META_USANG:
        lama.pop(usang, None)

    if not isinstance(meta_masuk, dict) or not meta_masuk:
        lama["diperbarui"] = hari_ini
        lama["kumulatif"] = hitung_kumulatif(state, gabungan, id_papan)
        return lama

    run = {
        "tanggal": _ambil(meta_masuk, "run", "tanggal") or hari_ini,
        "sumber": _ambil(meta_masuk, "sumber") or "search",
        "periode_hari": _ambil(meta_masuk, "periode_hari", "days", "umur_maks"),
        "portal": _ambil(meta_masuk, "portal", "portal_sehat"),
        "portal_bermasalah": _ambil(meta_masuk, "portal_bermasalah"),
        "kueri": _ambil(meta_masuk, "kueri", "keyword"),
        "area": _ambil(meta_masuk, "area"),
        "rentang_tanggal": _ambil(meta_masuk, "rentang_tanggal"),
        "ditemukan": _ambil(meta_masuk, "total_ditemukan",
                            "total_baru_setelah_dedup", "dikeluarkan"),
        "jd_diambil": _ambil(meta_masuk, "jd_diambil"),
        # Dihitung sendiri, bukan diambil dari input. Input bisa salah hitung,
        # papan tidak boleh ikut salah.
        "masuk_papan": len(baru or []),
        "catatan_cakupan": _ambil(meta_masuk, "catatan_cakupan"),
    }

    hasil = {
        "diperbarui": hari_ini,
        "run_terakhir": run,
        "kumulatif": hitung_kumulatif(state, gabungan, id_papan),
    }
    for k, v in lama.items():
        if k in hasil or k in KUNCI_META_RUN or k in KUNCI_META_USANG:
            continue
        hasil[k] = v
    return hasil


def normalkan_disaring(entri):
    """Samakan skema blok `disaring`. Papan memakai {pola, jumlah, catatan},
    file shortlist memakai {alasan, jumlah, contoh}. Kalau dipasang mentah,
    seluruh kartu "Yang disaring keluar" berubah jadi "undefined"."""
    keluar = []
    for f in entri or []:
        if not isinstance(f, dict):
            continue
        catatan = f.get("catatan")
        if not catatan:
            contoh = f.get("contoh") or []
            if isinstance(contoh, str):
                contoh = [contoh]
            if contoh:
                catatan = "Contoh: " + "; ".join(str(c) for c in contoh)
        keluar.append({
            "pola": f.get("pola") or f.get("alasan"),
            "jumlah": f.get("jumlah"),
            "catatan": catatan or "",
        })
    return keluar


def gabung_papan(lama, baru, status_map=None, catat_perubahan=None):
    """Gabung berdasarkan id. Lowongan lama TIDAK PERNAH hilang.

    Aturannya sama dengan penyaring di renderer supaya keduanya tidak pernah
    berbeda pendapat: data terbaru menang untuk skor dan isi, tapi `ditemukan`
    memakai tanggal paling awal sehingga lowongan lama tidak melompat ke batch
    hari berikutnya. `status` selalu diambil dari seen-jobs.json kalau ada, sebab
    di situlah centang "dilamar" dari dashboard ditulis.

    Skor yang berubah meninggalkan jejak. Sampai 1 September 2026 `update()` di
    bawah menimpa skor 80 dengan 55 tanpa bekas di mana pun kecuali file cadangan
    yang di-gitignore, jadi pertanyaan "dulu dia 80, kenapa sekarang 55" tidak
    bisa dijawab. Untuk sistem yang produk aslinya adalah PENILAIAN, kehilangan
    riwayat penilaian itu mahal. Selama ini jarang kejadian karena lowongan
    berstatus `new` terkubur, dan sejak kuburan itu dibuka penimpaan jadi rutin.

    `catat_perubahan` adalah list opsional. Kalau diberikan, perubahan skor yang
    lebih dari 10 poin dicatat ke situ supaya pemanggil bisa melaporkannya:
    selisih sebesar itu berarti entah JD-nya berubah atau penilaiannya tidak
    konsisten, dan dua-duanya perlu diketahui user.
    """
    hari_ini = datetime.now().strftime("%Y-%m-%d")
    urut, oleh = [], {}
    for j in list(lama) + list(baru):
        k = j.get("id") or f"{j.get('posisi')}|{j.get('perusahaan')}"
        if k in oleh:
            prev = oleh[k]
            gabung = dict(prev)

            # Skor dan verdict lama ditangkap SEBELUM penimpaan, karena sesudah
            # ini keduanya sudah tidak ada lagi di mana pun.
            skor_lama, skor_baru = prev.get("skor"), j.get("skor")
            verdict_lama = prev.get("verdict")

            gabung.update(j)

            # Tiga field jejak di bawah milik PAPAN, bukan milik file input, dan
            # karena itu ditulis SESUDAH update(), bukan sebelumnya. Kalau ditulis
            # sebelumnya, file input yang kebetulan membawa `skor_sebelumnya`
            # sendiri akan menimpanya, sehingga papan mencatat angka lain daripada
            # yang dilaporkan `skor_berubah`, dan papan itu yang salah. Nilai dari
            # input dibuang dulu, baru jejak yang sebenarnya ditulis. Jangan
            # dibalik lagi.
            for f in ("skor_sebelumnya", "verdict_sebelumnya", "diskor_pada"):
                if f in prev:
                    gabung[f] = prev[f]
                else:
                    gabung.pop(f, None)

            # Kalau skornya sama, tidak ada yang ditulis: field yang muncul tanpa
            # ada perubahan cuma bikin papan berisik.
            if (skor_lama is not None and skor_baru is not None
                    and skor_lama != skor_baru):
                gabung["skor_sebelumnya"] = skor_lama
                if verdict_lama is not None:
                    gabung["verdict_sebelumnya"] = verdict_lama
                gabung["diskor_pada"] = hari_ini
                selisih = skor_baru - skor_lama
                # Kartu LAMA yang mutunya sementara tidak dicatat sebagai
                # anomali. Perpindahan dari skor kira-kira ke skor penuh memang
                # seharusnya bergeser jauh, itu justru gunanya, jadi
                # mencatatnya cuma membuat alarm berbunyi tiap run sampai
                # alarmnya berhenti dipercaya. Jejaknya tidak hilang:
                # `skor_sebelumnya` di atas tetap ditulis seperti biasa.
                if (catat_perubahan is not None and abs(selisih) > 10
                        and not mutu_sementara(prev)):
                    catat_perubahan.append({
                        "id": j.get("id") or prev.get("id") or k,
                        "posisi": j.get("posisi") or prev.get("posisi"),
                        "perusahaan": j.get("perusahaan") or prev.get("perusahaan"),
                        "skor_lama": skor_lama,
                        "skor_baru": skor_baru,
                        "selisih": selisih,
                    })
            tgl = [t for t in (prev.get("ditemukan"), j.get("ditemukan")) if t]
            if tgl:
                gabung["ditemukan"] = min(tgl)
            urut[urut.index(prev)] = oleh[k] = gabung
        else:
            oleh[k] = j
            urut.append(j)
    if status_map:
        for j in urut:
            st = status_map.get(j.get("id"))
            if st in ("dilamar", "dilewati"):
                j["status"] = st
    return urut


def gagal_papan(pesan, **extra):
    """Satu-satunya pintu keluar untuk kegagalan board-merge: JSON rapi di stderr
    dan exit code bukan nol. Agent yang menjalankan perintah ini harus dapat
    pesan yang bisa dibaca dan dilaporkan apa adanya ke user, bukan traceback
    Python yang menggoda untuk ditambal sendiri."""
    payload = {"ok": False, "error": pesan}
    payload.update(extra)
    print(json.dumps(payload, ensure_ascii=False), file=sys.stderr)
    return 1


def cadangkan_papan(path, html):
    """Salin isi papan lama ke dashboard.backup-[YYYYMMDD-HHMMSS].html di folder
    yang sama, SEBELUM penulisan. Jadi selalu ada satu file utuh yang bisa dibuka
    user kalau hasil merge terasa aneh. File backup ini di-gitignore."""
    dasar = "%s.backup-%s" % (os.path.splitext(path)[0],
                              datetime.now().strftime("%Y%m%d-%H%M%S"))
    dst, n = dasar + ".html", 1
    while os.path.exists(dst):
        # Dua merge dalam detik yang sama tidak boleh saling menimpa cadangan.
        n += 1
        dst = "%s-%d.html" % (dasar, n)
    with open(dst, "w", encoding="utf-8") as f:
        f.write(html)
    return dst


def pulihkan_papan(path, html):
    """Kembalikan papan ke isi sebelum merge, lewat tmp+rename supaya utuh.
    Sidik jari ikut kembali ke blok lama, sebab blok lama itulah yang sah."""
    tulis_papan_mentah(path, html, "board-merge: dikembalikan ke isi semula")


def verifikasi_papan(path, harus):
    """Baca ulang papan dari DISK setelah ditulis, lalu cocokkan isinya dengan
    apa yang seharusnya ada. Kembalikan None kalau lolos, atau alasan kalau tidak.

    Menulis lalu percaya begitu saja adalah cara papan rusak tanpa ketahuan.
    Blok yang tidak lagi terbaca, JSON yang tidak valid, atau id yang menguap
    hanya kelihatan kalau file dibaca ulang."""
    try:
        _, cek, _ = baca_papan(path)
    except PortalError as e:
        return "blok #job-data tidak ketemu setelah penulisan: %s" % e
    except json.JSONDecodeError as e:
        return "blok #job-data bukan JSON valid setelah penulisan: %s" % e
    except OSError as e:
        return "dashboard tidak bisa dibaca ulang: %s" % e

    ada = cek.get("jobs", [])
    if len(ada) != len(harus):
        return ("jumlah lowongan tidak cocok: terbaca %d, seharusnya %d"
                % (len(ada), len(harus)))
    id_ada = {j.get("id") for j in ada}
    id_harus = {j.get("id") for j in harus}
    if id_ada != id_harus:
        return {"pesan": "kumpulan id tidak cocok",
                "hilang_setelah_tulis": sorted(str(i) for i in id_harus - id_ada)[:10],
                "muncul_tak_terduga": sorted(str(i) for i in id_ada - id_harus)[:10]}
    return None


def verifikasi_state(state_path, id_papan):
    """Baca ulang state DARI DISK setelah ditulis, lalu pastikan papan dan state
    sejalan. Kembalikan None kalau lolos, atau dict alasan kalau tidak.

    Sampai 1 September 2026 verifikasi board-merge hanya memeriksa PAPAN, jadi
    output tetap berbunyi "lolos" walaupun state tertinggal jauh. Agent diajari
    bahwa lolos berarti sukses, jadi kegagalan itu tidak pernah sampai ke user.
    Dua hal yang dianggap tidak sejalan: id papan yang tidak ada di state sama
    sekali, dan id papan yang statusnya masih `new` atau `baru` padahal duduk di
    papan berarti sudah diskor.
    """
    seen = load_state(state_path).get("seen", {})
    hilang, masih_new = [], []
    for i in id_papan:
        entry = seen.get(i)
        if entry is None:
            hilang.append(str(i))
        elif entry.get("status", "new") in ("new", "baru"):
            masih_new.append(str(i))
    if not hilang and not masih_new:
        return None
    alasan = {"pesan": "papan dan state tidak sejalan"}
    if hilang:
        # Dibatasi 10 contoh supaya laporan tidak membanjir, jumlah penuhnya
        # tetap ikut supaya besarnya masalah tidak mengecil di mata pembaca.
        alasan["tidak_ada_di_state"] = sorted(hilang)[:10]
        alasan["jumlah_tidak_ada_di_state"] = len(hilang)
    if masih_new:
        alasan["masih_new_di_state"] = sorted(masih_new)[:10]
        alasan["jumlah_masih_new"] = len(masih_new)
    return alasan


def lapor_perubahan_skor(perubahan):
    """Baris ringkas untuk mata manusia, satu baris per lowongan. Ditulis ke
    stderr supaya stdout tetap JSON utuh yang bisa dibaca agent tanpa tersedak."""
    if not perubahan:
        return
    print("Skor berubah lebih dari 10 poin:", file=sys.stderr)
    for p in perubahan:
        print("  %s di %s: %s -> %s (%+d)"
              % (p.get("posisi"), p.get("perusahaan"), p.get("skor_lama"),
                 p.get("skor_baru"), p.get("selisih")), file=sys.stderr)


def id_salah_bentuk(jobs):
    """Daftar id di `jobs` yang TIDAK berbentuk `portal:id`, siap dilaporkan.

    Bentuk sah: nama portal yang dikenal alat (aktif maupun nonaktif) persis
    huruf kecil, satu titik dua, lalu id tanpa spasi dan tanpa titik dua lagi.
    Itu bentuk kunci state (kunci_lowongan), jadi id lain tidak akan pernah
    cocok dengan state. Kartu tanpa id ikut dihitung salah, sebab dia juga tidak
    punya kunci state.

    TIDAK ADA yang dinormalkan di sini. Menambal id polos jadi `portal:id`
    berarti menebak portalnya, dan tebakan yang salah menulis kartu ke kunci
    lowongan lain. Menolak lebih murah daripada menebak.
    """
    portal_dikenal = set(PORTALS) | set(PORTAL_NONAKTIF)
    salah = []
    for j in jobs:
        if not isinstance(j, dict):
            salah.append("(bukan objek)")
            continue
        i = j.get("id")
        if isinstance(i, str):
            portal, titik, sisa = i.partition(":")
            if (titik and portal in portal_dikenal and sisa
                    and ":" not in sisa and not re.search(r"\s", sisa)):
                continue
            salah.append(i)
        else:
            salah.append("(tanpa id)" if i is None else repr(i))
    return salah


def cmd_board_merge(args):
    """Satu-satunya jalan sah untuk menulis blok #job-data.

    Kenapa dipagari seketat ini: pada run 1 September 2026 blok itu ditulis
    dengan TANGAN, bukan lewat perintah ini, dan laporan run-nya tetap mengaku
    memakai board-merge. Ketahuannya cuma dari bentuk pembungkus blok. Sekarang
    tiap penulisan dicadangkan dulu, lalu dibaca ulang dari disk dan dicocokkan.
    Kalau tidak cocok, papan dikembalikan ke isi semula dan perintah gagal keras,
    supaya dashboard tidak pernah ditinggalkan setengah jadi.

    Semua jalur gagal keluar lewat gagal_papan(): exit code bukan nol, pesan JSON
    di stderr, tanpa traceback.
    """
    try:
        lama_html, data, span = baca_papan(args.board)
    except FileNotFoundError:
        return gagal_papan("dashboard tidak ada: %s" % args.board)
    except OSError as e:
        return gagal_papan("dashboard tidak bisa dibaca: %s: %s" % (args.board, e))
    except PortalError as e:
        return gagal_papan(str(e), board=args.board)
    except json.JSONDecodeError as e:
        return gagal_papan("blok #job-data bukan JSON valid: %s" % e, board=args.board)

    sebelum = list(data.get("jobs", []))

    try:
        with open(args.input, encoding="utf-8") as f:
            masuk = json.load(f)
    except FileNotFoundError:
        return gagal_papan("file input tidak ada: %s" % args.input)
    except OSError as e:
        return gagal_papan("file input tidak bisa dibaca: %s: %s" % (args.input, e))
    except json.JSONDecodeError as e:
        return gagal_papan("file input bukan JSON valid: %s: %s" % (args.input, e))

    baru = masuk.get("jobs", masuk) if isinstance(masuk, dict) else masuk
    # Sejak 2 September 2026 file input bukan cuma sumber `jobs`. Blok `meta` dan
    # `disaring` ikut dibawa ke papan, karena itu satu-satunya jalan sah untuk
    # memperbaruinya sekarang blok #job-data tidak boleh disentuh tangan.
    meta_masuk = masuk.get("meta") if isinstance(masuk, dict) else None
    disaring_masuk = masuk.get("disaring") if isinstance(masuk, dict) else None
    if not isinstance(baru, list):
        return gagal_papan("input harus list lowongan atau objek dengan key 'jobs'",
                           input=args.input)

    # Bentuk id diperiksa SEBELUM apa pun ditulis, dan `--dry-run` menjalankan
    # pemeriksaan yang sama persis, supaya dry-run tidak pernah bilang lolos
    # untuk input yang akan ditolak di jalur nyata. Sampai 19 September 2026
    # yang menjaga ini cuma teks aturan, dan teks itu sudah gagal lebih dari
    # sekali, termasuk 24 kartu ber-id polos yang masih duduk di papan repo lain
    # dengan kembaran `portal:id` di state yang tetap `new`. Papan yang SUDAH
    # memuat id polos tidak disentuh, pagar ini cuma mencegah yang baru masuk.
    salah_bentuk = id_salah_bentuk(baru)
    if salah_bentuk:
        return gagal_papan(
            "%d dari %d kartu di file input ber-id bukan `portal:id`, board-merge "
            "dibatalkan dan papan TIDAK disentuh. Id polos tidak akan pernah cocok "
            "dengan state: alat akan membuat entri state yatim di kunci polos itu, "
            "lowongan aslinya tetap antre sebagai baru, dan centang \"dilamar\" di "
            "dashboard akan menulis ke kunci yang salah. Perbaiki id di file input "
            "jadi `portal:id` (contoh linkedin:4291234567) dari hasil search "
            "aslinya, jangan ditebak." % (len(salah_bentuk), len(baru)),
            code="ID_BUKAN_PORTAL_ID", jumlah_id_salah=len(salah_bentuk),
            contoh=salah_bentuk[:5], dry_run=bool(args.dry_run), input=args.input)

    state = load_state(args.state).get("seen", {})
    status_map = {k: v.get("status") for k, v in state.items()}

    skor_berubah = []
    gabungan = gabung_papan(sebelum, baru, status_map, skor_berubah)

    id_lama = {j.get("id") for j in sebelum}
    id_baru = {j.get("id") for j in baru}
    ditambah = len(id_baru - id_lama)
    diperbarui = len(id_baru & id_lama)

    # Pengaman terakhir: apa pun yang terjadi, jumlah lowongan tidak boleh
    # berkurang. Kalau berkurang, ada yang salah dan lebih baik batal.
    if len(gabungan) < len(sebelum):
        return gagal_papan("penggabungan justru mengurangi jumlah lowongan, dibatalkan",
                           sebelum=len(sebelum), sesudah=len(gabungan))

    data["jobs"] = gabungan

    # Papan dan state harus bergerak bersama. Apa pun yang duduk di papan berarti
    # sudah punya angka, jadi statusnya tidak boleh lagi `new`. Ini dikerjakan di
    # sini, bukan
    # lewat perintah terpisah, karena perintah terpisah bisa lupa dijalankan dan
    # kelupaannya tidak memunculkan error apa pun.
    #
    # Sejak 18 September 2026 tujuan statusnya dipilih PER KARTU, bukan satu
    # status untuk semua. Kartu berskor sementara naik ke `dikira`, bukan
    # `ranked`, sebab `ranked` berarti sudah dinilai dan akan membuang kartunya
    # dari antrean backlog sebelum JD-nya pernah dibaca.
    id_papan = [j.get("id") for j in gabungan if j.get("id")]
    id_dikira = [j.get("id") for j in gabungan
                 if j.get("id") and mutu_sementara(j)]
    id_penuh = [j.get("id") for j in gabungan
                if j.get("id") and not mutu_sementara(j)]

    # id_papan dihitung DI ATAS gabung_meta, bukan di bawahnya, karena kenaikan
    # statusnya sendiri baru dikerjakan jauh di bawah: tanpa dioper ke sini, meta
    # kumulatif lahir dari state yang belum tahu run ini menaikkan isi papan jadi
    # `ranked`, dan papan mengaku punya antrean 18 lebih panjang dari yang nyata.
    # Jangan pindahkan perhitungan ini kembali ke bawah.
    data["meta"] = gabung_meta(data.get("meta"), meta_masuk, state, gabungan, baru,
                               id_papan)

    # Blok `disaring` menggambarkan apa yang dibuang di RUN TERAKHIR, jadi kalau
    # file input membawanya, dia MENGGANTI yang lama, bukan menumpuk. Tanggal run
    # disimpan terpisah supaya renderer bisa memberi label jujur, bukan membiarkan
    # pembaca mengira angkanya berlaku untuk seluruh papan.
    if isinstance(disaring_masuk, list):
        data["disaring"] = normalkan_disaring(disaring_masuk)
        data["disaring_run"] = ((data["meta"].get("run_terakhir") or {}).get("tanggal")
                                or datetime.now().strftime("%Y-%m-%d"))

    if args.dry_run:
        # Ambangnya dipilih per kartu, sama persis dengan jalur nyata di bawah.
        # Kalau di sini semuanya dihitung memakai ambang `ranked`, kartu yang
        # sudah `dikira` akan dilaporkan "akan naik" padahal statusnya tidak
        # berubah, dan dry-run berhenti bisa dipakai memeriksa apa yang
        # sebenarnya akan terjadi.
        def _akan_naik(i, tujuan):
            return (i in state
                    and peringkat(state[i].get("status", "new")) < peringkat(tujuan))
        akan_naik_penuh = [i for i in id_penuh if _akan_naik(i, "ranked")]
        akan_naik_dikira = [i for i in id_dikira if _akan_naik(i, "dikira")]
        lapor_perubahan_skor(skor_berubah)
        print(json.dumps({"dry_run": True, "sebelum": len(sebelum),
                          "ditambah": ditambah, "diperbarui": diperbarui,
                          "sesudah": len(gabungan),
                          "status_akan_naik": len(akan_naik_penuh) + len(akan_naik_dikira),
                          "akan_naik_ke_ranked": len(akan_naik_penuh),
                          "akan_naik_ke_dikira": len(akan_naik_dikira),
                          "skor_berubah": skor_berubah},
                         ensure_ascii=False, indent=2))
        return 0

    try:
        cadangan = cadangkan_papan(args.board, lama_html)
    except OSError as e:
        return gagal_papan("gagal menulis file cadangan, penulisan dibatalkan: %s" % e,
                           board=args.board)

    try:
        tulis_papan(lama_html, data, span, args.board)
    except OSError as e:
        return gagal_papan("gagal menulis dashboard: %s" % e,
                           board=args.board, cadangan=cadangan)

    salah = verifikasi_papan(args.board, gabungan)
    if salah:
        try:
            pulihkan_papan(args.board, lama_html)
            pulih = True
        except OSError as e:
            pulih = "gagal: %s" % e
        return gagal_papan("verifikasi baca-ulang gagal, papan TIDAK diperbarui",
                           sebab=salah, dikembalikan_ke_isi_semula=pulih,
                           cadangan=cadangan, board=args.board)

    # Baca ulang state, jangan pakai salinan di atas. Server dashboard bisa
    # menulis centang "dilamar" kapan saja selama proses ini berjalan.
    st = load_state(args.state)
    seen_st = st.setdefault("seen", {})

    # Papan dan state harus bergerak bersama, dan urutan pemanggilan tidak boleh
    # jadi penentu benar atau tidaknya hasil. `naikkan_status` cuma bisa menaikkan
    # id yang SUDAH ADA di state, jadi kalau `mark` belum sempat jalan, lowongan
    # yang baru pertama kali diskor tidak akan pernah tersentuh. Entrinya dibuat
    # di sini, datanya diambil dari objek lowongan yang benar-benar masuk papan,
    # bukan ditebak. Duduk di papan berarti sudah diskor, jadi status awalnya
    # langsung `ranked`, KECUALI kartu berskor sementara yang lahir `dikira`
    # supaya dia tetap antre JD seperti kartu papan lain yang mutunya sementara.
    hari_ini = datetime.now().strftime("%Y-%m-%d")
    stempel = datetime.now().strftime("%Y-%m-%d %H:%M")
    dibuat = 0
    for j in gabungan:
        i = j.get("id")
        if not i or i in seen_st:
            continue
        seen_st[i] = {
            "title": j.get("posisi") or j.get("title"),
            "company": j.get("perusahaan") or j.get("company"),
            "url": j.get("url"),
            "portal": j.get("portal"),
            "posted": j.get("tanggal") or j.get("posted"),
            "first_seen": j.get("ditemukan") or hari_ini,
            "status": "dikira" if mutu_sementara(j) else "ranked",
            "status_diubah": stempel,
        }
        tutup = iso_date(j.get("tutup") or j.get("closes"))
        if tutup:
            seen_st[i]["closes"] = tutup
        dibuat += 1

    # Dua panggilan terpisah, bukan satu. Kartu berskor penuh naik ke `ranked`
    # seperti sebelumnya, kartu berskor sementara cuma sampai `dikira` supaya
    # tetap antre JD. Hasilnya digabung supaya angka laporan tidak ada yang
    # hilang, tapi dua angkanya juga dilaporkan terpisah: menjumlahkannya akan
    # menyembunyikan berapa kartu yang sebenarnya masih menunggu penilaian.
    naik_penuh, _, hilang_penuh = naikkan_status(st, id_penuh)
    naik_dikira, _, hilang_dikira = naikkan_status(st, id_dikira, "dikira")
    naik = naik_penuh + naik_dikira
    hilang = hilang_penuh + hilang_dikira
    if naik or dibuat:
        save_state(st, args.state)

    # Verifikasi kedua. Papan sudah lolos, sekarang giliran state, dibaca ulang
    # dari disk dan bukan dari salinan di memori.
    state_salah = verifikasi_state(args.state, id_papan)
    if state_salah:
        # JANGAN mengembalikan papan ke isi semula di sini. Papan sudah lolos
        # verifikasinya dan datanya mahal. Yang gagal cuma state, dan itu
        # diperbaiki dengan `status --backfill`, bukan dengan membuang hasil
        # merge. Jangan tambahkan pulihkan_papan() di blok ini.
        return gagal_papan(
            "papan sudah diperbarui dan benar, tapi state tertinggal. "
            "Jalankan `status --backfill` untuk menyusulkan, papan TIDAK dibatalkan",
            verifikasi="papan lolos, state tertinggal",
            sebab=state_salah,
            papan_dikembalikan=False,
            sebelum=len(sebelum), ditambah=ditambah, diperbarui=diperbarui,
            sesudah=len(gabungan), status_dinaikkan=len(naik),
            dinaikkan_ke_dikira=len(naik_dikira),
            dinaikkan_ke_ranked=len(naik_penuh),
            entri_state_dibuat=dibuat, cadangan=cadangan)

    lapor_perubahan_skor(skor_berubah)
    print(json.dumps({"ok": True, "sebelum": len(sebelum), "ditambah": ditambah,
                      "diperbarui": diperbarui, "sesudah": len(gabungan),
                      "status_dinaikkan": len(naik),
                      "dinaikkan_ke_dikira": len(naik_dikira),
                      "dinaikkan_ke_ranked": len(naik_penuh),
                      "entri_state_dibuat": dibuat,
                      "tidak_ada_di_state": len(hilang),
                      "skor_berubah": skor_berubah,
                      "cadangan": cadangan,
                      "verifikasi": "lolos"},
                     ensure_ascii=False, indent=2))
    return 0


def cmd_board_restore(args):
    """Kembalikan blok #job-data dari file papan lain, lewat jalur tulis sah.

    Kenapa ada: sampai 12 Oktober 2026 TASK 6 menyuruh `cp [cadangan]
    dashboard.html` untuk membatalkan merge yang salah. Sejak hook
    jaga-job-data.py memeriksa sidik jari blok sesudah tiap tool call, `cp`
    seperti itu langsung dianggap editan tangan dan bloknya dikembalikan lagi.
    Perintah ini menggantikannya, dengan dua beda yang disengaja:
      1. Yang diambil dari sumber cuma blok #job-data. HTML dan JS papan saat
         ini dibiarkan, jadi tab riset dan suntingan renderer sejak cadangan
         itu dibuat tidak ikut mundur.
      2. Papan saat ini dicadangkan dulu, ditulis, dibaca ulang, dicocokkan,
         dan sidik jarinya diperbarui, sama seperti board-merge.

    Sumbernya cadangan `dashboard.backup-*.html` buatan board-merge, atau papan
    lama dari git (`git show [hash]:[path] > file`). seen-jobs.json TIDAK
    disentuh: status yang sudah naik tetap naik, sebab status cuma boleh naik.
    """
    try:
        with open(args.dari, encoding="utf-8") as f:
            html_sumber = f.read()
    except OSError as e:
        return gagal_papan("file sumber tidak bisa dibaca: %s: %s" % (args.dari, e))
    m = BLOK_RE.search(html_sumber)
    if not m:
        return gagal_papan("file sumber tidak memuat blok #job-data", dari=args.dari)
    try:
        data_sumber = json.loads(m.group(2).replace("<\\/", "</"))
    except json.JSONDecodeError as e:
        return gagal_papan("blok #job-data di file sumber bukan JSON valid: %s" % e,
                           dari=args.dari)
    if not isinstance(data_sumber, dict) or not isinstance(data_sumber.get("jobs"), list):
        return gagal_papan("blok #job-data di file sumber tidak punya daftar `jobs`",
                           dari=args.dari)

    try:
        lama_html, data_lama, span = baca_papan(args.board)
    except FileNotFoundError:
        return gagal_papan("dashboard tidak ada: %s" % args.board)
    except OSError as e:
        return gagal_papan("dashboard tidak bisa dibaca: %s: %s" % (args.board, e))
    except PortalError as e:
        return gagal_papan(str(e), board=args.board)
    except json.JSONDecodeError as e:
        # Justru kasus yang paling butuh pemulihan, jadi jangan berhenti di sini.
        # Spannya diambil langsung dari regex.
        with open(args.board, encoding="utf-8") as f:
            lama_html = f.read()
        mb = BLOK_RE.search(lama_html)
        span, data_lama = (mb.start(2), mb.end(2)), {"jobs": []}

    id_lama = {j.get("id") for j in data_lama.get("jobs", [])}
    id_sumber = {j.get("id") for j in data_sumber["jobs"]}
    ringkas = {"sebelum": len(data_lama.get("jobs", [])),
               "sesudah": len(data_sumber["jobs"]),
               "hilang_dari_papan": len(id_lama - id_sumber),
               "kembali_ke_papan": len(id_sumber - id_lama),
               "dari": args.dari}
    if args.dry_run:
        print(json.dumps(dict(ringkas, dry_run=True), ensure_ascii=False, indent=2))
        return 0

    try:
        cadangan = cadangkan_papan(args.board, lama_html)
    except OSError as e:
        return gagal_papan("gagal menulis file cadangan, pemulihan dibatalkan: %s" % e,
                           board=args.board)
    try:
        tulis_papan(lama_html, data_sumber, span, args.board, oleh="board-restore")
    except OSError as e:
        return gagal_papan("gagal menulis dashboard: %s" % e,
                           board=args.board, cadangan=cadangan)
    salah = verifikasi_papan(args.board, data_sumber["jobs"])
    if salah:
        try:
            pulihkan_papan(args.board, lama_html)
            pulih = True
        except OSError as e:
            pulih = "gagal: %s" % e
        return gagal_papan("verifikasi baca-ulang gagal, papan TIDAK dipulihkan",
                           sebab=salah, dikembalikan_ke_isi_semula=pulih,
                           cadangan=cadangan, board=args.board)
    print(json.dumps(dict(ringkas, ok=True, cadangan=cadangan, verifikasi="lolos"),
                     ensure_ascii=False, indent=2))
    return 0


UI_VERSION_RE = re.compile(r"<!--\s*INGPO-LOKER-UI-VERSION:\s*([^\s]+)\s*-->")
TABS_REGION_RE = re.compile(
    r"(<!--\s*USER-TABS-START\s*-->)(.*?)(<!--\s*USER-TABS-END\s*-->)", re.S)
RESEARCH_REGION_RE = re.compile(
    r"(<!--\s*USER-RESEARCH-START\s*-->)(.*?)(<!--\s*USER-RESEARCH-END\s*-->)", re.S)


def _versi_ui(html):
    m = UI_VERSION_RE.search(html or "")
    return m.group(1).strip() if m else None


def cmd_board_init(args):
    """Siapkan dashboard Career HQ awal dari templates-app/dashboard.template.html.
    Tidak menimpa dashboard yang sudah ada kecuali --force (tetap dibackup dulu)."""
    tpl_path = args.template
    board_path = args.board
    if not os.path.isfile(tpl_path):
        return gagal_papan("template dashboard tidak ditemukan: %s" % tpl_path)
    if os.path.isfile(board_path) and not args.force:
        print(json.dumps({
            "ok": True,
            "aksi": "sudah_ada",
            "board": board_path,
            "catatan": "dashboard sudah ada dan tidak ditimpa (pakai --force kalau memang ingin reset)",
        }, ensure_ascii=False, indent=2))
        return 0
    try:
        html = open(tpl_path, encoding="utf-8").read()
    except OSError as e:
        return gagal_papan("template dashboard tidak bisa dibaca: %s" % e)
    m = BLOK_RE.search(html)
    if not m:
        return gagal_papan("template dashboard tidak memuat blok #job-data")
    if args.nama:
        data = json.loads(m.group(2).replace("<\\/", "</"))
        data.setdefault("meta", {})["nama_kandidat"] = args.nama.strip()
        blob = json.dumps(data, ensure_ascii=False, indent=2).replace("</", "<\\/")
        html = html[:m.start(2)] + blob + html[m.end(2):]
    cadangan = None
    if os.path.isfile(board_path):
        try:
            cadangan = cadangkan_papan(board_path, open(board_path, encoding="utf-8").read())
        except OSError as e:
            return gagal_papan("gagal mencadangkan dashboard lama: %s" % e)
    try:
        tulis_papan_mentah(board_path, html, oleh="board-init")
    except OSError as e:
        return gagal_papan("gagal menulis dashboard awal: %s" % e)
    print(json.dumps({
        "ok": True,
        "aksi": "dibuat",
        "board": board_path,
        "versi_ui": _versi_ui(html),
        "cadangan": cadangan,
    }, ensure_ascii=False, indent=2))
    return 0


def cmd_board_upgrade_ui(args):
    """Perbarui cangkang HTML/CSS/JS dashboard user ke template terbaru sambil
    menjaga blok #job-data (verified sha256) dan seluruh tab + arsip riset
    perusahaan tetap 100% utuh."""
    board_path = args.board
    tpl_path = args.template
    if not os.path.isfile(board_path):
        return gagal_papan("dashboard tidak ada: %s" % board_path)
    if not os.path.isfile(tpl_path):
        return gagal_papan("template dashboard tidak ada: %s" % tpl_path)

    try:
        lama_html = open(board_path, encoding="utf-8").read()
        tpl_html = open(tpl_path, encoding="utf-8").read()
    except OSError as e:
        return gagal_papan("gagal membaca dashboard atau template: %s" % e)

    v_lama = _versi_ui(lama_html)
    v_baru = _versi_ui(tpl_html)
    if v_lama and v_baru and v_lama == v_baru and not args.force:
        print(json.dumps({
            "ok": True,
            "aksi": "sudah_terbaru",
            "versi_ui": v_baru,
            "board": board_path,
        }, ensure_ascii=False, indent=2))
        return 0

    m_lama = BLOK_RE.search(lama_html)
    m_tpl = BLOK_RE.search(tpl_html)
    if not m_lama:
        return gagal_papan("dashboard lama tidak memuat blok #job-data")
    if not m_tpl:
        return gagal_papan("template baru tidak memuat blok #job-data")

    blok_lama = m_lama.group(2)
    try:
        data_lama = json.loads(blok_lama.replace("<\\/", "</"))
    except json.JSONDecodeError as e:
        return gagal_papan("blok #job-data dashboard lama bukan JSON valid: %s" % e)
    if not isinstance(data_lama, dict):
        return gagal_papan("blok #job-data dashboard lama bukan objek JSON")

    import hashlib
    sha_sebelum = hashlib.sha256(blok_lama.encode("utf-8")).hexdigest()

    # Mulai dari cangkang HTML template terbaru, lalu sisipkan:
    # 1) blok #job-data persis milik user,
    # 2) tab riset milik user (antara USER-TABS-START/END),
    # 3) seluruh section arsip riset milik user (antara USER-RESEARCH-START/END).
    baru_html = (
        tpl_html[:m_tpl.start(1)]
        + '<script type="application/json" id="job-data">\n'
        + blok_lama
        + "\n</script>"
        + tpl_html[m_tpl.end(3):]
    )

    tabs_dipindah = False
    mt_lama = TABS_REGION_RE.search(lama_html)
    mt_baru = TABS_REGION_RE.search(baru_html)
    if mt_lama and mt_baru:
        baru_html = (
            baru_html[:mt_baru.start(2)]
            + mt_lama.group(2)
            + baru_html[mt_baru.end(2):]
        )
        tabs_dipindah = True

    riset_dipindah = False
    mr_lama = RESEARCH_REGION_RE.search(lama_html)
    mr_baru = RESEARCH_REGION_RE.search(baru_html)
    if mr_lama and mr_baru:
        baru_html = (
            baru_html[:mr_baru.start(2)]
            + mr_lama.group(2)
            + baru_html[mr_baru.end(2):]
        )
        riset_dipindah = True

    if args.dry_run:
        print(json.dumps({
            "ok": True,
            "dry_run": True,
            "versi_lama": v_lama,
            "versi_baru": v_baru,
            "jumlah_lowongan": len(data_lama.get("jobs", [])),
            "tabs_dipindah": tabs_dipindah,
            "riset_dipindah": riset_dipindah,
        }, ensure_ascii=False, indent=2))
        return 0

    try:
        cadangan = cadangkan_papan(board_path, lama_html)
    except OSError as e:
        return gagal_papan("gagal mencadangkan dashboard sebelum upgrade UI: %s" % e)

    try:
        tulis_papan_mentah(board_path, baru_html, oleh="board-upgrade-ui")
        cek_html = open(board_path, encoding="utf-8").read()
    except OSError as e:
        try:
            pulihkan_papan(board_path, lama_html)
        except OSError:
            pass
        return gagal_papan("gagal menulis upgrade UI: %s" % e, cadangan=cadangan)

    m_cek = BLOK_RE.search(cek_html)
    sha_sesudah = hashlib.sha256(m_cek.group(2).encode("utf-8")).hexdigest() if m_cek else None
    tabs_ok = (not tabs_dipindah) or (
        TABS_REGION_RE.search(cek_html) is not None
        and TABS_REGION_RE.search(cek_html).group(2) == mt_lama.group(2)
    )
    riset_ok = (not riset_dipindah) or (
        RESEARCH_REGION_RE.search(cek_html) is not None
        and RESEARCH_REGION_RE.search(cek_html).group(2) == mr_lama.group(2)
    )

    if sha_sesudah != sha_sebelum or not tabs_ok or not riset_ok:
        try:
            pulihkan_papan(board_path, lama_html)
            pulih = True
        except OSError as e:
            pulih = "gagal: %s" % e
        return gagal_papan(
            "verifikasi upgrade UI gagal, dashboard dikembalikan ke isi semula",
            sha_cocok=(sha_sesudah == sha_sebelum),
            tabs_ok=tabs_ok,
            riset_ok=riset_ok,
            dikembalikan_ke_isi_semula=pulih,
            cadangan=cadangan,
        )

    print(json.dumps({
        "ok": True,
        "aksi": "diperbarui",
        "versi_lama": v_lama,
        "versi_baru": v_baru,
        "sha256_job_data": sha_sesudah[:12],
        "jumlah_lowongan": len(data_lama.get("jobs", [])),
        "tabs_dipindah": tabs_dipindah,
        "riset_dipindah": riset_dipindah,
        "cadangan": cadangan,
        "verifikasi": "lolos",
    }, ensure_ascii=False, indent=2))
    return 0


STATUS_BOLEH_DIARSIPKAN = ("disaring", "kedaluwarsa")


def pilah_arsip(seen, ambang_hari, hari_ini=None):
    """(tinggal, pindah). Tidak menyentuh file, tidak mengubah `seen`.

    Entri layak pindah kalau DUA syarat terpenuhi sekaligus:
      1. statusnya ada di STATUS_BOLEH_DIARSIPKAN, dan
      2. umur `first_seen` lebih dari `ambang_hari` hari kalender.

    Status di luar daftar itu TIDAK PERNAH dipindah, seberapa tua pun.
    `ranked` duduk di papan, dan memindahkannya akan memecah invarian papan.
    `dilamar` dan `dilewati` adalah keputusanmu sendiri dan tidak boleh
    hilang dari state utama. `new` masih antre dinilai.

    Entri yang `first_seen`-nya hilang atau tidak terbaca TIDAK PERNAH
    dipindah. Umur yang tidak diketahui bukan alasan membuang.

    Umur dihitung dari `first_seen`, BUKAN dari `posted`. `posted` adalah
    tanggal portal memasang lowongan, `first_seen` adalah kapan alat ini
    melihatnya, dan yang relevan untuk rotasi adalah yang kedua.

    Ambangnya LEBIH BESAR, bukan lebih besar atau sama dengan: umur tepat
    `ambang_hari` hari masih tinggal.

    Konsekuensi yang diterima sadar, bukan disembunyikan: entri yang keluar
    dari state utama TIDAK lagi ikut memblokir hasil pencarian. Lowongan yang
    umurnya sudah melewati ambang tapi masih terpasang di portal akan muncul
    lagi sebagai baru. Itu harga yang diterima, sebab lowongan seumur itu
    praktis selalu sudah dicabut.

    `hari_ini` boleh disuntik untuk pengujian. Kalau None, dipakai tanggal
    lokal hari ini.
    """
    if hari_ini is None:
        hari_ini = datetime.now().date()
    tinggal, pindah = {}, {}
    for kunci, entri in seen.items():
        if not isinstance(entri, dict) or entri.get("status") not in STATUS_BOLEH_DIARSIPKAN:
            tinggal[kunci] = entri
            continue
        iso = iso_date(entri.get("first_seen"))
        umur = None
        if iso:
            try:
                umur = (hari_ini - datetime.strptime(iso, "%Y-%m-%d").date()).days
            except ValueError:
                # Bentuknya benar tapi tanggalnya tidak ada di kalender
                # ("2026-13-45"). Umur tidak diketahui, jadi entri tetap tinggal.
                umur = None
        if umur is not None and umur > ambang_hari:
            pindah[kunci] = entri
        else:
            tinggal[kunci] = entri
    return tinggal, pindah


def cadangkan_state(path):
    """Salin state ke seen-jobs.backup-[YYYYMMDD-HHMMSS].json di folder yang
    sama, SEBELUM penulisan apa pun. Kembalikan jalur cadangan, atau None kalau
    state-nya memang belum ada.

    Pola namanya sengaja mengikuti `cadangkan_papan` dan sudah terdaftar di
    .gitignore, jadi cadangan tidak pernah ikut ter-commit dan tidak perlu pola
    baru. Dua pemangkasan di detik yang sama tidak boleh saling menimpa
    cadangan, karena itu ada penomoran di belakang.
    """
    if not os.path.exists(path):
        return None
    dasar = "%s.backup-%s" % (os.path.splitext(path)[0],
                              datetime.now().strftime("%Y%m%d-%H%M%S"))
    dst, n = dasar + ".json", 1
    while os.path.exists(dst):
        n += 1
        dst = "%s-%d.json" % (dasar, n)
    with open(path, "rb") as src, open(dst, "wb") as f:
        f.write(src.read())
    return dst


def baca_arsip(path):
    """Baca arsip apa adanya. Arsip yang belum ada dianggap kosong, arsip yang
    RUSAK melempar PortalError.

    Sengaja TIDAK memakai `load_state`. load_state memaafkan file rusak dengan
    mengembalikan {"seen": {}}, dan pemaafan itu di sini berarti seluruh isi
    arsip lama ditimpa diam diam pada penulisan berikutnya. Arsip adalah satu
    satunya tempat entri itu tinggal sesudah keluar dari state utama, jadi
    kegagalan membacanya harus berisik, bukan sopan.
    """
    if not os.path.exists(path):
        return {"seen": {}}
    try:
        with open(path, encoding="utf-8") as f:
            arsip = json.load(f)
    except (OSError, ValueError) as e:
        raise PortalError("arsip %s tidak terbaca (%s). Tidak ada yang ditulis, "
                          "state utama tidak disentuh" % (path, e))
    if not isinstance(arsip, dict) or not isinstance(arsip.get("seen", {}), dict):
        raise PortalError("arsip %s bentuknya bukan {\"seen\": {...}}. Tidak ada "
                          "yang ditulis, state utama tidak disentuh" % path)
    arsip.setdefault("seen", {})
    return arsip


def gabung_arsip(pindah, path):
    """Tambahkan `pindah` ke arsip yang sudah ada, tulis lewat file sementara
    lalu rename. MENGGABUNG, tidak pernah menimpa, sebab arsip adalah satu
    satunya tempat entri itu tinggal sesudah keluar dari state utama.
    Kembalikan (jumlah_sebelum, jumlah_sesudah).

    Kunci lama yang datang lagi ditimpa oleh versi terbaru, dan itu memang yang
    diinginkan: catatan terbaru tentang lowongan yang sama lebih berguna
    daripada catatan lama. Yang tidak boleh terjadi adalah kunci lain ikut
    lenyap, dan itulah sebabnya arsip lama dibaca dulu, bukan ditimpa.
    """
    arsip = baca_arsip(path)
    sebelum = len(arsip["seen"])
    arsip["seen"].update(pindah)
    sesudah = len(arsip["seen"])
    induk = os.path.dirname(path)
    if induk:
        os.makedirs(induk, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(arsip, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, path)
    return sebelum, sesudah


def jalankan_pangkas(args, state, id_papan, papan_terbaca, sebab_papan=""):
    """Pindahkan entri basi dari state ke arsip. Kembalikan dict laporan, atau
    None kalau pemangkasan ditolak atau gagal dan pemanggil harus keluar dengan
    kode error.

    `state` diubah DI TEMPAT kalau pemangkasan benar benar terjadi, supaya
    ringkasan sesudahnya dihitung dari isi yang sama dengan yang ditulis.

    URUTAN PENULISANNYA DISENGAJA DAN TIDAK BOLEH DIBALIK:
    cadangan dulu, arsip kedua, state terakhir, lalu kedua file dibaca ulang
    dari disk dan jumlahnya dicocokkan. Kalau state ditulis lebih dulu lalu
    penulisan arsip gagal, entri itu lenyap dari dua duanya dan tidak ada
    tempat lain untuk mencarinya.

    PAPAN WAJIB TERBACA. Penjagaan "id yang duduk di papan tidak boleh keluar
    dari state" bergantung penuh pada daftar id papan. Kalau papannya tidak
    terbaca, daftar itu kosong dan penjagaannya mati tanpa suara, sementara
    laporannya tetap terlihat sehat. Pagar yang kelihatan berdiri padahal tidak
    menahan apa apa lebih berbahaya daripada tidak ada pagar, jadi jalur ini
    MENOLAK jalan. `--dry-run` ikut menolak, sebab angka yang dilaporkannya
    akan bohong. `status` biasa dan `--backfill` tidak terpengaruh, keduanya
    tetap boleh jalan dengan papan yang tidak terbaca.

    Konsekuensi yang diterima sadar: entri yang sudah pindah ke arsip TIDAK
    lagi ikut memblokir hasil pencarian, jadi lowongan yang lebih tua dari
    ambang tapi masih terpasang di portal bisa muncul lagi sebagai baru.
    Lowongan seumur itu praktis selalu sudah dicabut.
    """
    # Langkah 0. Tolak sebelum apa pun dihitung atau ditulis.
    if not papan_terbaca:
        print(json.dumps(
            {"ok": False, "pangkas": "DITOLAK, PAPAN TIDAK TERBACA",
             "papan": args.board,
             "sebab": sebab_papan or "papan tidak bisa dibaca",
             "penjelasan": ("pemangkasan tidak bisa dijamin aman tanpa daftar id papan. "
                            "Entri yang sedang duduk di papan WAJIB ditahan di state, dan "
                            "tanpa papan alat ini tidak tahu id mana saja itu"),
             "dry_run": bool(args.dry_run),
             "state_disentuh": False, "file_dibuat": []},
            ensure_ascii=False, indent=2), file=sys.stderr)
        return None

    seen = state.get("seen", {})
    jumlah_awal = len(seen)
    tinggal, pindah = pilah_arsip(seen, args.umur_arsip)

    # Penjagaan tambahan di luar pemilah murni: apa pun yang sedang duduk di
    # papan tidak boleh keluar dari state, sebab `verifikasi_state` menganggap
    # id papan yang tidak ada di state sebagai kegagalan keras. Kasus nyatanya
    # ada: lowongan yang sudah terlanjur diskor lalu ditandai `kedaluwarsa`
    # tetap terpasang di papan. Daftar ini dijamin sudah terbaca, sebab papan
    # yang tidak terbaca ditolak di Langkah 0 dan tidak pernah sampai ke sini.
    di_papan = set(id_papan)
    ditahan = []
    for kunci in list(pindah):
        if kunci in di_papan:
            ditahan.append(kunci)
            tinggal[kunci] = pindah.pop(kunci)

    # Penjagaan kedua: entri yang tanggal tutupnya belum lewat (Kalibrr) tetap
    # tinggal, setua apa pun `first_seen`-nya. Lowongan seperti itu masih
    # dipasang portal, jadi kalau entrinya keluar dari state, sapuan berikutnya
    # menemukannya lagi sebagai baru dan keputusan `disaring` lama hilang.
    # Alasan "lowongan setua itu praktis sudah dicabut" di atas tidak berlaku
    # untuk lowongan yang tanggal tutupnya sendiri bilang belum.
    masih_buka = []
    for kunci in list(pindah):
        if keadaan_tutup((pindah[kunci] or {}).get("closes")) == "buka":
            masih_buka.append(kunci)
            tinggal[kunci] = pindah.pop(kunci)

    lapor = {"ambang_hari": args.umur_arsip, "dry_run": bool(args.dry_run),
             "arsip": args.arsip, "dipindah": len(pindah),
             "per_status": dict(collections.Counter(
                 e.get("status") for e in pindah.values())),
             "ditahan_karena_di_papan": len(ditahan),
             "ditahan_karena_masih_buka": len(masih_buka)}
    if ditahan:
        lapor["contoh_ditahan"] = sorted(ditahan)[:10]
    if masih_buka:
        lapor["contoh_ditahan_masih_buka"] = sorted(masih_buka)[:10]

    # Langkah 1. Tidak ada yang layak pindah berarti selesai, tanpa cadangan,
    # tanpa file arsip yang lahir cuma untuk jadi kosong.
    if not pindah:
        lapor["cadangan"] = None
        return lapor

    # Langkah 2. Dry run berhenti di sini. Tidak ada file yang ditulis,
    # disalin, atau dibuat.
    if args.dry_run:
        lapor["cadangan"] = None
        return lapor

    # Langkah 3. Cadangan state SEBELUM apa pun disentuh.
    cadangan = cadangkan_state(args.state)
    lapor["cadangan"] = cadangan

    # Langkah 4. Arsip lebih dulu. Gagal di sini berarti berhenti total dan
    # state utama tidak disentuh sama sekali.
    try:
        arsip_sebelum, arsip_sesudah = gabung_arsip(pindah, args.arsip)
    except (OSError, PortalError) as e:
        print(json.dumps({"ok": False, "pangkas": "GAGAL MENULIS ARSIP",
                          "sebab": str(e), "cadangan": cadangan,
                          "state_disentuh": False},
                         ensure_ascii=False, indent=2), file=sys.stderr)
        return None
    lapor["arsip_sebelum"] = arsip_sebelum
    lapor["arsip_sesudah"] = arsip_sesudah

    # Langkah 5. Baru state.
    state["seen"] = tinggal
    save_state(state, args.state)

    # Langkah 6. Baca ulang KEDUA file dari disk, jangan percaya salinan di
    # memori, lalu cocokkan jumlahnya.
    salah = []
    st_disk = load_state(args.state).get("seen", {})
    try:
        ar_disk = baca_arsip(args.arsip)["seen"]
    except PortalError as e:
        ar_disk = {}
        salah.append("arsip tidak terbaca sesudah ditulis: %s" % e)
    if len(st_disk) + len(pindah) != jumlah_awal:
        salah.append("jumlah tidak kekal: state sesudah %d + dipindah %d != state sebelum %d"
                     % (len(st_disk), len(pindah), jumlah_awal))
    hilang = [k for k in pindah if k not in ar_disk]
    if hilang:
        salah.append("%d entri dipindah tapi tidak ada di arsip, contoh: %s"
                     % (len(hilang), sorted(hilang)[:10]))
    tertinggal = [k for k in pindah if k in st_disk]
    if tertinggal:
        salah.append("%d entri seharusnya pindah tapi masih ada di state, contoh: %s"
                     % (len(tertinggal), sorted(tertinggal)[:10]))
    if salah:
        print(json.dumps({"ok": False, "pangkas": "GAGAL VERIFIKASI",
                          "sebab": salah, "cadangan": cadangan,
                          "state": args.state, "arsip": args.arsip,
                          "pulihkan": "salin cadangan kembali ke %s" % args.state},
                         ensure_ascii=False, indent=2), file=sys.stderr)
        return None
    lapor["verifikasi"] = "lolos"
    return lapor


def cmd_status(args):
    """Ringkasan state dedup, empat angka terpisah, plus dua operasi opsional.

    Tanpa flag apa pun perintah ini hanya membaca. Dua flag yang menulis:
    `--backfill` menaikkan lowongan yang sudah duduk di papan tapi statusnya
    masih `new`, tujuannya mengikuti `mutu_skor` kartu di papan: `ranked` untuk
    kartu berskor penuh, `dikira` untuk kartu berskor sementara. Entri yang sudah
    `dikira` tidak disentuh sama sekali, sebab JD-nya belum dibaca. `--pangkas`
    memindahkan entri basi ke
    seen-jobs-arsip.json lewat `jalankan_pangkas`. Keduanya tunduk pada
    `--dry-run` yang sama. Dashboard tidak pernah ditulis oleh perintah ini,
    hanya dibaca untuk tahu id mana yang ada di papan berikut mutu skornya.
    Papan yang tidak terbaca cuma jadi catatan buat `status` biasa, tapi
    membatalkan `--backfill` dan `--pangkas` sepenuhnya: yang pertama butuh mutu
    kartu untuk memilih tujuan status, yang kedua butuh daftar id untuk menahan
    entri yang duduk di papan, dan dua-duanya tidak boleh ditebak.
    """
    state = load_state(args.state)
    sebelum = ringkas_status(state.get("seen", {}))

    out = {"state": args.state, "sebelum": sebelum}
    id_papan = []
    # Mutu skor tiap kartu papan, dibaca sekalian dengan id-nya. Ini yang
    # menentukan tujuan backfill, BUKAN status entri di state: kartu yang justru
    # perlu di-backfill adalah yang statusnya masih `new`, dan status `new` tidak
    # menyimpan jejak apa pun tentang mutu skornya.
    mutu_papan = {}
    papan_terbaca, sebab_papan = False, ""
    try:
        _, data, _ = baca_papan(args.board)
        id_papan = [j.get("id") for j in data.get("jobs", []) if j.get("id")]
        mutu_papan = {j.get("id"): ("sementara" if mutu_sementara(j) else "penuh")
                      for j in data.get("jobs", []) if j.get("id")}
        out["di_papan"] = len(id_papan)
        papan_terbaca = True
    except (OSError, PortalError, ValueError) as e:
        # Papan tidak terbaca bukan alasan menggagalkan `status` biasa. Sejak
        # 18 September 2026 `--backfill` IKUT menolak jalan, sebab tujuan
        # statusnya sekarang dibaca dari mutu kartu di papan, dan menebaknya
        # berarti berisiko menaikkan kartu berskor sementara jadi `ranked`.
        # Hanya `--pangkas` yang sejak dulu menolak jalan.
        sebab_papan = str(e)
        out["papan"] = f"tidak terbaca: {e}"

    if args.backfill:
        # Tujuan status ditentukan MUTU KARTU DI PAPAN, bukan status entri di
        # state. Sampai 18 September 2026 penjaganya membaca status entri, dan
        # itu meninggalkan lubang persis di jalur yang paling sering memakai
        # perintah ini: pada kegagalan "papan lolos, state tertinggal", kartu
        # bermutu sementara masih berstatus `new` di state, jadi penjaganya tidak
        # mengenalinya dan menaikkannya jadi `ranked`. Kartu itu lalu terkubur
        # dengan angka tebakan sebagai vonis akhir, bentuk kerusakan yang sama
        # dengan bug 769 lowongan terkubur. Status `new` memang tidak menyimpan
        # jejak mutu skor apa pun, jadi jawabannya cuma ada di papan.
        out["dry_run"] = bool(args.dry_run)
        if not papan_terbaca:
            # Menebak DILARANG. Tanpa papan, mutu tiap kartu tidak diketahui, dan
            # menaikkan semuanya jadi `ranked` adalah persis kerusakan di atas.
            # Lebih baik tidak mengerjakan apa-apa lalu mengatakannya.
            out["dinaikkan"] = 0
            out["dinaikkan_ke_dikira"] = 0
            out["dilewati_karena_dikira"] = 0
            out["tidak_ada_di_state"] = 0
            out["backfill_dilewati"] = (
                "papan tidak terbaca, jadi mutu skor tiap kartu tidak bisa dibaca "
                "dan tujuan status tidak boleh ditebak: %s" % sebab_papan)
        else:
            seen_sekarang = state.get("seen", {})
            id_ke_dikira, id_ke_ranked, dilewati_dikira = [], [], 0
            for i in id_papan:
                entry = seen_sekarang.get(i)
                # Entri yang SUDAH `dikira` tidak disentuh sama sekali. Dia
                # memang sedang antre JD, dan itu keadaan yang benar.
                if entry is not None and entry.get("status", "new") == "dikira":
                    dilewati_dikira += 1
                    continue
                if mutu_papan.get(i) == "sementara":
                    id_ke_dikira.append(i)
                else:
                    id_ke_ranked.append(i)
            naik_ranked, _, hilang_ranked = naikkan_status(state, id_ke_ranked)
            naik_dikira, _, hilang_dikira = naikkan_status(state, id_ke_dikira, "dikira")
            naik = naik_ranked + naik_dikira
            if naik and not args.dry_run:
                save_state(state, args.state)
            # `dinaikkan` tetap berarti yang naik ke `ranked`, sama seperti
            # sebelumnya, supaya pembaca lama tidak salah mengira angkanya
            # membesar. Yang naik ke `dikira` berdiri sendiri.
            out["dinaikkan"] = len(naik_ranked)
            out["dinaikkan_ke_dikira"] = len(naik_dikira)
            out["dilewati_karena_dikira"] = dilewati_dikira
            out["tidak_ada_di_state"] = len(hilang_ranked) + len(hilang_dikira)
        out["sesudah"] = ringkas_status(state.get("seen", {}))

    if args.pangkas:
        hasil = jalankan_pangkas(args, state, id_papan, papan_terbaca, sebab_papan)
        if hasil is None:
            return 1
        out["pangkas"] = hasil
        out["sesudah"] = ringkas_status(state.get("seen", {}))

    # Pemeriksaan yang harus selalu benar: tidak boleh ada lowongan di papan yang
    # statusnya masih `new`, sebab papan itu sendiri berarti sudah punya angka.
    # `dikira` TIDAK dihitung melanggar: kartunya memang sudah punya skor, cuma
    # skor sementara, dan dia sengaja dibiarkan antre sampai JD-nya dibaca.
    seen = state.get("seen", {})
    if id_papan:
        di_papan = collections.Counter(seen.get(i, {}).get("status", "?") for i in id_papan)
        masih_new = di_papan.get("new", 0) + di_papan.get("baru", 0)
        out["papan_masih_new"] = masih_new
        out["papan_dikurangi_dilamar_dilewati"] = (
            len(id_papan) - di_papan.get("dilamar", 0) - di_papan.get("dilewati", 0))

    if args.format == "json":
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0

    akhir = out.get("sesudah", sebelum)
    baris = [f"STATE   {args.state}", ""]
    for k in STATUS_DIHITUNG:
        # Dua status ini sering nol dan cuma bikin ramai kalau selalu dicetak.
        # Begitu isinya ada, dia muncul dan tidak pernah disembunyikan lagi.
        if k in ("disaring", "kedaluwarsa") and not akhir.get(k):
            continue
        if "sesudah" in out and sebelum[k] != akhir[k]:
            # Label sengaja netral. Dulu tertulis "sebelum backfill", padahal
            # sejak ada --pangkas angka ini bisa berubah karena pemangkasan dan
            # laporannya jadi menunjuk operasi yang tidak pernah dijalankan.
            baris.append(f"  {k:<12} {akhir[k]:>5}   (sebelum: {sebelum[k]})")
        else:
            baris.append(f"  {k:<12} {akhir[k]:>5}")
    if akhir.get("lainnya"):
        baris.append(f"  {'lainnya':<12} {akhir['lainnya']}")
    baris.append(f"  {'TOTAL':<12} {akhir['total']:>5}")
    if "di_papan" in out:
        baris += ["", f"  di papan     {out['di_papan']:>5}",
                  f"  papan masih new {out.get('papan_masih_new', 0):>2}"]
    if args.pangkas:
        p = out["pangkas"]
        baris.append("")
        baris.append(f"  pangkas: {p['dipindah']} dipindah ke arsip"
                     + (" (DRY RUN, tidak ditulis)" if p["dry_run"] else ""))
        baris.append(f"    ambang umur first_seen  > {p['ambang_hari']} hari")
        if p["per_status"]:
            rincian = ", ".join(f"{k} {v}" for k, v in sorted(p["per_status"].items()))
            baris.append(f"    per status             {rincian}")
        if p["ditahan_karena_di_papan"]:
            baris.append(f"    ditahan karena di papan {p['ditahan_karena_di_papan']}")
        if p.get("ditahan_karena_masih_buka"):
            baris.append(f"    ditahan karena masih dibuka {p['ditahan_karena_masih_buka']}")
        baris.append(f"    arsip                  {p['arsip']}")
        if "arsip_sesudah" in p:
            baris.append(f"    entri arsip sesudahnya {p['arsip_sesudah']} "
                         f"(sebelumnya {p['arsip_sebelum']})")
        baris.append(f"    cadangan               {p['cadangan'] or 'tidak dibuat'}")
    if args.backfill:
        baris.append("")
        # Format bawaan perintah ini tabel, bukan JSON, jadi angka yang cuma
        # ada di JSON sama saja dengan tidak ada buat pembaca biasa.
        if out.get("backfill_dilewati"):
            baris.append("  backfill: DILEWATI, tidak ada status yang dinaikkan")
            baris.append(f"    sebab: {out['backfill_dilewati']}")
        else:
            baris.append(f"  backfill: {out['dinaikkan']} dinaikkan jadi ranked"
                         + (" (DRY RUN, tidak ditulis)" if args.dry_run else ""))
            if out.get("dinaikkan_ke_dikira"):
                baris.append(f"    dinaikkan jadi dikira {out['dinaikkan_ke_dikira']}"
                             " (skor masih perkiraan, tetap antre JD)")
            if out.get("dilewati_karena_dikira"):
                baris.append(f"    dilewati karena masih dikira {out['dilewati_karena_dikira']}"
                             " (masih antre JD, sengaja tidak disentuh)")
        if out.get("tidak_ada_di_state"):
            baris.append(f"  PERINGATAN: {out['tidak_ada_di_state']} id di papan tidak ada di state")
    print("\n".join(baris))
    return 0


def pecah_kunci(kunci, entry=None):
    """Kunci state ("linkedin:4460218474") jadi (portal, id) yang terpisah.

    Kebalikan dari `kunci_lowongan`. Ada supaya isi state bisa dikembalikan ke
    bentuk hasil `search`, sebab `detail --portal X --id Y` butuh keduanya
    terpisah dan tidak bisa membaca kunci gabungan.
    """
    portal, pemisah, ident = str(kunci).partition(":")
    if not pemisah:
        # Kunci tanpa portal di depan (lowongan tanpa portal saat ditandai).
        # Entri state masih boleh menyumbang portalnya kalau dia punya.
        return (str((entry or {}).get("portal") or ""), portal)
    return (portal, ident)


def cmd_backlog(args):
    """Muntahkan lowongan yang tercatat di state tapi BELUM PERNAH dinilai.

    READ ONLY terhadap state dan papan. Perintah ini TIDAK BOLEH menulis
    seen-jobs.json maupun dashboard.html, apa pun alasannya, dan jangan pernah
    menambahkan penandaan di sini nanti. Godaannya nyata: "sekalian tandai yang
    sudah dikeluarkan" kedengaran rapi, tapi begitu membaca daftar sama dengan
    mengubur isinya, kita mengulang persis bug yang perintah ini datang untuk
    membereskan. Menandai adalah tugas `mark`, dipanggil terpisah SETELAH
    lowongannya benar-benar dinilai.

    Datanya sudah lengkap di state (judul, perusahaan, url, portal, tanggal
    posting, plus cuplikan, gaji, dan jenis kerja kalau entrinya punya), jadi
    tidak perlu mencari ulang ke portal. Bentuknya sengaja sama
    persis dengan keluaran `search`, dengan portal dan id terpisah, supaya
    `detail`, `mark`, `board-merge`, dan seluruh alur skoring bekerja tanpa
    perubahan apa pun.
    """
    state = load_state(args.state)
    seen = state.get("seen", {})

    # Peta id ke mutu_skor, bukan sekadar himpunan id. Sejak 18 September 2026
    # duduk di papan tidak lagi otomatis berarti selesai dinilai: kartu berskor
    # sementara duduk di papan justru SAMBIL menunggu JD-nya dibaca, jadi dia
    # harus tetap keluar di antrean ini.
    id_papan, catatan_papan = {}, None
    try:
        _, data, _ = baca_papan(args.board)
        id_papan = {j.get("id"): ("sementara" if mutu_sementara(j) else "penuh")
                    for j in data.get("jobs", []) if j.get("id")}
    except (OSError, PortalError, ValueError) as e:
        catatan_papan = f"tidak terbaca: {e}"

    berstatus_new = dibuang_papan = dibuang_umur = dibuang_portal = 0
    dibuang_nonaktif = masih_dikira = dibuang_tutup = lolos_masih_buka = 0
    lolos = []
    for kunci, entry in seen.items():
        if sudah_dinilai(entry):
            continue
        berstatus_new += 1
        if id_papan.get(kunci) == "penuh":
            dibuang_papan += 1
            continue
        if kunci in id_papan:
            masih_dikira += 1
        portal, ident = pecah_kunci(kunci, entry)
        # Portal yang sudah dimatikan tidak boleh ikut antre. JD-nya tidak
        # terjangkau, jadi mengeluarkannya cuma menyuruh agent mencoba sesuatu
        # yang pasti gagal. `--portal dealls` yang eksplisit tetap dilayani,
        # itu jalan resmi untuk membereskan sisa entri lama.
        if args.portal is None and portal in PORTAL_NONAKTIF:
            dibuang_nonaktif += 1
            continue
        umur = days_ago(entry.get("posted"))
        # Lowongan bertanggal tutup (Kalibrr) memakai aturan yang sama dengan
        # apply_date_filter: lolos selama tanggal tutupnya belum lewat, berapa
        # pun umur tayangnya. Tanpa cabang ini, lowongan yang tayang Juli tapi
        # dibuka sampai November terbuang dari antrean oleh --umur-maks 14.
        tutup = keadaan_tutup(entry.get("closes"))
        if tutup == "tutup":
            dibuang_tutup += 1
            continue
        if tutup == "buka":
            if args.umur_maks is not None and umur is not None and umur > args.umur_maks:
                lolos_masih_buka += 1
        # Tanggal yang tidak terbaca TIDAK dibuang. Membuangnya berarti
        # menghilangkan lowongan diam-diam lagi, kesalahan yang sama dengan yang
        # sedang diperbaiki. Umurnya keluar sebagai null supaya kelihatan.
        elif args.umur_maks is not None and umur is not None and umur > args.umur_maks:
            dibuang_umur += 1
            continue
        if args.portal and portal != args.portal:
            dibuang_portal += 1
            continue
        baris = {"portal": portal, "id": ident,
                 "title": entry.get("title"), "company": entry.get("company"),
                 "url": entry.get("url"), "posted": entry.get("posted")}
        if entry.get("location"):
            baris["location"] = entry["location"]
        if entry.get("closes"):
            baris["closes"] = entry["closes"]
        # Cuplikan, gaji, dan jenis kerja adalah bahan skor sementara tingkat
        # satu, dan tanpa dikeluarkan lagi di sini kartu Jobstreet di backlog
        # terpaksa dinilai dari judul saja. Ditulis hanya kalau isinya ada,
        # sebab null di sini membuat mutu skor terbaca lebih baik dari yang nyata.
        for f in ("teaser", "salary", "work_arrangement"):
            if entry.get(f):
                baris[f] = entry[f]
        # Skor sementara yang sudah pernah dihitung ikut pulang, supaya run
        # berikutnya tidak menghitung ulang kartu yang sama.
        for f in ("skor_sementara", "mutu_skor", "skor_sementara_rentang"):
            if entry.get(f):
                baris[f] = entry[f]
        baris["umur_hari"] = umur
        baris["first_seen"] = entry.get("first_seen")
        lolos.append(baris)

    lolos.sort(key=lambda j: (j.get("posted") or ""), reverse=True)
    hasil = lolos[:args.limit] if args.limit else lolos
    # Label yang sama dengan `search`, supaya kembar lintas portal juga
    # ketahuan saat antrean dibongkar dari state. Cuma menulis ke baris
    # keluaran, state tetap tidak disentuh.
    berlabel_kembar = tandai_kembar_di_state(hasil, state)

    umur_terisi = [b["umur_hari"] for b in hasil if b["umur_hari"] is not None]
    tanggal = sorted(b["posted"] for b in hasil if b.get("posted"))
    meta = {
        "sumber": "state (tidak ada permintaan ke portal)",
        "state": args.state,
        "total_di_state": len(seen),
        "berstatus_new": berstatus_new,
        "di_papan_dikecualikan": dibuang_papan,
        # Kartu papan yang skornya masih sementara, jadi tetap antre JD.
        "di_papan_masih_dikira": masih_dikira,
        "umur_maks": args.umur_maks,
        "dibuang_karena_umur": dibuang_umur,
        # Dua angka aturan tanggal tutup, terpisah dari umur tayang. Yang kedua
        # ikut terhitung di `lolos_saringan`, bukan tambahan di luarnya.
        "dibuang_karena_sudah_tutup": dibuang_tutup,
        "lolos_karena_masih_buka": lolos_masih_buka,
        "berlabel_kembar_di_state": berlabel_kembar,
        "portal": args.portal,
        "dibuang_karena_portal": dibuang_portal,
        "dibuang_karena_portal_nonaktif": dibuang_nonaktif,
        "lolos_saringan": len(lolos),
        "limit": args.limit,
        "dikeluarkan": len(hasil),
        "umur_hasil_hari": ({"termuda": min(umur_terisi), "tertua": max(umur_terisi)}
                            if umur_terisi else None),
        "rentang_tanggal": [tanggal[0], tanggal[-1]] if tanggal else None,
        "tanpa_tanggal": sum(1 for b in hasil if b["umur_hari"] is None),
        "state_diperbarui": False,
        "papan_diperbarui": False,
    }
    if catatan_papan:
        # Papan tak terbaca berarti pengecualian "sudah di papan" tidak jalan,
        # dan itu wajib kelihatan, bukan lewat sebagai hasil yang tampak wajar.
        meta["papan"] = catatan_papan
        meta["peringatan"] = ("Papan tidak terbaca, jadi lowongan yang sudah duduk "
                              "di dashboard bisa ikut keluar di daftar ini.")

    keluaran = {"meta": meta, "results": hasil}
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(keluaran, f, indent=2, ensure_ascii=False)
            f.write("\n")
        meta["ditulis_ke"] = args.out

    if args.format == "table":
        print(render_table(hasil))
        print(f"\n{meta['dikeluarkan']} dikeluarkan dari {meta['berstatus_new']} "
              f"lowongan yang belum pernah dinilai (total state {meta['total_di_state']}). "
              f"Dibuang: {meta['di_papan_dikecualikan']} sudah di papan, "
              f"{meta['dibuang_karena_umur']} lewat {args.umur_maks} hari"
              + (f", {meta['dibuang_karena_portal']} bukan portal {args.portal}"
                 if args.portal else "")
              + (f", {meta['dibuang_karena_portal_nonaktif']} dari portal nonaktif"
                 if dibuang_nonaktif else "")
              + (f", {dibuang_tutup} sudah lewat tanggal tutup" if dibuang_tutup else "")
              + ".")
        if lolos_masih_buka:
            print(f"{lolos_masih_buka} lowongan bertanggal tutup ikut keluar walau tayang "
                  f"lebih dari {args.umur_maks} hari, sebab masih dibuka.")
        if meta["rentang_tanggal"]:
            print(f"Rentang posting: {meta['rentang_tanggal'][0]} sampai "
                  f"{meta['rentang_tanggal'][1]} (umur {meta['umur_hasil_hari']['termuda']} "
                  f"sampai {meta['umur_hasil_hari']['tertua']} hari).")
        if meta.get("peringatan"):
            print(f"  ! {meta['peringatan']}")
        if args.out:
            print(f"Ditulis ke {args.out}")
    else:
        print(json.dumps(keluaran, indent=2, ensure_ascii=False))
    return 0


# --------------------------------------------------------------------------
# Pemulihan entri yang tersaring oleh aturan yang sudah dicabut
# --------------------------------------------------------------------------
# Audit 17 September 2026 menemukan 1.592 entri `disaring`, dan sebagian besar
# jatuh bukan karena pekerjaannya tidak cocok, melainkan karena dua aturan yang
# sekarang sudah dicabut: level dijadikan gerbang, dan bahasa dijadikan gerbang.
# `naikkan_status` sengaja tidak pernah menurunkan status, dan `disaring`
# berperingkat sama dengan `ranked`, jadi tidak ada satu pun perintah lama yang
# sanggup membalik keputusan itu. `pulihkan` ada khusus untuk itu, dengan pintu
# sesempit mungkin: HANYA status `disaring`, HANYA yang masih di dalam jendela
# umur, dan HANYA tiga tema alasan di bawah.
#
# Seluruh POLA_PULIH_* di bawah adalah KEBIJAKAN satu repo, bukan mekanisme:
# kata level, bahasa, dan bidang yang dianggap sudah dicabut di sini bisa jadi
# gerbang yang masih berlaku di repo lain. POLA_PULIH_TOLAK misalnya membuang UI,
# UX, dan product design, dan untuk profil yang bidang intinya justru di situ,
# `pulihkan --tulis` akan mengembalikan ke antrean lowongan yang sengaja
# ditolak, termasuk magang. Karena itu perintahnya MENOLAK jalan kecuali
# profil-prescreen.json repo yang memakainya menyatakan `"pulihkan_aktif": true`.
# Polanya sengaja TIDAK dikosongkan: untuk repo yang menyatakannya aktif,
# perintah ini tetap berguna persis seperti sebelumnya.


def pulihkan_diizinkan(path=PROFIL_PRESCREEN_PATH):
    """(boleh, sebab). Tidak pernah melempar exception.

    Boleh HANYA kalau profil-prescreen.json terbaca, isinya objek, dan kunci
    `pulihkan_aktif` bernilai true persis (bukan "true", bukan 1). Semua keadaan
    lain berarti tidak boleh, dan `sebab` menyebut keadaan mana yang terjadi.
    """
    if not os.path.exists(path):
        return False, "profil-prescreen.json tidak ada"
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        return False, "profil-prescreen.json tidak terbaca (%s)" % type(e).__name__
    if not isinstance(data, dict):
        return False, "profil-prescreen.json bukan objek"
    if data.get("pulihkan_aktif") is not True:
        return False, 'profil-prescreen.json tidak menyatakan "pulihkan_aktif": true'
    return True, None


UMUR_PULIH_MAKS = 20  # hari sejak `posted`. Lebih tua dari ini praktis sudah
                      # dicabut dari portal, jadi memulihkannya cuma menambah
                      # kartu mati di papan.

# Tema A. Alasan yang inti keberatannya level atau kompensasi. Daftar kata ini
# sengaja ditulis apa adanya, bukan diperluas dengan sinonim, supaya jumlah yang
# dipulihkan bisa dibaca ulang orang lain dari daftar ini saja. Kata yang
# sengaja TIDAK masuk: "pelaksana". Lihat catatan di `pilah_pulih`.
POLA_PULIH_LEVEL = re.compile(
    r"(level|junior|senior|eksekutor|staff|entry|fresh|mundur|8\+\s*tahun"
    r"|gaji|kontrak|asisten)", re.I)
# "IC" harus peka huruf besar kecil dan berdiri sendiri. Tanpa itu dia ikut
# menyala di dalam "public", "service", dan "logistic".
POLA_PULIH_IC = re.compile(r"\bIC\b")

# Tema bahasa. Keputusan pemilik repo 18 September 2026: bahasa jadi label,
# bukan gerbang, jadi tema ini IKUT dipulihkan sebagai kelompok C.
POLA_PULIH_BAHASA = re.compile(r"(bahasa|mandarin|korea)", re.I)

# Gate 4 tidak pernah dipulihkan. Isinya Talent Pool, pemasang anonim, agensi
# rekrutmen, dan duplikat, yaitu keberatan yang tidak ikut berubah oleh
# pencabutan aturan level maupun bahasa.
# "pengumpulan CV" ikut di sini karena ada alasan Gate 4 yang tidak pernah
# menyebut nomor gerbangnya, contohnya "Talent Pool Erajaya, pengumpulan CV bukan
# posisi aktif". Tanpa ini dia lolos lewat kelompok D. Frasa yang dipakai sengaja
# "pengumpulan CV", BUKAN "talent pool": ada alasan level yang cuma menyinggung
# Talent Pool di ekor kalimat ("Gate 3 gagal: level junior, fresh graduate,
# apprenticeship, atau Talent Pool"), dan sembilan entri itu memang harus pulih.
POLA_PULIH_GATE4 = re.compile(r"(gate\s*4|pengumpulan\s+CV)", re.I)

# Tema B dinilai dari JUDUL, bukan dari alasan. Konektor di tengah sengaja
# ditoleransi: "Marketing & Communication Staff" itu keluarga yang sama dengan
# "Marketing Communication Staff", bedanya cuma tipografi pemasang iklan.
_KONEKTOR_JUDUL = r"(?:\s*(?:&|and|/|dan)\s*|\s+)"
POLA_PULIH_MARCOMM = re.compile(
    r"((?:marketing|corporate|brand)" + _KONEKTOR_JUDUL + r"communication"
    r"|marcomm|public" + _KONEKTOR_JUDUL + r"relation|\bhumas\b)", re.I)
# "PR" juga peka huruf besar kecil dan berdiri sendiri, supaya judul seperti
# "PRODUCT MANAGER" yang ditulis kapital semua tidak ikut tersapu.
POLA_PULIH_PR = re.compile(r"\bPR\b")

# Kelompok B menuntut alasannya BENAR BENAR berbunyi "di luar bidang", dan ini
# harus pencocokan positif, bukan sisa. Sewaktu B masih diambil dari sisa tema,
# satu entri ikut lolos dengan alasan "Syarat wajib Female dan usia maksimal 30
# tahun": itu bukan keberatan soal bidang, itu syarat yang memang tidak
# terpenuhi, dan dia tidak ikut gugur oleh pencabutan aturan level. Alasan
# semacam itu, juga "JD kosong", "duplikat lintas portal", dan "portal
# dinonaktifkan", sekarang tidak pernah sampai ke kelompok mana pun.
POLA_PULIH_BIDANG = re.compile(
    r"(bukan\s+jalur|di\s+luar\s+jalur|di\s+luar\s+keluarga|salah\s+jalur"
    r"|bukan\s+creative|bukan\s+produksi\s+konten)", re.I)

# Kelompok D bekerja persis seperti B: alasannya campuran, dan JUDUL yang
# menentukan. Bedanya keluarga judul yang dicari bukan komunikasi pemasaran,
# melainkan kerajinan yang memang dikerjakan user.
#
# Blok "pelaksana" (24 entri beralasan "Gate 3 dan Craft: peran marketing,
# digital marketing, atau social media pelaksana") sengaja TIDAK dipulihkan
# seluruhnya, keputusan pemilik repo 18 September 2026: isinya didominasi
# marketing umum yang memang di luar bidang. Yang boleh kembali hanya yang
# judulnya menyebut kerajinan di bawah. "Marketing Executive", "Digital
# Marketing", dan "Marketing Online" tanpa kata kerajinan apa pun tetap tinggal.
POLA_PULIH_PELAKSANA = re.compile(r"pelaksana", re.I)

# Daftar kata PENOLAK judul, khusus kelompok D. Disusun 18 September 2026 dari
# isi lima gugus yang benar benar muncul, bukan dari dugaan. Dia berdiri
# TERPISAH dari daftar kata kerajinan supaya dua pertanyaan tidak tercampur:
# POLA_PULIH_CRAFT menjawab "apakah judulnya menyebut kerajinan", daftar ini
# menjawab "apakah kerajinan itu dikerjakan di bidang yang salah".
#
# "product design" ditulis sebagai frasa, bukan "product" saja, supaya
# "Product Marketing Manager, Visual Instrument" tidak ikut terbuang.
# "merchandis" dipakai menggantikan "visual", sebab "Visual Designer" dan
# "Visual Communication Designer" justru yang dicari.
POLA_PULIH_TOLAK = re.compile(
    r"(interior|arsitek|architect|construction|konstruksi"
    r"|\bUI\b|\bUX\b|product\s+design|proposition\s+design"
    r"|design\s+system|business\s+design"
    r"|merchandis|fashion|textile|tekstil|pattern)", re.I)

# Produksi ditangani terpisah karena dia satu satunya gugus yang katanya bisa
# benar. "Production Manager" di pabrik kosmetik harus terbuang, tapi "Video
# Production Manager" justru pekerjaan user. Jadi penolakan di sini hanya
# berlaku kalau judulnya TIDAK punya bukti kerajinan lain selain kata produksi
# itu sendiri.
POLA_PULIH_TOLAK_PRODUKSI = re.compile(
    r"(production\s+manager|production\s+section|production\s+supervisor"
    r"|supervisor\s+production|production\s*&\s*operational"
    r"|manager\s+produksi|kepala\s+produksi|plant|manufaktur|manufacturing)",
    re.I)
POLA_PULIH_CRAFT_SELAIN_PRODUKSI = re.compile(
    r"(content|konten|creative|kreatif|social\s*media|video|videograf"
    r"|design|desain|multimedia|art\s+director|visual"
    r"|editor|fotograf|photo)", re.I)
POLA_PULIH_CRAFT = re.compile(
    r"(content|konten|creative|kreatif|social\s*media|video|videograf"
    r"|design|desain|multimedia|art\s+director|visual|produksi|production"
    r"|editor|fotograf|photo)", re.I)

KELOMPOK_PULIH = {
    "A": "alasan bertema level atau gaji, aturan level sudah dicabut",
    "B": "alasan bertema di luar bidang padahal judulnya keluarga "
         "komunikasi pemasaran",
    "C": "alasan bertema bahasa, bahasa sudah jadi label bukan gerbang",
    "D": "alasan bertema di luar bidang atau pelaksana padahal judulnya "
         "menyebut kerajinan content, creative, video, desain, atau produksi",
}


def tema_alasan(alasan):
    """Tema keberatan sebuah alasan penyaringan: gate4, bahasa, level, bidang.

    Urutannya disengaja. Gate 4 diperiksa PALING DULU sebab alasan Gate 4 sering
    menyebut kata level juga ("Talent Pool" plus "fresh graduate"), dan yang
    menentukan nasib entri itu keberatan utamanya, bukan kata yang kebetulan
    ikut tertulis. Bidang adalah sisa, bukan pola: apa pun yang tidak terbaca
    sebagai tiga tema di atas dianggap keberatan soal bidang pekerjaan, dan
    itulah tema yang secara default TIDAK dipulihkan.
    """
    a = alasan or ""
    if POLA_PULIH_GATE4.search(a):
        return "gate4"
    if POLA_PULIH_BAHASA.search(a):
        return "bahasa"
    if POLA_PULIH_LEVEL.search(a) or POLA_PULIH_IC.search(a):
        return "level"
    return "bidang"


def judul_marcomm(judul):
    """True kalau judul masuk keluarga komunikasi pemasaran."""
    j = str(judul or "")
    return bool(POLA_PULIH_MARCOMM.search(j) or POLA_PULIH_PR.search(j))


def judul_craft(judul):
    """True kalau judul menyebut kerajinan yang memang dikerjakan user, DAN
    kerajinan itu tidak dikerjakan di bidang yang salah.

    Judul yang cuma berbunyi "Marketing", "Digital Marketing", "Marketing
    Executive", "Marketing Online", atau "Marketing Supervisor" tanpa salah satu
    kata di POLA_PULIH_CRAFT tidak akan pernah True di sini, dan itu memang yang
    diminta: marketing umum tetap di luar bidang.

    Penolakannya dua lapis. Lapis pertama mutlak: interior, arsitektur, UI/UX,
    product design, visual merchandising, fashion, dan tekstil dibuang walaupun
    judulnya menyebut "designer", sebab yang salah di situ bidangnya, bukan
    levelnya. Lapis kedua bersyarat: judul produksi pabrik dibuang HANYA kalau
    tidak ada bukti kerajinan lain, jadi "Video Production Manager" selamat
    sementara "Production Manager-Food" tidak.
    """
    j = str(judul or "")
    if not POLA_PULIH_CRAFT.search(j):
        return False
    if POLA_PULIH_TOLAK.search(j):
        return False
    if (POLA_PULIH_TOLAK_PRODUKSI.search(j)
            and not POLA_PULIH_CRAFT_SELAIN_PRODUKSI.search(j)):
        return False
    return True


def pilah_pulih(seen, umur_maks=UMUR_PULIH_MAKS):
    """Pilih entri yang layak dipulihkan. READ ONLY, tidak menyentuh state.

    Kembalikan daftar dict terurut kelompok lalu umur, satu per entri.

    TIGA PAGAR YANG TIDAK BOLEH DILONGGARKAN:

    1. Hanya `disaring`. `dilamar` dan `dilewati` kebal mutlak, dan kekebalannya
       datang dari sini, bukan dari daftar pengecualian yang bisa lupa
       diperbarui. `ranked`, `new`, dan `kedaluwarsa` juga tidak disentuh:
       `ranked` sudah duduk di papan, `new` sudah antre, dan `kedaluwarsa` itu
       keputusan yang tidak ada hubungannya dengan aturan yang dicabut.
    2. Umur `posted` maksimal `umur_maks` hari. Tanggal yang tidak terbaca
       dilewati, sebab memulihkan entri yang umurnya tidak diketahui sama saja
       menebak. Umur negatif (portal di zona waktu lebih awal) ikut, itu
       lowongan paling segar.
    3. Tema bidang tidak dipulihkan kecuali DUA syarat terpenuhi sekaligus:
       alasannya benar benar berbunyi "di luar bidang" (POLA_PULIH_BIDANG,
       pencocokan positif, atau menyebut "pelaksana" untuk kelompok D), DAN
       judulnya masuk salah satu keluarga yang dicari, yaitu komunikasi
       pemasaran untuk B atau kerajinan content, creative, video, desain,
       produksi untuk D. Sales, IT, HR, e-commerce, dan manufaktur memang bukan
       pengalaman yang dicari, dan pencabutan aturan level tidak mengubah itu.

    CATATAN ANGKA, supaya tidak jadi misteri di kemudian hari: audit menghitung
    kelompok A 519 dan B 22 per 17 September 2026. Fungsi ini memakai daftar
    kata yang ditulis di POLA_PULIH_LEVEL apa adanya, tanpa "pelaksana", jadi
    24 entri beralasan "Gate 3 dan Craft: peran marketing, digital marketing,
    atau social media pelaksana" jatuh ke tema bidang, bukan level. Itu sumber
    utama selisih dengan angka audit, dan itu memang keputusan sadar: alasan
    tersebut menyebut bidang DAN level sekaligus, dan bagian bidangnya tidak
    ikut gugur oleh pencabutan aturan level.
    """
    hasil = []
    for kunci, entry in (seen or {}).items():
        if (entry or {}).get("status") != "disaring":
            continue
        umur = days_ago(entry.get("posted"))
        if umur is None or umur > umur_maks:
            continue
        alasan = entry.get("alasan") or ""
        tema = tema_alasan(alasan)
        if tema == "level":
            kelompok = "A"
        elif tema == "bahasa":
            kelompok = "C"
        elif (tema == "bidang" and POLA_PULIH_BIDANG.search(alasan)
              and judul_marcomm(entry.get("title"))):
            kelompok = "B"
        elif (tema == "bidang"
              and (POLA_PULIH_BIDANG.search(alasan)
                   or POLA_PULIH_PELAKSANA.search(alasan))
              and judul_craft(entry.get("title"))):
            # B diperiksa lebih dulu dengan sengaja. Judul seperti "Team Leader
            # Public Relation & Content" memenuhi dua duanya, dan dia lebih tepat
            # dibaca sebagai komunikasi pemasaran daripada sebagai kerajinan.
            kelompok = "D"
        else:
            continue
        hasil.append({
            "id": kunci,
            "kelompok": kelompok,
            "umur_hari": umur,
            "portal": entry.get("portal") or str(kunci).split(":")[0],
            "judul": entry.get("title") or "",
            "perusahaan": entry.get("company") or "",
            "posted": entry.get("posted") or "",
            "url": entry.get("url") or "",
            "alasan_lama": alasan,
        })
    hasil.sort(key=lambda r: (r["kelompok"], r["umur_hari"], r["judul"]))
    return hasil


def jalankan_pulih(state, kandidat):
    """Kembalikan entri terpilih ke `new`. Mengubah `state` DI TEMPAT.

    Sama seperti `bangkitkan_iklan_berubah`, ini menurunkan status, dan
    penurunannya dikunci ke satu status saja. Status diperiksa ULANG di sini
    walaupun `pilah_pulih` sudah memeriksanya, sebagai penjagaan kedua kalau
    state bergeser antara pemilahan dan penulisan.

    Alasan lama DIPINDAH ke `alasan_sebelumnya`, tidak dihapus. Alasan itu masih
    catatan jujur tentang apa yang dulu dipikirkan, dia cuma berhenti berlaku
    karena aturannya yang berubah, bukan karena penilaiannya keliru waktu itu.
    """
    stempel = datetime.now().strftime("%Y-%m-%d %H:%M")
    seen = state.get("seen", {})
    dipulihkan = []
    for row in kandidat:
        entry = seen.get(row["id"])
        if entry is None or entry.get("status") != "disaring":
            continue
        entry["status"] = "new"
        entry["status_diubah"] = stempel
        entry["dipulihkan_pada"] = stempel
        entry["dipulihkan_kelompok"] = row["kelompok"]
        entry["dipulihkan_sebab"] = KELOMPOK_PULIH[row["kelompok"]]
        if entry.get("alasan"):
            entry["alasan_sebelumnya"] = entry.pop("alasan")
        entry.pop("alasan_dicatat", None)
        dipulihkan.append(row["id"])
    return dipulihkan


def kembalikan_state(path, cadangan):
    """Timpa state dengan isi cadangan, lewat tmp+rename supaya utuh.

    Dipanggil hanya kalau verifikasi sesudah penulisan gagal. Menyuruh user
    menyalin sendiri file cadangan di saat seperti itu terlalu berisiko:
    state yang setengah benar terlihat sama saja dengan state yang benar.
    """
    tmp = path + ".pulih"
    with open(cadangan, "rb") as src, open(tmp, "wb") as f:
        f.write(src.read())
    os.replace(tmp, path)


def verifikasi_pulih(path, sebelum, dipulihkan):
    """Baca ulang state DARI DISK, lalu buktikan tiga hal sekaligus.

    `sebelum` adalah peta id -> {"status", "alasan"} yang diambil SEBELUM
    penulisan, dari salinan di memori yang belum diubah.

    1. Jumlah entri kekal. Pemulihan mengubah isi entri, tidak pernah menambah
       atau membuang satu pun.
    2. Setiap id yang dilaporkan pulih benar benar `new` di disk, dan alasan
       lamanya benar benar tersimpan di `alasan_sebelumnya`. Melaporkan pulih
       tanpa membuktikannya di disk persis kegagalan senyap yang bikin
       `verifikasi_state` harus ditulis dulu.
    3. TIDAK ADA entri lain yang statusnya bergeser. Ini pagar yang menjaga
       `dilamar` dan `dilewati`, dan dia menjaganya untuk semua status
       sekaligus, jadi tidak ada status yang lupa didaftar.

    Kembalikan None kalau lolos, atau daftar alasan kalau tidak.
    """
    salah = []
    sesudah_state = load_state(path)
    sesudah = sesudah_state.get("seen", {})
    if len(sesudah) != len(sebelum):
        salah.append("jumlah entri tidak kekal: sebelum %d, sesudah %d"
                     % (len(sebelum), len(sesudah)))
    pulih_set = set(dipulihkan)
    belum = [i for i in dipulihkan
             if (sesudah.get(i) or {}).get("status") != "new"]
    if belum:
        salah.append("%d entri dilaporkan pulih tapi statusnya bukan `new` di disk, contoh: %s"
                     % (len(belum), sorted(belum)[:10]))
    tanpa_jejak = [i for i in dipulihkan
                   if sebelum.get(i, {}).get("alasan")
                   and not (sesudah.get(i) or {}).get("alasan_sebelumnya")]
    if tanpa_jejak:
        salah.append("%d entri kehilangan alasan lamanya, contoh: %s"
                     % (len(tanpa_jejak), sorted(tanpa_jejak)[:10]))
    salah_isi = [i for i in dipulihkan
                 if sebelum.get(i, {}).get("alasan")
                 and (sesudah.get(i) or {}).get("alasan_sebelumnya")
                 != sebelum[i]["alasan"]]
    if salah_isi:
        salah.append("%d entri alasan lamanya tidak tersalin utuh, contoh: %s"
                     % (len(salah_isi), sorted(salah_isi)[:10]))
    bergeser = []
    for i, lama_ in sebelum.items():
        if i in pulih_set:
            continue
        st_baru = (sesudah.get(i) or {}).get("status")
        if st_baru != lama_["status"]:
            bergeser.append("%s: %s -> %s" % (i, lama_["status"], st_baru))
    if bergeser:
        salah.append("%d entri di luar daftar pemulihan ikut bergeser statusnya, contoh: %s"
                     % (len(bergeser), sorted(bergeser)[:10]))
    return salah or None


def tabel_pulih(rows):
    """Tabel teks untuk mata manusia. Kolomnya sama dengan yang diminta di
    daftar pemulihan, supaya file dan layar tidak bercerita beda.

    Lebar kolom dihitung dari isinya dan TIDAK ADA yang dipotong. Daftar ini
    dibaca untuk memutuskan nasib ratusan lowongan, dan judul yang terpotong di
    tengah persis informasi yang dibutuhkan pembacanya.
    """
    if not rows:
        return "(tidak ada entri yang layak dipulihkan)"
    kol = [("kelompok", "KEL"), ("umur_hari", "UMUR"), ("portal", "PORTAL"),
           ("judul", "JUDUL"), ("perusahaan", "PERUSAHAAN"),
           ("alasan_lama", "ALASAN LAMA")]
    lebar = [max(len(judul), max(len(str(r[k])) for r in rows))
             for k, judul in kol]
    def baris(nilai):
        # Kolom terakhir tidak dipadding, supaya tidak ada ekor spasi panjang.
        potong = [str(v).ljust(w) for v, w in zip(nilai[:-1], lebar[:-1])]
        return "  ".join(potong + [str(nilai[-1])])
    garis = [baris([j for _, j in kol]),
             baris(["-" * w for w in lebar])]
    for r in rows:
        garis.append(baris([r[k] for k, _ in kol]))
    return "\n".join(garis)


def kepala_daftar_pulih(rows, state_path, umur_maks):
    """Kepala file daftar pemulihan: apa yang dihitung, dari mana, dan dengan
    aturan apa. Daftar tanpa kepala seperti ini akan dibaca ulang berbulan bulan
    kemudian tanpa ada yang ingat saringan mana yang dipakai waktu itu."""
    n = collections.Counter(r["kelompok"] for r in rows)
    return "\n".join([
        "DAFTAR PEMULIHAN ENTRI `disaring` -> `new`",
        "Dibuat: %s" % datetime.now().strftime("%Y-%m-%d %H:%M"),
        "State yang dibaca: %s" % state_path,
        "Batas umur `posted`: %d hari" % umur_maks,
        "Status yang disentuh: HANYA `disaring`. "
        "`dilamar`, `dilewati`, `ranked`, `new`, `kedaluwarsa` tidak ikut.",
        "",
        "Kelompok A (%s): %d" % (KELOMPOK_PULIH["A"], n.get("A", 0)),
        "Kelompok B (%s): %d" % (KELOMPOK_PULIH["B"], n.get("B", 0)),
        "Kelompok C (%s): %d" % (KELOMPOK_PULIH["C"], n.get("C", 0)),
        "Kelompok D (%s): %d" % (KELOMPOK_PULIH["D"], n.get("D", 0)),
        "TOTAL: %d" % len(rows),
        "",
        "=" * 100,
        "",
    ])


def tulis_daftar_pulih(path, rows, state_path, umur_maks):
    """Tulis daftar pemulihan ke file teks, kepala dulu lalu tabelnya."""
    with open(path, "w", encoding="utf-8") as f:
        f.write(kepala_daftar_pulih(rows, state_path, umur_maks))
        f.write(tabel_pulih(rows) + "\n")


def cmd_pulihkan(args):
    """Kembalikan entri `disaring` ke `new` kalau alasan penyaringannya sudah
    tidak berlaku lagi.

    DEFAULTNYA TIDAK MENULIS. Perintah ini membalik keputusan atas ratusan
    entri sekaligus, dan satu satunya cara memakainya dengan aman adalah
    membaca daftarnya dulu. Penulisan baru terjadi kalau `--tulis` disebut
    eksplisit, dan `--dry-run` tetap menang kalau keduanya ikut tertulis.

    Urutan penulisannya sama dengan `jalankan_pangkas`: cadangkan dulu, tulis,
    baca ulang dari disk, cocokkan, dan kalau tidak cocok kembalikan cadangan.

    Gerbang profil diperiksa PALING DULU, sebelum state dibaca. `--dry-run` ikut
    ditolak: daftar kandidat yang dipilih pola milik repo lain sudah menyesatkan
    walaupun tidak ada yang ditulis.
    """
    boleh, sebab = pulihkan_diizinkan()
    if not boleh:
        print(json.dumps({
            "ok": False,
            "code": "PULIHKAN_TIDAK_AKTIF",
            "error": "pulihkan ditolak sebelum membaca state. Pola pemulihan "
                     "(POLA_PULIH_*) adalah kebijakan per repo: kata level, "
                     "bahasa, dan bidang yang dianggap sudah dicabut milik repo "
                     "yang menulisnya, dan di repo lain pola yang sama bisa "
                     "membalik penolakan yang justru disengaja. Tulis sendiri "
                     "pola pemulihan untuk repo ini sebelum dipakai, lalu "
                     "nyatakan \"pulihkan_aktif\": true di profil-prescreen.json. "
                     "--dry-run ikut ditolak, sebab daftar kandidatnya sudah "
                     "menyesatkan walaupun tidak menulis.",
            "sebab": sebab,
            "path": PROFIL_PRESCREEN_PATH,
        }, ensure_ascii=False), file=sys.stderr)
        return 1

    state = load_state(args.state)
    seen = state.get("seen", {})
    if not seen:
        print(json.dumps({"ok": False, "error": "state kosong atau tidak terbaca",
                          "state": args.state}, ensure_ascii=False), file=sys.stderr)
        return 1

    kandidat = pilah_pulih(seen, args.umur_maks)
    per_kelompok = collections.Counter(r["kelompok"] for r in kandidat)
    status_sebelum = collections.Counter(e.get("status") for e in seen.values())

    lapor = {
        "ok": True,
        "state": args.state,
        "umur_maks_hari": args.umur_maks,
        "total_entri": len(seen),
        "status_sebelum": {s: status_sebelum.get(s, 0) for s in STATUS_DIHITUNG},
        "kandidat_per_kelompok": {k: per_kelompok.get(k, 0) for k in ("A", "B", "C", "D")},
        "kandidat_total": len(kandidat),
    }

    tulis = bool(getattr(args, "tulis", False)) and not args.dry_run
    if not tulis:
        lapor["dry_run"] = True
        lapor["ditulis"] = False
        lapor["cadangan"] = None
        lapor["daftar"] = kandidat
        if args.out:
            tulis_daftar_pulih(args.out, kandidat, args.state, args.umur_maks)
            lapor["out"] = args.out
        if args.format == "json":
            print(json.dumps(lapor, ensure_ascii=False, indent=2))
        else:
            print(tabel_pulih(kandidat))
            print()
            print("kandidat: A=%d B=%d C=%d D=%d, total %d dari %d entri "
                  "(dry run, tidak ada yang ditulis)"
                  % (per_kelompok.get("A", 0), per_kelompok.get("B", 0),
                     per_kelompok.get("C", 0), per_kelompok.get("D", 0),
                     len(kandidat), len(seen)))
        return 0

    if not kandidat:
        lapor["dry_run"] = False
        lapor["ditulis"] = False
        lapor["cadangan"] = None
        lapor["dipulihkan"] = 0
        lapor["catatan"] = "tidak ada entri yang layak dipulihkan, state tidak disentuh"
        print(json.dumps(lapor, ensure_ascii=False, indent=2))
        return 0

    # Peta status SEBELUM penulisan. Diambil dari salinan di memori yang belum
    # diubah, dan dipakai nanti untuk membuktikan tidak ada status lain bergeser.
    sebelum = {i: {"status": e.get("status"), "alasan": e.get("alasan")}
               for i, e in seen.items()}

    cadangan = cadangkan_state(args.state)
    lapor["cadangan"] = cadangan

    dipulihkan = jalankan_pulih(state, kandidat)
    save_state(state, args.state)

    salah = verifikasi_pulih(args.state, sebelum, dipulihkan)

    if salah:
        pesan = {"ok": False, "pulihkan": "GAGAL VERIFIKASI", "sebab": salah,
                 "state": args.state, "cadangan": cadangan}
        if cadangan:
            try:
                kembalikan_state(args.state, cadangan)
                pesan["state_dikembalikan"] = True
                pesan["entri_setelah_dikembalikan"] = len(
                    load_state(args.state).get("seen", {}))
            except OSError as e:
                pesan["state_dikembalikan"] = False
                pesan["gagal_mengembalikan"] = str(e)
                pesan["tindakan_manual"] = ("salin %s kembali ke %s"
                                            % (cadangan, args.state))
        else:
            pesan["state_dikembalikan"] = False
        print(json.dumps(pesan, ensure_ascii=False, indent=2), file=sys.stderr)
        return 1

    sesudah_seen = load_state(args.state).get("seen", {})
    status_sesudah = collections.Counter(e.get("status") for e in sesudah_seen.values())
    lapor["dry_run"] = False
    lapor["ditulis"] = True
    lapor["dipulihkan"] = len(dipulihkan)
    lapor["dipulihkan_per_kelompok"] = {
        k: sum(1 for r in kandidat if r["kelompok"] == k and r["id"] in set(dipulihkan))
        for k in ("A", "B", "C", "D")}
    lapor["status_sesudah"] = {s: status_sesudah.get(s, 0) for s in STATUS_DIHITUNG}
    lapor["selisih_status"] = {
        s: status_sesudah.get(s, 0) - status_sebelum.get(s, 0) for s in STATUS_DIHITUNG}
    lapor["verifikasi"] = "lolos"
    if args.out:
        tulis_daftar_pulih(args.out, kandidat, args.state, args.umur_maks)
        lapor["out"] = args.out
    lapor.pop("daftar", None)
    print(json.dumps(lapor, ensure_ascii=False, indent=2))
    return 0



def main():
    ap = argparse.ArgumentParser(
        description="Pencari lowongan multi-portal untuk agent Recruiter.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("search", help="cari lowongan")
    s.add_argument("-q", "--query", help="kata kunci role, mis. 'creative lead'")
    s.add_argument("-l", "--location", default=None,
                   help="lokasi tunggal, menimpa --area (mis. \"Bandung, Indonesia\")")
    s.add_argument("--area", default=AREA_DEFAULT,
                   help="preset area multi-lokasi: " + " | ".join(AREAS) + f" (default: {AREA_DEFAULT})")
    s.add_argument("--days", type=int, default=14,
                   help="umur maksimal lowongan (default: 14). Lowongan bertanggal tutup "
                        "(Kalibrr) tidak memakai jendela ini: lolos selama tanggal "
                        "tutupnya belum lewat")
    s.add_argument("--portal", default="all",
                   help="all | " + " | ".join(PORTALS) + " (default: all)")
    s.add_argument("--limit", type=int, default=None,
                   help="maksimal hasil per portal. Tanpa flag ini, tiap portal pakai "
                        "plafonnya sendiri ("
                        + ", ".join(f"{p.label} {p.limit_bawaan}" for p in PORTALS.values())
                        + ") karena biaya satu request beda-beda. Kalau diisi, angkamu "
                          "menang untuk semua portal")
    s.add_argument("--tanpa-prescreen", action="store_true",
                   help="matikan penyaringan judul di dalam alat. Default prescreen AKTIF "
                        "memakai daftar kata dari data/job-hunt/profil-prescreen.json. "
                        "Yang gugur selalu dilaporkan di `dibuang_prescreen`, tidak pernah "
                        "hilang diam-diam")
    s.add_argument("--format", default="json", choices=("json", "table"))
    s.add_argument("--state", default=STATE_PATH, help="path file dedup")
    s.add_argument("--mark-seen", action="store_true",
                   help="RAPUH, lebih baik pakai perintah `mark`. Menandai hasil pencarian INI, "
                        "dan portal tidak menjamin hasil yang sama antar panggilan")
    s.add_argument("--include-seen", action="store_true",
                   help="tampilkan juga lowongan yang sudah dinilai")
    s.add_argument("--hanya-baru", action="store_true",
                   help="perilaku lama: tampilkan HANYA yang belum pernah terlihat, "
                        "buang yang sudah punya entri di state walaupun belum dinilai "
                        "(`new` maupun `dikira`). Bukan default, sebab keduanya belum "
                        "pernah dinilai dari JD dan tetap berhak muncul. Untuk "
                        "pengecekan cepat saja")
    s.set_defaults(func=cmd_search)

    d = sub.add_parser("detail", help="ambil deskripsi lengkap satu lowongan")
    d.add_argument("--portal", required=True, help=" | ".join(PORTALS))
    d.add_argument("--id", required=True, help="id lowongan dari hasil search")
    d.add_argument("--format", default="json", choices=("json", "plain"))
    d.set_defaults(func=cmd_detail)

    bm = sub.add_parser("board-merge",
                        help="gabung lowongan baru ke papan dashboard tanpa menghapus yang lama. "
                             "SATU-SATUNYA cara sah menulis blok #job-data: bikin cadangan, "
                             "tulis, baca ulang dari disk, cocokkan; kalau tidak cocok papan "
                             "dikembalikan dan perintah gagal")
    bm.add_argument("--input", required=True, help="file JSON berisi lowongan yang sudah diskor")
    bm.add_argument("--board", default=BOARD_PATH, help="path dashboard.html")
    bm.add_argument("--state", default=STATE_PATH, help="path seen-jobs.json")
    bm.add_argument("--dry-run", action="store_true", help="hitung saja, jangan tulis")
    bm.set_defaults(func=cmd_board_merge)

    br = sub.add_parser("board-restore",
                        help="kembalikan blok #job-data dari file papan lain (cadangan "
                             "dashboard.backup-*.html atau hasil git show). Cuma bloknya, "
                             "HTML/JS papan saat ini dibiarkan. Pengganti `cp cadangan`")
    br.add_argument("--dari", required=True, help="file html sumber blok #job-data")
    br.add_argument("--board", default=BOARD_PATH, help="path dashboard.html")
    br.add_argument("--dry-run", action="store_true", help="hitung saja, jangan tulis")
    br.set_defaults(func=cmd_board_restore)

    bi = sub.add_parser("board-init",
                        help="buat dashboard Career HQ awal dari template kosong (tidak "
                             "menimpa dashboard yang sudah ada kecuali --force)")
    bi.add_argument("--board", default=BOARD_PATH, help="path tujuan dashboard.html")
    bi.add_argument("--template", default=TEMPLATE_BOARD_PATH, help="path dashboard.template.html")
    bi.add_argument("--nama", default=None, help="nama kandidat awal di meta papan")
    bi.add_argument("--force", action="store_true", help="timpa dashboard lama (tetap dibackup dulu)")
    bi.set_defaults(func=cmd_board_init)

    bu = sub.add_parser("board-upgrade-ui",
                        help="perbarui HTML/CSS/JS dashboard ke template terbaru sambil "
                             "menjaga blok #job-data dan semua tab riset user tetap utuh")
    bu.add_argument("--board", default=BOARD_PATH, help="path dashboard.html user")
    bu.add_argument("--template", default=TEMPLATE_BOARD_PATH, help="path dashboard.template.html")
    bu.add_argument("--force", action="store_true", help="tetap upgrade meski versi UI sama")
    bu.add_argument("--dry-run", action="store_true", help="simulasi saja, jangan tulis")
    bu.set_defaults(func=cmd_board_upgrade_ui)

    mk = sub.add_parser("mark",
                        help="tandai lowongan sudah terlihat, dari file (bukan pencarian ulang)")
    mk.add_argument("--input", required=True, action="append",
                    help="file hasil search atau shortlist. Boleh diulang untuk beberapa file")
    mk.add_argument("--state", default=STATE_PATH, help="path seen-jobs.json")
    mk.add_argument("--status", default=None, choices=("disaring", "kedaluwarsa"),
                    help="sekalian catat KEPUTUSAN, bukan cuma perjumpaan. `disaring` "
                         "= ditolak agent di Gate 4 sebelum sempat diskor (Talent Pool, "
                         "mass posting, agensi rekrutmen). `kedaluwarsa` = lowongan sudah "
                         "lewat umur. Tanpa flag ini perilaku `mark` persis seperti "
                         "sebelumnya. Status yang sudah lebih tinggi tidak pernah diturunkan")
    mk.add_argument("--alasan", default=None,
                    help=f"sebab penyaringan, WAJIB kalau --status diisi, maksimal "
                         f"{ALASAN_MAKS} karakter. Ditulis ke entri yang benar-benar naik saja")
    mk.add_argument("--dry-run", action="store_true", help="hitung saja, jangan tulis")
    mk.set_defaults(func=cmd_mark)

    stt = sub.add_parser("status",
                         help="ringkasan state: new, ranked, dilamar, dilewati")
    stt.add_argument("--state", default=STATE_PATH, help="path seen-jobs.json")
    stt.add_argument("--board", default=BOARD_PATH, help="path dashboard.html (dibaca saja)")
    stt.add_argument("--backfill", action="store_true",
                     help="naikkan lowongan yang sudah ada di papan tapi masih `new` di state. "
                          "Tujuannya mengikuti mutu_skor KARTU DI PAPAN: `ranked` untuk skor "
                          "penuh, `dikira` untuk skor sementara (dilaporkan terpisah sebagai "
                          "dinaikkan dan dinaikkan_ke_dikira). Tidak pernah menurunkan status "
                          "yang sudah lebih tinggi. Entri yang sudah `dikira` SENGAJA tidak "
                          "disentuh, jumlahnya dilaporkan sebagai dilewati_karena_dikira. "
                          "Kalau papan tidak terbaca, backfill DILEWATI seluruhnya, sebab "
                          "tujuan status tidak boleh ditebak")
    stt.add_argument("--pangkas", action="store_true",
                     help="pindahkan entri disaring dan kedaluwarsa yang lebih tua "
                          "dari --umur-arsip hari ke seen-jobs-arsip.json. Menolak jalan "
                          "kalau papan tidak terbaca, sebab id yang duduk di papan wajib "
                          "ditahan dan daftarnya cuma ada di papan")
    stt.add_argument("--umur-arsip", type=int, default=60,
                     help="ambang umur first_seen dalam hari untuk --pangkas")
    stt.add_argument("--arsip", default=ARSIP_PATH, help="path seen-jobs-arsip.json")
    stt.add_argument("--dry-run", action="store_true", help="hitung saja, jangan tulis")
    stt.add_argument("--format", default="table", choices=("json", "table"))
    stt.set_defaults(func=cmd_status)

    bl = sub.add_parser("backlog",
                        help="keluarkan lowongan yang ada di state tapi belum pernah "
                             "dinilai, tanpa mencari ulang ke portal. READ ONLY: "
                             "tidak pernah menulis state maupun papan")
    bl.add_argument("--state", default=STATE_PATH, help="path seen-jobs.json (dibaca saja)")
    bl.add_argument("--board", default=BOARD_PATH,
                    help="path dashboard.html, DIBACA SAJA, untuk mengecualikan lowongan "
                         "yang sudah duduk di papan")
    bl.add_argument("--umur-maks", type=int, default=14,
                    help="buang yang tanggal postingnya lebih tua dari N hari "
                         "(default: 14, sama dengan jendela /loker). Entri bertanggal "
                         "tutup (Kalibrr) tidak memakai batas ini: keluar selama "
                         "tanggal tutupnya belum lewat, dibuang kalau sudah lewat")
    bl.add_argument("--portal", default=None,
                    help="saring per portal: " + " | ".join(PORTALS)
                         + ". Portal nonaktif (" + ", ".join(PORTAL_NONAKTIF)
                         + ") tidak pernah ikut antre kecuali disebut eksplisit "
                           "di sini, itu jalan resmi membereskan sisa entri lama")
    bl.add_argument("--limit", type=int, default=None, help="ambil N teratas saja")
    bl.add_argument("--format", default="json", choices=("json", "table"))
    bl.add_argument("--out", default=None, help="tulis hasilnya ke file JSON")
    bl.set_defaults(func=cmd_backlog)

    pl = sub.add_parser("pulihkan",
                        help="kembalikan entri `disaring` ke `new` kalau alasan "
                             "penyaringannya sudah tidak berlaku. DEFAULTNYA DRY RUN, "
                             "tidak menulis apa pun tanpa --tulis. Pola pemulihannya "
                             "kebijakan per repo, jadi perintah ini MENOLAK jalan "
                             "(termasuk --dry-run) kecuali profil-prescreen.json "
                             "menyatakan \"pulihkan_aktif\": true")
    pl.add_argument("--state", default=STATE_PATH, help="path seen-jobs.json")
    pl.add_argument("--umur-maks", type=int, default=UMUR_PULIH_MAKS,
                    dest="umur_maks",
                    help="batas umur `posted` dalam hari (default: %d). Yang lebih "
                         "tua tidak pernah ikut, lowongan seumur itu praktis sudah "
                         "dicabut dari portal" % UMUR_PULIH_MAKS)
    pl.add_argument("--tulis", action="store_true",
                    help="benar-benar tulis ke state. Tanpa ini perintah cuma "
                         "menghitung dan menampilkan daftarnya")
    pl.add_argument("--dry-run", action="store_true",
                    help="hitung saja, jangan tulis. Ini sudah perilaku default, "
                         "dan kalau ikut disebut dia MENANG atas --tulis")
    pl.add_argument("--out", default=None,
                    help="tulis daftar kandidat ke file teks")
    pl.add_argument("--format", default="table", choices=("json", "table"))
    pl.set_defaults(func=cmd_pulihkan)

    h = sub.add_parser("health", help="cek portal masih hidup")
    h.add_argument("--format", default="table", choices=("json", "table"))
    h.set_defaults(func=cmd_health)

    args = ap.parse_args()
    try:
        return args.func(args)
    except KeyboardInterrupt:
        return 130
    except (PortalError, OSError, json.JSONDecodeError) as e:
        # Jaring terakhir. Sampai 1 September 2026 blok ini cuma menangkap
        # KeyboardInterrupt, jadi kegagalan biasa (file hilang, JSON rusak)
        # keluar sebagai traceback Python. Exit code-nya memang 1, tapi agent
        # yang membacanya tidak dapat pesan yang bisa dilaporkan apa adanya ke
        # user, dan itu memancing dia menambal sendiri.
        print(json.dumps({"ok": False, "error": f"{type(e).__name__}: {e}"},
                         ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
