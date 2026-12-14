#!/usr/bin/env python3
"""Penjaga blok #job-data di data/outputs/career-hq/dashboard.html.

Jalan SESUDAH tiap Bash, Edit, Write, MultiEdit, dan NotebookEdit (PostToolUse
dan PostToolUseFailure). Memeriksa sha256 blok #job-data di disk terhadap
salinan sah terakhir (`job-data.sah.json`) yang ditulis `tools/job_hunt.py`.

  cocok        diam, tidak ada output
  belum ada    sidik jari dibuat dari isi papan saat ini, satu baris info
  beda         HANYA blok #job-data dikembalikan ke versi sah, isi yang
               ditolak disimpan ke job-data.ditolak-*.txt, peringatan keras
               ke user dan ke agent

Tidak pernah memblokir dan tidak pernah bertanya. Exit code selalu 0.
"""
import json
import os
import sys


def lapor(event, untuk_user, untuk_agent):
    print(json.dumps({
        "systemMessage": untuk_user,
        "hookSpecificOutput": {
            "hookEventName": event,
            "additionalContext": untuk_agent,
        },
    }, ensure_ascii=False))


def main():
    try:
        masukan = json.load(sys.stdin)
    except Exception:
        masukan = {}
    event = masukan.get("hook_event_name") or "PostToolUse"

    proyek = os.environ.get("CLAUDE_PROJECT_DIR") or os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", ".."))
    alat = os.path.join(proyek, "tools")
    papan = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        proyek, "data", "outputs", "career-hq", "dashboard.html")

    sys.path.insert(0, alat)
    try:
        import papan_sidik
    except ImportError:
        if os.path.exists(papan):
            lapor(event,
                  "Pagar #job-data MATI: papan_sidik.py tidak ketemu di %s." % alat,
                  "Hook jaga-job-data.py tidak bisa memuat papan_sidik.py, jadi blok "
                  "#job-data tidak terjaga. Beri tahu user.")
        return 0

    hasil = papan_sidik.periksa_dan_pulihkan(papan)
    aksi = hasil.get("aksi")

    if aksi == "dipulihkan":
        lapor(event,
              "PERINGATAN pagar #job-data: blok #job-data di dashboard.html diubah di "
              "luar job_hunt.py dan sudah DIKEMBALIKAN ke versi sah terakhir (%s, oleh "
              "%s). Bagian HTML/JS lain tidak disentuh. Isi yang ditolak disimpan di %s."
              % (hasil.get("sah_sejak"), hasil.get("sah_oleh"),
                 hasil.get("salinan_ditolak")),
              "Tool call barusan mengubah blok #job-data di dashboard.html tanpa lewat "
              "job_hunt.py. Hook sudah mengembalikan blok itu ke versi sah terakhir, "
              "jadi perubahan itu TIDAK berlaku. Blok #job-data hanya boleh ditulis "
              "lewat `tools/job_hunt.py board-merge` (atau `board-restore` / "
              "`board-upgrade-ui`). Jangan ulangi dengan cara lain dan sebutkan "
              "peringatan pagar ini ke user. Isi yang ditolak tersimpan di %s."
              % hasil.get("salinan_ditolak"))
    elif aksi == "gagal":
        lapor(event,
              "PERINGATAN pagar #job-data: %s" % hasil.get("pesan"),
              "Hook jaga-job-data.py tidak bisa memeriksa atau memulihkan blok "
              "#job-data: %s Beri tahu user apa adanya, jangan menambal blok itu "
              "dengan tangan." % hasil.get("pesan"))
    elif aksi == "dibuat":
        print(json.dumps({
            "systemMessage": "Pagar #job-data: sidik jari awal dibuat dari isi papan "
                             "saat ini (sha256 %s)." % hasil.get("sha256", "")[:12],
        }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
