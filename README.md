# Fencing Time XML Generator

Convert competitor CSV files into XML for import into [Fencing Time](https://www.fencingtime.com/). Supports both **individual** and **team** events via a Streamlit web UI, with a CLI for individual events.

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

## CLI (individual events only)

```bash
uv run python fencing_time_convert.py path/to/competitors.csv -o output/
```

Options:

```text
-o, --output-dir     Directory for XML files (default: current directory)
--errors-file        CSV for failed rows (default: competitor_errors.csv)
--year               Competition year
--date               Competition date (DD.MM.YYYY)
--file-date          XML file date (DD.MM.YYYY)
```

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
reference/                  Original notebook and working XML examples
output/                     Local generated XML (gitignored)
```

## Reference files

- [`reference/U5MF.xml`](reference/U5MF.xml) — working individual event XML example
- [`reference/fencing_time_20241208.ipynb`](reference/fencing_time_20241208.ipynb) — original conversion notebook

Design notes and tradeoffs are recorded in [`implementation-note.md`](implementation-note.md).
