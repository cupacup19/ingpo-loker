---
name: setup
description: Setup awal ingpo-loker untuk user baru (profil kandidat, filter prescreen, bank keyword, dashboard Career HQ).
---

# /setup

1. Baca `instruksi/task-0-setup.md` sampai selesai dan ikuti semua langkahnya secara berurutan di percakapan ini.
2. Gunakan bahasa Indonesia yang santai, jelas, dan ramah pengguna non-IT.
3. Jangan menyuruh user mengedit JSON manual; susun otomatis `data/profil-kandidat.md`, `data/job-hunt/profil-prescreen.json`, dan `data/job-hunt/keyword-bank.json` dari CV dan jawaban user.
4. Jalankan `tools/setup_env.py --init-data` (plus `--install-docx` bila ada CV `.docx`), `tools/job_hunt.py board-init`, dan `tools/job_hunt.py health`.
