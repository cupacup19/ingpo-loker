#!/usr/bin/env python3
"""Pembungkus pagar #job-data lintas OS untuk Antigravity (.agents/hooks.json).

PostToolUse di Antigravity mengharapkan keluaran JSON `{}` yang bersih.
Skrip ini mencari root repo secara relatif terhadap lokasinya sendiri (tanpa
hardcode path lokal), menjalankan pemeriksaan `papan_sidik.periksa_dan_pulihkan`
pada `data/outputs/career-hq/dashboard.html`, lalu mencetak `{}` dan exit 0.
"""
import os
import sys


def main():
    proyek = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    alat = os.path.join(proyek, "tools")
    papan = os.path.join(proyek, "data", "outputs", "career-hq", "dashboard.html")
    sys.path.insert(0, alat)
    try:
        import papan_sidik
        papan_sidik.periksa_dan_pulihkan(papan)
    except Exception:
        pass
    print("{}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
