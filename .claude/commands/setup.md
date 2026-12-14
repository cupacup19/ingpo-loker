---
description: Setup awal ingpo-loker untuk user baru (profil, filter, keyword, dashboard)
---

# /setup

Jalankan onboarding user baru sesuai `instruksi/task-0-setup.md`.

- Baca `instruksi/task-0-setup.md` sampai selesai dan ikuti semua langkahnya secara berurutan.
- Gunakan bahasa Indonesia yang santai, jelas, dan mudah dipahami pengguna non-IT.
- Jangan meminta user mengedit file JSON secara manual: kamu yang menyusun `data/profil-kandidat.md`, `data/job-hunt/profil-prescreen.json`, dan `data/job-hunt/keyword-bank.json` berdasarkan CV dan jawaban singkat user.
- Jalankan `tools/setup_env.py --init-data` (dan `--install-docx` jika user memakai CV `.docx`), `tools/job_hunt.py board-init`, serta `tools/job_hunt.py health` untuk memverifikasi semuanya siap pakai.
