---
name: loker
description: Cari lowongan kerja terbaru di LinkedIn, Jobstreet, dan Kalibrr lalu beri skor kecocokan ke papan Career HQ. Argumen opsional: role, hari, luas, status, backlog, draft.
---

# /loker

Argumen = teks yang ditulis user sesudah `/loker` (boleh kosong).

1. Pastikan user sudah `/setup` (`data/profil-kandidat.md`, `data/job-hunt/profil-prescreen.json`, `data/job-hunt/keyword-bank.json` ada). Jika belum, jalankan alur `/setup` (`instruksi/task-0-setup.md`) lebih dulu.
2. Baca `.claude/agents/recruiter.md` (abaikan frontmatter), `.claude/commands/loker.md`, `instruksi/task-6-job-hunting.md`, dan (khusus `backlog`) `instruksi/task-6-backlog.md`. Jika ada konflik, `instruksi/task-6-job-hunting.md` yang menang.
3. Kerjakan langsung di percakapan ini tanpa membuat subagent.
4. Blok `#job-data` di `data/outputs/career-hq/dashboard.html` HANYA boleh ditulis lewat `tools/job_hunt.py board-merge`.
5. Laporkan singkat dalam bahasa Indonesia sesuai format TASK 6 langkah 9.
