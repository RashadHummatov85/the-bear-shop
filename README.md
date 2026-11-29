# THE BEAR – stock and orders for a small shop

Software Engineering individual project, topic 7 *Inventory and Order System for a Small Shop*.

**Student:** Rashad Hummatov · **Group:** _(group number)_

THE BEAR is a small honey, tea, coffee and pantry shop. The web app helps the owner and the shop
assistants to

- see what is in stock, what customers already ordered and what is really free to sell,
- get low-stock alerts and a ready shopping list per supplier,
- send supplier orders and receive them in parts (partial deliveries, damaged items, late orders),
- run customer orders through New → Confirmed → Ready → Picked up (or Cancelled),
- take returns within 14 days (back on the shelf or thrown away),
- keep every price change with its date, so old orders keep their old price,
- count the shelves with a big +/− counter.

## Documents (`docs/`)

| File | Contents |
|------|----------|
| [01_requirements.pdf](docs/01_requirements.pdf) | Introduction, scope, stakeholders, FR/NFR with MoSCoW and acceptance criteria, assumptions, constraints, open issues, appendix on existing systems |
| [02_models.pdf](docs/02_models.pdf) | Use cases (5 written out), domain model, state machines, conceptual and logical ERD (3NF), design class diagram with patterns, 9 sequence diagrams, architecture |
| [03_test_plan_report.pdf](docs/03_test_plan_report.pdf) | Test plan, all test cases with results, coverage with comment, defect log |
| [04_traceability.pdf](docs/04_traceability.pdf) | Requirement → use case → design → code → tests, with gaps |
| [05_change_request.pdf](docs/05_change_request.pdf) | CR-01 with options, impact analysis and updated artifacts |
| [06_code_review.pdf](docs/06_code_review.pdf) | Code review checklist applied to my own code, findings and fixes |
| [07_reflection.pdf](docs/07_reflection.pdf) | Reflection, including the use of AI tools |
| [Report_Rashad_Hummatov_SWE.pdf](docs/Report_Rashad_Hummatov_SWE.pdf) | Project report that summarises all of the above (also as .docx) |

Sources: `docs/source/*.md`, diagrams `docs/diagrams/*.puml` (PlantUML) with PNGs in
`docs/diagrams/png/`, test results `docs/test_results.csv`, defect log `docs/defect_log.md`,
photo credits `docs/image_credits.md`.

**Process evidence:** issues and milestone on GitHub (task list), one branch and pull request per
part of the work, CI in `.github/workflows/tests.yml` (runs all tests on every push).

## Install

Needs Python 3.8 or newer.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
```

On Linux/macOS use `.venv/bin/python` instead of `.\.venv\Scripts\python`.

## Configure

Nothing is required. Optional environment variables:

| Variable | Default | Meaning |
|----------|---------|---------|
| `PORT` | 5000 | Port of the web server |
| `THEBEAR_SECRET` | a fixed demo key | Secret for the login session; set it if the app runs anywhere else than your laptop |

The database is `instance/thebear.db`. It is created with demo data (30 days of sales, deliveries
and price changes) on the first start. Delete the file to start again with fresh demo data.

## Run

```powershell
.\.venv\Scripts\python run.py
```

Open http://127.0.0.1:5000 and use one of the demo buttons on the login page, or log in with
password `bear2026`:

| E-mail | Role |
|--------|------|
| aysel@thebear.test | Owner – everything, including supplier orders, prices, new items |
| nigar@thebear.test | Shop assistant – customer orders, counting, receiving deliveries |
| elvin@thebear.test | Shop assistant |

## Test

```powershell
.\run_tests.ps1
```

Runs all 160 unit, integration and system tests (pytest), prints coverage, writes the HTML
coverage report to `htmlcov/index.html` and the per-test-case results to `docs/test_results.csv`.
Without PowerShell: `python -m pytest tests --cov=src/thebear`.

## Rebuild the documents (optional)

```powershell
.\.venv\Scripts\python -m pip install -r requirements-docs.txt
.\.venv\Scripts\python tools\render_diagrams.py   # PlantUML -> PNG (uses kroki.io)
.\.venv\Scripts\python tools\make_reports.py      # test report and traceability tables
.\.venv\Scripts\python tools\build_pdfs.py        # Markdown -> PDF (needs Edge or Chrome)
```

## Folders

- `src/thebear` – the application: `web.py` (Flask routes), `shop.py` (facade), services
  (`stock.py`, `orders.py`, `purchasing.py`, `prices.py`, `catalog.py`), `repos.py` (all SQL),
  `schema.sql`, `seed.py` (demo data), `templates/`, `static/`
- `tests` – automated tests; every test has `@pytest.mark.tc("TC-xx", "FR-yy", technique)`
- `docs` – documents (PDF) and their sources
- `tools` – scripts for diagrams, report tables and PDFs
