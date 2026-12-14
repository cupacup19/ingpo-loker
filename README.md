# ingpo-loker

> **English** | [Bahasa Indonesia](README.id.md)

A local-first AI career and job-search assistant that runs **100% on your own computer** (Windows and macOS). Built so anyone can use it comfortably, even without an IT background.

All of your personal data (CVs, candidate profile, job listings, application statuses, and interview notes) stays **strictly on your local machine** inside the `data/` folder and is never uploaded to any external server.

---

## Key Features

1. **Automated Job Hunting + Job-Fit Scoring (`/loker`)**
   - Pulls active job openings from **LinkedIn**, **Jobstreet**, and **Kalibrr** across Indonesia (Jakarta/Tangsel, Jabodetabek, Bandung, Surabaya, Yogyakarta, Semarang, Bali, Medan, Makassar, Remote, nationwide Indonesia, or a custom area).
   - Automatically deduplicates listings across days and across portals, then assigns a **job-fit score (/100)** complete with **strengths**, **honest gaps**, and **key flags** (Talent Pool, recruitment agency, language requirement, salary range).
2. **Local Career HQ Dashboard (`scripts/Buka-Dashboard`)**
   - Clean local web interface (`http://localhost:8765`) with two workspaces: **Job Board** (`Papan lowongan`) and **Company Research** (`Riset lamaran`).
   - Marking a job as Applied (`Dilamar`) or Skipped (`Lewati`) in the dashboard writes straight to your local state so the AI automatically respects it on the next run.
3. **Company Research & Structured Interview Prep (`/int-prep`)**
   - Generates a consistent **12-section interview guide** (company profile, role breakdown, key people, competitors, salary strategy, CV bridge, honest gaps, STAR self-introduction in ID & EN, role-specific + HR FAQ practice questions in ID & EN, reverse questions in ID & EN, and verified sources) plus **7 conditional by-stage modules** as your application progresses.
4. **Resume Polishing & In-Place `.docx` Editing Without Breaking Layout**
   - Builds ATS-friendly resumes following **Harvard Resume Rules** and Google's **X-Y-Z formula**.
   - Edits your existing `.docx` resume text in-place (`tools/docx_edit.py`) while preserving fonts, margins, tables, and layout, and never overwrites your master CV.
5. **Cover Letters, ATS Checker (`/100`), Red Flag Checker, and Hiring Copy**
   - Drafts tailored formal cover letters directly from your master CV and a job description (JD).
   - Audits your CV's ATS readiness out of 100 with a prioritized list of concrete fixes.
   - Helps evaluate recruitment process red flags while you are interviewing.
   - Writes open-recruitment announcements if you or your team are hiring.

---

## Recommended AI Apps & Accounts

> **Important Recommendation:** For the highest-quality job analysis, CV revisions, and interview research alongside the smoothest setup experience, **using a paid AI subscription is strongly recommended** (such as Claude Pro/Max, ChatGPT Plus/Pro, or paid Gemini).

You only need **one** of the following apps to open the `ingpo-loker` folder:

- **Easiest for non-technical users:**
  - **Claude Desktop** (using **Code** / **Cowork** mode with local folder and terminal access)
  - **Codex App** (OpenAI)
  - **Antigravity Desktop** (Google)
- **For developers / technical users:**
  - **VS Code**, **Antigravity IDE**, **Orca**, **T3 Code**, or **Claude Code CLI**

*(Note: standard browser-only AI chats that cannot access local folders or run local scripts are not supported in v1.0 yet.)*

---

## One-Time Prerequisites

1. **Install Python 3** (free, if you do not have it yet):
   - Download from [python.org/downloads](https://www.python.org/downloads/).
   - **Windows users:** on the first installer screen, be sure to check **"Add python.exe to PATH"** before clicking *Install Now*.
2. **Download `ingpo-loker`:**
   - **Easiest way (no Git needed):** click the green **Code** button on this GitHub page -> choose **Download ZIP** -> extract it anywhere you like (e.g., `Documents/ingpo-loker`).
   - **Via Git (optional):**
     ```bash
     git clone https://github.com/cupacup19/ingpo-loker.git
     ```

---

## Get Started in 3 Steps

1. **Open the `ingpo-loker` folder** in your chosen AI app (Claude Desktop Code/Cowork, Codex, Antigravity Desktop, VS Code, Orca, or T3 Code).
2. **Run the initial setup command in the AI chat:**
   ```text
   /setup
   ```
   *(Or simply type: "Help me set up ingpo-loker".)*
   The AI walks you through onboarding in plain language:
   - Asks you to place your CV (`.docx`, `.pdf`, or `.md`) into `data/cv-master/` (or paste your CV text into chat).
   - Asks 4-5 quick questions (city/target area, target roles, industries to exclude, languages, and optional salary range).
   - Automatically generates all configuration files and your empty dashboard. **You never need to edit JSON files manually.**
3. **Start searching for jobs & open the dashboard:**
   - Type `/loker` in the AI chat to fetch and score matching openings.
   - Open the `scripts/` folder and **double-click**:
     - **Windows:** `Buka-Dashboard.bat`
     - **macOS:** `Buka-Dashboard.command`
     *(First time on macOS: if Gatekeeper warns you, right-click the file -> choose **Open** -> click **Open**.)*

---

## Daily Commands

| Command / Example Prompt | What It Does |
|---|---|
| `/setup` | Initial onboarding or updating your candidate profile |
| `/loker` | Search last 14 days (LinkedIn, Jobstreet, Kalibrr) + score jobs into the dashboard |
| `/loker 7` | Search last 7 calendar days |
| `/loker luas` | Broader sweep including optional backup keywords |
| `/loker digital marketing` | Add one extra role keyword alongside your core keyword bank |
| `/loker status` | Show summary counts (new, queued, ranked, applied, skipped) without calling portals |
| `/loker backlog` | Continue fetching full JDs from your local unreviewed queue |
| `/loker draft` | Preview scored shortlist in chat first without writing to the dashboard |
| `/int-prep CompanyName` | Research the company + create a 12-section interview guide tab in Career HQ |
| `/int-prep CompanyName [JD URL]` | Same as above while analyzing the linked job description |
| `/int-prep CompanyName update` | Add post-interview intel, schedule details, or offer analysis to an existing tab |
| `"Check my CV ATS score"` | Audit ATS compatibility (/100) + prioritized improvement checklist |
| `"Tailor my .docx CV for this JD"` | Edit `.docx` CV copy in-place without breaking formatting (saved as a new file) |
| `"Write a cover letter for this JD"` | Draft a formal cover letter grounded in your master CV and the JD |
| `"Write a hiring post for role X"` | Draft open-recruitment copy for LinkedIn/Instagram |
| `/update` | Check and install the latest GitHub updates safely without touching `data/` |

---

## Safe Updates & Patches Without Losing Your Data

`ingpo-loker` strictly separates the **Engine Layer** (code, prompts, dashboard template) from your **Personal Data Layer** (everything inside `data/`). Whenever portal parsers are fixed, bugs are patched, or UI improvements ship on GitHub, **your local data is never overwritten or deleted**.

Update in whichever way feels easiest:
1. **In AI chat:** type `/update` (or say *"update ingpo-loker"*).
2. **Double-click (without opening an AI app):** open `scripts/` and double-click:
   - **Windows:** `Update-Aplikasi.bat`
   - **macOS:** `Update-Aplikasi.command`

**What the updater does automatically:**
- Works for both **Download ZIP** users and **`git clone`** users.
- Creates a timestamped safety backup (`dashboard.html`, `seen-jobs.json`, profile, and inventory) in `data/backups/pre-update-.../` before changing any file.
- Updates only allowlisted engine files and **skips 100% of `data/` and `.venv/`**.
- If the Career HQ UI template has a newer version, automatically runs `board-upgrade-ui` to migrate your entire job list (`#job-data`, verified via sha256) and all company research tabs into the new UI with zero data loss.

---

## Optional `.docx` Editing Support

Job hunting and the Career HQ dashboard work out of the box with zero extra dependencies. Editing `.docx` files in-place requires `python-docx`, which is installed automatically into an isolated local `.venv/` folder (never modifying your system Python).

The AI will set this up when needed, or you can double-click:
- **Windows:** `scripts/Siapkan-Edit-Docx.bat`
- **macOS:** `scripts/Siapkan-Edit-Docx.command`

---

## Privacy & Security

- All CVs, candidate profiles, job history, and research archives stay strictly inside your local `data/` folder (fully ignored by `.gitignore`).
- Master CVs in `data/cv-master/` are read-only: the AI never overwrites your original files.
- The local dashboard server (`tools/job_board_server.py`) binds only to `127.0.0.1` (localhost) and is unreachable from external networks.

---

## License

Released openly under the [MIT License](LICENSE).
