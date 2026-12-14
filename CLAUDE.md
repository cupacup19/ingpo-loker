@AGENTS.md

## Catatan Khusus Claude Code & Claude Desktop (Code / Cowork)
- Gunakan subagent `.claude/agents/recruiter.md` untuk `/loker` dan pembuatan dokumen lamaran.
- **Pengecualian:** `/int-prep` dan riset perusahaan (TASK 5 & TASK 7) WAJIB dikerjakan di percakapan utama (main thread) yang memiliki akses WebSearch/WebFetch.
- Hook `.claude/hooks/jaga-job-data.py` aktif otomatis sesudah tool call untuk menjaga integritas blok `#job-data` di `data/outputs/career-hq/dashboard.html`.
