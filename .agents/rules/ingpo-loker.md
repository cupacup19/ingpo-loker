# Aturan Khusus Antigravity untuk ingpo-loker

Melengkapi `AGENTS.md`, bukan menggantikannya.

1. **Peran Recruiter dijalankan langsung di percakapan ini.** Baca `.claude/agents/recruiter.md` dan file instruksi yang sesuai di `instruksi/` (abaikan frontmatter `model`, `tools`). Jangan membuat subagent terpisah kecuali user meminta.
2. **Padanan nama tool** di instruksi: `Read` = `read_file`/`view_file`, `Bash` = `run_command`, `Edit` = `edit_file`, `Write` = `write_file`, `AskUserQuestion` = `ask_question`, `WebSearch` = `search_web`.
3. **Pagar `#job-data`:** blok `#job-data` di `data/outputs/career-hq/dashboard.html` HANYA boleh diubah lewat `tools/job_hunt.py` (`board-merge`, `board-restore`, `board-init`, `board-upgrade-ui`). Sesudah menyunting `dashboard.html` untuk riset perusahaan, cek apakah ada file baru `data/outputs/career-hq/job-data.ditolak-*`; jika ada, laporkan ke user.
4. **Cek em dash** sebelum menyerahkan dokumen akhir: pastikan tidak ada karakter em dash (U+2014).
5. **Model & Effort:** untuk `/loker` run penuh, `/loker backlog`, `/int-prep`, dan pembuatan CV/ATS, disarankan memakai model reasoning tingkat tinggi (High) agar analisis `gap` dan riset mendalam.
