# THE BEAR – stock and orders for a small shop

Software Engineering individual project (topic 7: *Inventory and Order System for a Small Shop*).

**Student:** Rashad Hummatov · **Group:** _(add group number)_

THE BEAR is a small honey, tea, coffee and pantry shop. The web app helps the owner and the
shop assistants to

- see what is in stock, what is ordered by customers and what is free to sell,
- get low-stock alerts and a ready shopping list per supplier,
- send supplier orders and receive them in parts (partial deliveries, damaged items),
- take customer orders through their life: New → Confirmed → Ready → Picked up (or Cancelled),
- handle customer returns within 14 days (back on shelf or thrown away),
- keep every price change with its date, so old orders keep their old price,
- count the shelves with a big +/- counter.

## Install

Needs Python 3.8 or newer.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
```

## Run

```powershell
.\.venv\Scripts\python run.py
```

Open http://127.0.0.1:5000. The first start creates `instance/thebear.db` with demo data
(30 days of sales, deliveries and price changes). Delete that file to get fresh demo data.
Set `PORT` to use another port.

Demo accounts (password `bear2026`), or use the one-click buttons on the login page:

| Email | Role |
|-------|------|
| aysel@thebear.test | Owner – everything |
| nigar@thebear.test | Shop assistant – customer orders, counts, deliveries |
| elvin@thebear.test | Shop assistant |

## Test

```powershell
.\run_tests.ps1
```

Runs all unit, integration and system tests with a coverage report (`htmlcov/index.html`).

## Folders

- `src/thebear` – the app (Flask web layer, services, repositories, SQLite schema)
- `tests` – automated tests (pytest)
- `docs` – requirements, models, test plan and report, traceability, reflection
