#!/usr/bin/env python3
"""
job_board_server.py - server lokal kecil untuk Career HQ (ingpo-loker).

Kenapa ada: dashboard yang dibuka lewat file:// TIDAK bisa menulis ke disk, jadi
centang "sudah dilamar" cuma hidup di browser dan agent tidak pernah tahu. Kalau
dashboard yang sama disajikan lewat http://localhost, centangnya bisa dikirim ke
sini dan langsung ditulis ke data/job-hunt/seen-jobs.json. Agent membaca file itu,
jadi centangmu langsung jadi fakta yang dia tahu di aksi berikutnya.

Pakai:
    python3 tools/job_board_server.py
    lalu buka http://localhost:8765

Hanya mendengarkan di 127.0.0.1 (tidak bisa diakses dari jaringan lain).
Stdlib saja, tanpa dependency. Ctrl+C untuk berhenti.
"""

import http.server
import json
import os
import shutil
import socketserver
import sys
import threading
import webbrowser
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, ".."))
BOARD_DIR = os.path.join(REPO, "data", "outputs", "career-hq")
TEMPLATE_BOARD = os.path.join(REPO, "templates-app", "dashboard.template.html")
# Bisa ditimpa lewat env supaya pengujian tidak pernah menyentuh state asli.
STATE_PATH = os.environ.get("CAREER_HQ_STATE") or os.path.join(
    REPO, "data", "job-hunt", "seen-jobs.json")
PORT = int(os.environ.get("CAREER_HQ_PORT", "8765"))

sys.path.insert(0, HERE)
try:
    from job_hunt import PERINGKAT_STATUS, peringkat
except Exception as e:  # noqa: BLE001
    sys.stderr.write(
        "Gagal mengimpor aturan peringkat status dari job_hunt.py: %s\n"
        "Server TIDAK dijalankan. Tanpa aturan itu, klik di dashboard bisa\n"
        "menurunkan status dan menghapus catatan 'dilamar'. Pastikan %s ada.\n"
        % (e, os.path.join(HERE, "job_hunt.py")))
    raise SystemExit(1)

STATUS_SAH = {"baru", "ranked", "disaring", "dilamar", "dilewati", "kedaluwarsa"}

_lock = threading.Lock()


def pastikan_dashboard():
    """Kalau dashboard belum ada di data/, siapkan otomatis dari template kosong."""
    board_path = os.path.join(BOARD_DIR, "dashboard.html")
    if os.path.isfile(board_path):
        return True
    if not os.path.isfile(TEMPLATE_BOARD):
        return False
    os.makedirs(BOARD_DIR, exist_ok=True)
    shutil.copyfile(TEMPLATE_BOARD, board_path)
    try:
        import papan_sidik
        with open(board_path, encoding="utf-8") as f:
            papan_sidik.simpan_sidik(board_path, f.read(), "server: init otomatis")
    except Exception:
        pass
    return True


def baca_state():
    if not os.path.exists(STATE_PATH):
        return {"seen": {}}
    try:
        with open(STATE_PATH, encoding="utf-8") as f:
            state = json.load(f)
        state.setdefault("seen", {})
        return state
    except (json.JSONDecodeError, OSError):
        return {"seen": {}}


def tulis_state(state):
    """Tulis lewat file sementara lalu rename, supaya state tidak pernah setengah
    jadi kalau server mati di tengah penulisan."""
    os.makedirs(os.path.dirname(os.path.abspath(STATE_PATH)), exist_ok=True)
    tmp = STATE_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, STATE_PATH)


def ubah_status(state, kunci, status, batalkan=False, catatan=None):
    """Logika perubahan status, terpisah dari soket. Kembalikan (kode, payload).

    Aturan penting: status hanya boleh NAIK. Penurunan ditolak dengan 409 kecuali
    permintaannya membawa `batalkan: true` (konfirmasi dua klik di dashboard).
    """
    if status not in STATUS_SAH:
        return 400, {"error": f"status '{status}' tidak sah",
                     "sah": sorted(STATUS_SAH)}

    seen = state.setdefault("seen", {})
    if kunci not in seen:
        return 404, {"error": f"lowongan '{kunci}' tidak ada di state"}

    entry = seen[kunci]
    lama = entry.get("status", "new")

    turun = peringkat(status) < peringkat(lama)
    if turun and batalkan is not True:
        return 409, {
            "error": (f"status '{lama}' tidak bisa diturunkan jadi '{status}' "
                      "tanpa pembatalan eksplisit"),
            "status_sekarang": lama,
            "butuh": "batalkan",
        }

    if status != lama:
        if turun:
            entry["status_sebelumnya"] = lama
        entry["status"] = status
        entry["status_diubah"] = datetime.now().strftime("%Y-%m-%d %H:%M")

    if isinstance(catatan, str) and catatan.strip():
        entry["catatan"] = catatan.strip()[:500]

    payload = {"ok": True, "id": kunci, "status": status}
    if turun:
        payload["dibatalkan_dari"] = lama
    return 200, payload


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=BOARD_DIR, **kw)

    def log_message(self, fmt, *args):
        if self.path.startswith("/api/"):
            sys.stderr.write("  %s %s\n" % (self.command, self.path))

    def _json(self, code, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/":
            self.path = "/dashboard.html"
        if self.path == "/api/status":
            state = baca_state()
            return self._json(200, {
                "status": {k: v.get("status") for k, v in state["seen"].items()},
                "catatan": {k: v.get("catatan") for k, v in state["seen"].items()
                            if v.get("catatan")},
            })
        return super().do_GET()

    def do_POST(self):
        if self.path != "/api/status":
            return self._json(404, {"error": "endpoint tidak dikenal"})

        panjang = int(self.headers.get("Content-Length") or 0)
        if panjang <= 0 or panjang > 65536:
            return self._json(400, {"error": "body kosong atau kebesaran"})
        try:
            req = json.loads(self.rfile.read(panjang).decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError) as e:
            return self._json(400, {"error": f"JSON tidak valid: {e}"})

        kunci = req.get("id")
        if not isinstance(kunci, str) or not kunci:
            return self._json(400, {"error": "field 'id' wajib"})

        with _lock:
            state = baca_state()
            kode, payload = ubah_status(state, kunci, req.get("status"),
                                        batalkan=req.get("batalkan") is True,
                                        catatan=req.get("catatan"))
            if kode == 200:
                tulis_state(state)

        return self._json(kode, payload)


def sudah_jalan(port):
    """True kalau yang menempati port itu memang Career HQ, bukan aplikasi lain."""
    import urllib.error
    import urllib.request
    try:
        with urllib.request.urlopen(
                f"http://127.0.0.1:{port}/api/status", timeout=2) as r:
            return "status" in json.loads(r.read().decode("utf-8"))
    except (urllib.error.URLError, OSError, ValueError, json.JSONDecodeError):
        return False


def main():
    if not pastikan_dashboard():
        print(f"Dashboard dan template tidak ditemukan di {BOARD_DIR}", file=sys.stderr)
        return 1

    socketserver.TCPServer.allow_reuse_address = True
    url = f"http://localhost:{PORT}/"
    try:
        srv = socketserver.TCPServer(("127.0.0.1", PORT), Handler)
    except OSError as e:
        if sudah_jalan(PORT):
            print(f"Career HQ sudah jalan di {url}, membuka dashboard.", flush=True)
            if not os.environ.get("CAREER_HQ_NO_BROWSER"):
                try:
                    webbrowser.open(url)
                except Exception:
                    pass
            return 0
        print(f"Port {PORT} dipakai proses lain: {e}", file=sys.stderr)
        print(f"Pakai port lain: CAREER_HQ_PORT=8790 python3 tools/{os.path.basename(__file__)}",
              file=sys.stderr)
        return 1

    n = len(baca_state()["seen"])
    print(f"Career HQ jalan di {url}", flush=True)
    print(f"State: {STATE_PATH} ({n} lowongan)", flush=True)
    print("Centang 'sudah dilamar' di dashboard langsung tertulis ke state.", flush=True)
    print("Ctrl+C untuk berhenti.\n", flush=True)
    if not os.environ.get("CAREER_HQ_NO_BROWSER"):
        try:
            webbrowser.open(url)
        except Exception:
            pass
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nBerhenti.")
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
