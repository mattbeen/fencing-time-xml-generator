# Fencing Time XML Generator

Convert competitor CSV files into XML for import into [Fencing Time](https://www.fencingtime.com/). Supports both **individual** and **team** events via a Streamlit web UI, with a CLI for individual events.

**Live demo:** [fencing-time-xml-generator.streamlit.app](https://fencing-time-xml-generator-pdbh4l7tr6vtkevyessybt.streamlit.app/)

## Requirements

- Python 3.12+
- [uv](https://docs.astral.sh/uv/) (recommended) or pip

## Setup

```bash
git clone <repo-url>
cd fencing-time
uv sync
```

Or with pip:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

## Streamlit app

```bash
uv run streamlit run streamlit_app.py
```

The app has two tabs:

1. **Individual events** — one row per fencer; one XML file per `event` value.
2. **Team events** — one row per fencer; rows sharing a `team_id` are grouped into one team event XML.

### Workflow

1. Fill in competition metadata (year, dates, weapon, category, etc.).
2. Upload a CSV (sample files are available for download on each page).
3. Review and edit rows in the paginated preview if needed.
4. Click **Generate** to validate all rows and build XML.
5. Download the ZIP of generated files.

If any row fails validation, no XML is written. Fix the CSV and re-upload; errors stay visible until the next successful generation.

Generated ZIP names include the competition date, e.g. `fencing_time_events_20260531.zip`.

## CSV formats

### Individual events

Required columns:

| Column | Description |
|---|---|
| `id` | Fencer ID (zero-padded to 5 digits in output) |
| `first_name` | Given name |
| `chn_name` | Chinese name (appended to given name in `Prenom`) |
| `last_name` | Surname |
| `sex` | `M` or `F` |
| `club` | Club name |
| `birth` | Date of birth (day/month/year, e.g. `14/4/2020`) |
| `event` | Event code used as the XML filename (e.g. `U5MF`) |

Sample: [`resources/individual_list_sample.csv`](resources/individual_list_sample.csv)

Output root element: `BaseCompetitionIndividuelle`, with fencers in `<Tireurs>`.

### Team events

Required columns:

| Column | Description |
|---|---|
| `event` | Event code (e.g. `TMF`) |
| `team_id` | Team identifier (e.g. `T001`) |
| `team_name` | Team name |
| `team_country` | Team nation code (alias: `team_nation`) |
| `team_club` | Team club |
| `short_title` | Short event title (alias: `titre_court`) |
| `long_title` | Long event title (alias: `titre_long`) |
| `sex` | `M` or `F` |
| `id` | Fencer ID |
| `last_name` | Surname |
| `first_name` | Given name |
| `chn_name` | Chinese name (appended to given name in `Prenom`) |
| `nation` | Fencer nation code |
| `licence` | Licence number |
| `birth` | Date of birth |

Sample: [`resources/team_list_sample.csv`](resources/team_list_sample.csv)

Output root element: `BaseCompetitionParEquipes`, with separate `<Equipes>` and `<Tireurs>` blocks. Each fencer includes an `Equipe="..."` attribute matching the team `ID`.

Accepts `.csv`, `.xlsx`, and `.xls` input files.

## Project layout

```text
app_pages/                  Streamlit pages (individual / team)
fencing_time_convert.py     Individual event conversion + CLI
fencing_time_team_convert.py Team event conversion
fencing_time_utils.py       Shared date/ZIP helpers
streamlit_app.py            App entry point
streamlit_shared.py         Shared UI (upload, preview, generate, download)
resources/                  Sample CSV files for the UI
```

## Deployment

This app is a **Streamlit** server with persistent WebSocket sessions. **Vercel is not a good fit** — it is built for stateless serverless functions and static/SSR frontends, not long-running Python processes.

### Deploy from GitHub

**GitHub stores your code; it does not run Streamlit apps by itself.** GitHub Pages only serves static files (HTML/JS), so you cannot run `streamlit run` there without rewriting the app (e.g. stlite/WebAssembly).

The usual “deploy on GitHub” workflow for Streamlit:

```text
GitHub repo  →  Streamlit Community Cloud  →  public app URL
     ↑                    │
     └──── git push ──────┘   (auto-redeploy)
```

Steps:

1. Create a GitHub repo and push this project:
   ```bash
   git init
   git add .
   git commit -m "Initial commit"
   git remote add origin git@github.com:YOUR_USER/fencing-time.git
   git push -u origin main
   ```
2. Go to [share.streamlit.io](https://share.streamlit.io) and sign in with the **same GitHub account**.
3. **Create app** → choose your repo, branch (`main`), and main file: **`streamlit_app.py`**.
4. Advanced settings → **Python 3.12**.
5. Deploy. Example live app: [fencing-time-xml-generator.streamlit.app](https://fencing-time-xml-generator-pdbh4l7tr6vtkevyessybt.streamlit.app/)

Every push to the linked branch triggers a redeploy. You manage the app from the Streamlit Cloud dashboard; no extra GitHub Actions workflow is required.

**GitHub Pages** is not recommended for this project unless you port the UI to a static stack. **GitHub Actions** is optional (run tests on push, or deploy to Render/Fly), but Streamlit Cloud is the simplest path when your code already lives on GitHub.

Recommended hosts for this repo:

| Platform | Best for | Effort |
|---|---|---|
| [Streamlit Community Cloud](https://streamlit.io/cloud) | Free public app, deploys from GitHub | Low |
| [Render](https://render.com) | Always-on web service, GitHub-connected | Low |
| [Fly.io](https://fly.io) | Container deploy, global regions | Medium |

### Option 1: Streamlit Community Cloud (recommended)

1. Push the repo to GitHub (keep `reference/` private data out of git if needed).
2. Sign in at [share.streamlit.io](https://share.streamlit.io) with GitHub.
3. Click **Create app** → select the repo, branch, and main file: `streamlit_app.py`.
4. Set **Python version** to **3.12** (Advanced settings).
5. Dependencies: Community Cloud detects `uv.lock` in the repo root and runs `uv sync`.
6. Click **Deploy**. Updates redeploy automatically on push to the linked branch.

No secrets are required for this app unless you add auth or external APIs later.

Optional local config for cloud (create `.streamlit/config.toml`):

```toml
[server]
headless = true
```

### Option 2: Render

1. Create a **Web Service** connected to your GitHub repo.
2. Settings:
   - **Runtime**: Python 3
   - **Build command**: `pip install .`
   - **Start command**:
     ```bash
     streamlit run streamlit_app.py --server.port=$PORT --server.address=0.0.0.0 --server.headless=true
     ```
3. Deploy. Render injects `$PORT` and provides HTTPS.

### Option 3: Vercel (not recommended for Streamlit)

Vercel cannot run `streamlit run` as a normal web service. Practical alternatives:

- **Host the app elsewhere** (Streamlit Cloud or Render) and use Vercel only for a marketing/docs site that links to it.
- **Rewrite the UI** as Next.js + serverless API routes (large effort; file upload and ZIP generation would need redesign).
- **stlite** (Streamlit in the browser via WebAssembly) can be hosted as static files on Vercel, but would require porting the app and may not support all pandas/upload flows reliably.

If you still want Vercel in the stack, the usual pattern is: **Streamlit app on Streamlit Cloud/Render + Vercel front door**, not Streamlit on Vercel directly.

### Pre-deploy checklist

- [ ] Repo is on GitHub (for Streamlit Cloud / Render Git deploy)
- [ ] `uv.lock` and `pyproject.toml` are committed
- [ ] Sensitive CSVs stay out of git (see `.gitignore`)
- [ ] App runs locally: `uv run streamlit run streamlit_app.py`
- [ ] Sample CSV generation works end-to-end on both tabs
