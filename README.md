# BriefReady – Smart Project Brief Generator

Paste a client's request, see what is confirmed, unclear and missing, then edit, copy or download a project brief.

## Run it
Needs Python 3.9 or newer. In the VS Code terminal, inside this folder:

```
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # macOS / Linux
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000

Run the tests with `python -m unittest discover tests`.

## Files
| File | Purpose |
|---|---|
| `app.py` | Flask routes, error handling, SQLite |
| `analyzer.py` | Requirement, vague-wording and missing-detail detection |
| `generator.py` | Brief, checklist and questions |
| `pdf_export.py` | PDF download |
| `templates/`, `static/` | Pages, styles, JavaScript |

## Routes
`GET /`, `GET /create`, `GET /results`, `POST /api/analyze`, `POST /api/brief`,
`POST|GET|PUT|DELETE /api/briefs[/<id>]`, `POST /api/export/pdf`

## How the analysis works
It is rule-based NLP (pattern matching), so it needs no API key or internet.
Limits: English only; it can miss unusual wording or read a sentence wrongly, so review every result.
To add an AI model, replace `analyze()` in `analyzer.py` with a function returning the same dictionary,
and read the API key from an environment variable.

## Privacy
Text is not stored or logged during analysis. A brief is stored in `briefready.db` only when you press
Save Changes, and can be deleted from the Create page. There are no user accounts, so this is meant for
local demonstration; add login before hosting it publicly.

The PDF font (DejaVu Sans, in `fonts/`) is free to redistribute. It does not cover Indian scripts.
