---
title: "THE BEAR – Code Review Checklist"
subtitle: "Applied to my own code on 29.11.2026 (branch review/code-review)"
---

I went through every file in `src/thebear` with the checklist below. For each point the answer is
*Yes*, *No* (with what I did about it) or *Partly*. Findings that needed a change got an ID (R-xx)
and were fixed in the same branch.

# 1. Checklist

## Correctness

| # | Question | Answer | Notes |
|---|----------|--------|-------|
| 1 | Does the code do what the requirement says (checked against acceptance criteria)? | Yes | Every Must requirement has a passing test (traceability matrix). |
| 2 | Are boundaries handled (0, negative, exactly the limit, one over)? | Yes | Minimum, return window, receive amounts, pickup reminder all have BVA tests. |
| 3 | Are all inputs from forms validated before use? | **No → R-01** | `restock_send` and `order_return` called `int()` on form fields without a check; a missing field gave error 500. |
| 4 | Can a failed action leave half-saved data? | No | Every write runs in `with self.con:`; TC-71 checks rollback. |
| 5 | Are money values free of float rounding? | Yes | Cents as integers; `Decimal` only when parsing input. |
| 6 | Are dates and times taken from one place? | Yes | Injected `Clock`; no `datetime.now()` in services. |

## Security and privacy

| # | Question | Answer | Notes |
|---|----------|--------|-------|
| 7 | Are passwords hashed? | Yes | `werkzeug.security` (scrypt), TC-70. |
| 8 | Is every page behind login and every owner action behind `owner_only`? | Yes | Checked all routes by hand; TC-60, TC-63. POST on prices is checked inside the route. |
| 9 | Is SQL safe against injection? | Yes | All queries use `?` parameters. The only string formatting in SQL is the number of `?` in `PurchaseRepo.all`. |
| 10 | Are secrets kept out of the code? | **Partly → R-02** | The Flask secret key was a fixed string. Now it is read from `THEBEAR_SECRET`; the default stays only for local demos. |
| 11 | Is output escaped in HTML? | Yes | Jinja auto-escaping; no `|safe` on user text. |
| 12 | Protection against CSRF? | **No – accepted** | No CSRF tokens. Acceptable for one computer in the shop (A-09); listed as known limitation. |
| 13 | Is only needed personal data stored? | Yes | Customer name and phone only (NFR-08, TC-76). |

## Design and readability

| # | Question | Answer | Notes |
|---|----------|--------|-------|
| 14 | Is all SQL in `repos.py`? | Yes | Searched for `execute(` – only in `repos.py`, `db.py` and one `PRAGMA` in a test. |
| 15 | Do routes contain business rules? | Partly | Routes only collect form fields, except the alert list on *Today*, which builds texts. Acceptable; it is presentation. |
| 16 | Does the code match the design class diagram? | Yes | Same classes and methods; `Shop` facade, `ReorderRule` strategy, repositories. Helper `_whole_number` is shared from `stock.py`; not in the diagram because it is private. |
| 17 | Are names clear and in the language of the shop? | Yes | `free to sell`, `kept aside`, `on the way` in the UI; code keeps short English names (`available`, `reserved`, `on_order`). |
| 18 | Duplicate code? | Partly | Some validation of numbers repeats in `catalog.py` and `stock.py`; both use `_whole_number`. Left as is. |
| 19 | Comments explain *why*, not *what*? | Yes | Short comments on rules (e.g. why stock is taken at pickup). |
| 20 | Dead code or debugging prints? | No | None found. |

## Tests and process

| # | Question | Answer | Notes |
|---|----------|--------|-------|
| 21 | Does every new function have a test? | Yes | After R-01 a test for broken forms was added (TC-79). |
| 22 | Do all tests pass locally and in CI? | Yes | 160 passed. |
| 23 | Is every test linked to a requirement? | Yes | `@pytest.mark.tc` on every test; gaps section of the matrix. |
| 24 | Are commits small and the messages clear? | Yes | See `git log`; one topic per commit, work on branches with pull requests. |

# 2. Findings and fixes

| ID | File | Finding | Severity | Fix | Test |
|----|------|---------|----------|-----|------|
| R-01 | `web.py` | Missing `supplier_id` in the supplier order form or missing `line_id` in the return form raised `TypeError` → error 500. | Medium | Read with `type=int`; show "Choose a supplier first." / "Choose the item that came back." Also ignore `qty_` fields that are not numbers. | TC-79 |
| R-02 | `web.py` | Secret key hard-coded. | Low | Read from environment variable `THEBEAR_SECRET`, fallback only for local use. | – |
| R-03 | `web.py` | No CSRF tokens on forms. | Low | Not fixed (accepted risk, single shop computer). Would use Flask-WTF if the system were put on a network. | – |
