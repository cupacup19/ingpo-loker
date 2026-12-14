#!/usr/bin/env python3
"""
docx_edit.py - helper Recruiter untuk edit copywriting CV/Resume .docx
TANPA mengubah format (font, ukuran, margin, layout, tabel).

Tidak pernah menimpa file template asli: mode 'apply' wajib output ke path
BERBEDA dari input.

Mode:
  dump   : tampilkan tiap paragraf (indeks, style, teks) + sel tabel.
           Agent baca ini untuk tahu paragraf mana yang mau diubah.
  apply  : terapkan map {indeks: "teks baru"} dari file JSON, simpan ke output.
           Format paragraf dipertahankan (ambil formatting run pertama,
           sisanya dihapus, teks baru ditaruh di run pertama).

Contoh:
  python3 tools/docx_edit.py dump  "data/cv-master/cv.docx"
  python3 tools/docx_edit.py apply "data/cv-master/cv.docx" "data/outputs/cv/2026-06-01-acme-designer.docx" edits.json

Format edits.json:
  { "paragraphs": { "12": "teks bullet baru", "13": "..." },
    "tables": { "0": { "1,2": "teks sel baru" } } }
"""
import json
import os
import sys

try:
    from docx import Document
except ImportError:
    sys.stderr.write(
        "ERROR: library 'python-docx' belum terpasang di Python yang dipakai.\n"
        "Jalankan dulu: python3 tools/setup_env.py --install-docx\n"
        "Lalu jalankan skrip ini memakai Python dari .venv lokal:\n"
        "  Mac/Linux: .venv/bin/python tools/docx_edit.py ...\n"
        "  Windows:   .venv\\Scripts\\python.exe tools\\docx_edit.py ...\n"
    )
    sys.exit(2)


def iter_block_paragraphs(doc):
    """Semua paragraf body (di luar tabel), terindeks stabil sesuai urutan dokumen."""
    return list(doc.paragraphs)


def set_paragraph_text(paragraph, new_text):
    """Ganti teks paragraf, pertahankan formatting run pertama. Kalau tak ada run,
    buat run baru (warisi style paragraf)."""
    runs = paragraph.runs
    if not runs:
        paragraph.add_run(new_text)
        return
    runs[0].text = new_text
    for r in runs[1:]:
        r.text = ""
        r._element.getparent().remove(r._element)


def cmd_dump(path):
    doc = Document(path)
    print(f"# DUMP: {path}\n")
    print("## BODY PARAGRAPHS (indeks : [style] : teks)")
    for i, p in enumerate(doc.paragraphs):
        style = p.style.name if p.style else "?"
        txt = p.text.replace("\n", " ")
        print(f"[{i}] [{style}] {txt}")
    if doc.tables:
        print("\n## TABLES (tbl_idx | row,col : teks)")
        for ti, tbl in enumerate(doc.tables):
            for ri, row in enumerate(tbl.rows):
                for ci, cell in enumerate(row.cells):
                    ct = cell.text.replace("\n", " ").strip()
                    if ct:
                        print(f"[{ti}] {ri},{ci}: {ct}")


def cmd_apply(src, dst, edits_json):
    if os.path.abspath(src) == os.path.abspath(dst):
        sys.exit("ERROR: output harus berbeda dari template asli. Jangan timpa template.")
    with open(edits_json, encoding="utf-8") as f:
        edits = json.load(f)
    doc = Document(src)
    paras = doc.paragraphs
    changed = 0
    for idx, new_text in (edits.get("paragraphs") or {}).items():
        i = int(idx)
        if 0 <= i < len(paras):
            set_paragraph_text(paras[i], new_text)
            changed += 1
        else:
            print(f"WARN: indeks paragraf {i} di luar jangkauan, dilewati")
    for ti, cells in (edits.get("tables") or {}).items():
        tbl = doc.tables[int(ti)]
        for rc, new_text in cells.items():
            r, c = (int(x) for x in rc.split(","))
            cell = tbl.rows[r].cells[c]
            if cell.paragraphs:
                set_paragraph_text(cell.paragraphs[0], new_text)
                for extra in cell.paragraphs[1:]:
                    set_paragraph_text(extra, "")
                changed += 1
    dst_dir = os.path.dirname(os.path.abspath(dst))
    if dst_dir:
        os.makedirs(dst_dir, exist_ok=True)
    doc.save(dst)
    print(f"OK: {changed} blok diubah. Tersimpan ke {dst} (format dipertahankan).")


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    mode = sys.argv[1]
    if mode == "dump":
        cmd_dump(sys.argv[2])
    elif mode == "apply":
        if len(sys.argv) < 5:
            sys.exit("apply butuh: <src> <dst> <edits.json>")
        cmd_apply(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        sys.exit(f"mode tak dikenal: {mode}")


if __name__ == "__main__":
    main()
