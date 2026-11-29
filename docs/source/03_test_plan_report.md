---
title: "THE BEAR – Test Plan and Test Report"
subtitle: "Strategy, test cases, results, coverage and defects"
---

# Part 1 – Test plan

## 1.1 Goal

Show that every Must requirement works as described in its acceptance criteria, that the rules hold at
their boundaries, and that a failed action never leaves half-saved data.

## 1.2 Test levels

| Level | What is tested | How | Files |
|-------|----------------|-----|-------|
| Unit | Single rules without database: low-stock rule, shopping amount, money parsing, life-cycle table | pytest, pure functions | `test_rules.py` |
| Integration | Services together with repositories and a real SQLite database (in memory) | pytest fixture `shop` builds a small shop with 2 suppliers and 3 items; `FixedClock` controls the date | `test_orders.py`, `test_purchasing.py`, `test_stock_prices.py`, `test_cr01.py`, part of `test_quality.py` |
| System | The whole app through HTTP: login, forms, redirects, role checks, page content, speed | Flask test client on the full demo data | `test_web.py`, part of `test_quality.py`, `test_cr01.py` |
| Manual / exploratory | Look and feel, clicking through the pages in a browser | Done by me and the "owner" after each feature; found D-07 | – |

## 1.3 Tools

- **pytest 8** with a custom marker `@pytest.mark.tc("TC-xx", "FR-yy", "technique")` on every test.
- **pytest-cov** for line coverage.
- **Flask test client** for system tests (no real browser needed).
- **GitHub Actions** runs all tests on every push and pull request (Ubuntu, Python 3.10 and 3.12).
- `run_tests.ps1` runs everything locally with one command and writes `docs/test_results.csv`;
  `tools/make_reports.py` turns that file into the tables below and into the traceability matrix.

## 1.4 Test design techniques

| Code | Technique | Where it is used |
|------|-----------|------------------|
| EP | Equivalence partitioning | Valid / invalid money strings (TC-03, TC-04), counted values (TC-44), price rules (TC-51), new item rules (TC-55), login (TC-56) |
| BVA | Boundary value analysis | Low/Out status around the minimum (TC-01), return window 13/14/15 days (TC-27), confirming exactly the free amount (TC-16), receiving 10/11 of 10 (TC-38), late delivery day 2/3 (TC-40), CR-01 at 72/73 hours (TC-80), page time < 1 s (TC-69) |
| DT | Decision table | Amount to buy depending on free to sell and on the way (TC-02), "Order more" (TC-33) |
| ST | State transition | All 36 status pairs of a customer order (TC-05), wrong steps (TC-19), full life cycle (TC-17), supplier order states (TC-36, TC-39), returns to *Returned* (TC-24) |
| UC | Use-case based | Main and alternative flows of UC-04 to UC-08 (TC-14, TC-15, TC-22, TC-30, TC-64, TC-65, TC-66 …) |

**Decision table used for TC-02** (minimum 5, target 20):

| Rule | Free + on the way ≤ minimum? | Amount to buy | Test row |
|------|------------------------------|---------------|----------|
| R1 | yes, nothing on the way | target − free | (3, 0) → 17; (0, 0) → 20 |
| R2 | yes, some on the way | target − free − on the way | (3, 1) → 16; (3, 2) → 15 |
| R3 | no (enough on the way) | 0 | (3, 3) → 0 |
| R4 | no (free above minimum) | 0 | (6, 0) → 0 |

**State transition table used for TC-05** (✓ allowed, all other 29 pairs must be refused):

| from \\ to | New | Confirmed | Ready | Completed | Cancelled | Returned |
|---|---|---|---|---|---|---|
| New | | ✓ | | | ✓ | |
| Confirmed | | | ✓ | | ✓ | |
| Ready | | | | ✓ | ✓ | |
| Completed | | | | | | ✓ |
| Cancelled | | | | | | |
| Returned | | | | | | |

## 1.5 Entry and exit criteria

**Entry (start testing a feature):** the requirement has acceptance criteria; the code runs without
errors on the demo data; the feature is on its own branch.

**Exit (feature can be merged / project can be handed in):**

- all automated tests pass locally and in CI,
- every Must requirement has at least one passing test case (see traceability matrix),
- line coverage of the service layer ≥ 85 % (NFR-06),
- no open defect with severity *High* or *Medium* in the defect log.

## 1.6 Test environment

Windows 11, Python 3.8.5 (local); Ubuntu, Python 3.10 / 3.12 (CI). Tests use an in-memory SQLite
database and a fixed date (20.11.2026 10:00), so they do not depend on the real date.

# Part 2 – Test report

## 2.1 Summary

<!-- AUTO:summary -->
| | |
|---|---|
| Test cases (IDs) | 77 |
| Test runs (with parameters) | 160 |
| Passed | 160 |
| Failed | 0 |
| Equivalence partitioning | 21 test cases |
| Boundary value analysis | 15 test cases |
| Decision table | 2 test cases |
| State transition | 10 test cases |
| Use-case based | 29 test cases |

Result of the last full run: **all tests passed**.
<!-- /AUTO:summary -->

## 2.2 Test cases and results

Each test case is one test function. Parametrised tests run several times; the column *Runs* shows how
many of them passed. *Actual result* is taken from the last run (`docs/test_results.csv`).

<!-- AUTO:cases -->
| ID | Requirement | Technique | Level | Input | Expected result | Actual result | Runs | Pass |
|----|-------------|-----------|-------|-------|-----------------|---------------|------|------|
| TC-01 | FR-04 | BVA | Unit | Free to sell -1, 0, 1, 4, 5, 6, 20 with minimum 5 | Out, Out, Low, Low, Low, OK, OK | as expected | 7/7 | ✔ |
| TC-02 | FR-11 | DT | Unit | 6 rows of (free, on the way) with min 5, target 20 | Amounts 17, 16, 15, 0, 0, 20 as in the decision table | as expected | 6/6 | ✔ |
| TC-03 | FR-29, NFR-05 | EP | Unit | '4.50', '4,5', '4', '0.01', '€7.90', ' 12.00 ' | 450, 450, 400, 1, 790, 1200 cents | as expected | 6/6 | ✔ |
| TC-04 | FR-29, NFR-05 | EP | Unit | 'abc', '', '4.505', '1.2.3' | Refused with a message | as expected | 4/4 | ✔ |
| TC-05 | FR-20 | ST | Unit | All 36 pairs (old status, new status) | Only the 7 pairs of the life cycle are allowed | as expected | 36/36 | ✔ |
| TC-06 | NFR-05 | EP | Unit | 123456, 5, -250, None cents | €1,234.56 / €0.05 / -€2.50 / – | as expected | 1/1 | ✔ |
| TC-07 | FR-31 | EP | Unit | sell 800, buy 500; sell 0 | 37.5 %; 0 % | as expected | 1/1 | ✔ |
| TC-10 | FR-19, FR-30 | UC | Integration | Order with 2 honey and 1 comb | Status New, total €28.00, history 'New' | as expected | 1/1 | ✔ |
| TC-11 | FR-19 | EP | Integration | No name / amount 0 / amount 1.5 | Each refused | as expected | 1/1 | ✔ |
| TC-12 | FR-19 | BVA | Integration | Pickup yesterday / today | Refused / accepted | as expected | 1/1 | ✔ |
| TC-13 | FR-19 | EP | Integration | Two orders with the same phone, different name spelling | Same customer row | as expected | 1/1 | ✔ |
| TC-14 | FR-21, FR-03 | UC | Integration | 12 in stock, confirm order of 5 | In stock 12, kept aside 5, free 7 | as expected | 1/1 | ✔ |
| TC-15 | FR-21 | UC | Integration | Comb 3 in stock, A confirms 2, B wants 2 | B refused 'Not enough', B stays New | as expected | 1/1 | ✔ |
| TC-16 | FR-21, FR-04 | BVA | Integration | Confirm exactly all 3 combs | Accepted, status Out | as expected | 1/1 | ✔ |
| TC-17 | FR-20, FR-22, FR-07 | ST | Integration | Order 4 honey: Confirm, Ready, Picked up | Stock 12 until pickup, then 8; sale in history | as expected | 1/1 | ✔ |
| TC-18 | FR-22 | ST | Integration | Confirm 4 then cancel | Free to sell back to 12, status Cancelled | as expected | 1/1 | ✔ |
| TC-19 | FR-20 | ST | Integration | New→Ready, New→Completed, Completed→Cancelled, Cancelled→Confirmed, New→Returned | All refused | as expected | 5/5 | ✔ |
| TC-20 | FR-23 | ST | Integration | Add/remove items while New, remove last line, add after confirm | Merged amounts; last line and change after confirm refused | as expected | 1/1 | ✔ |
| TC-21 | FR-30 | UC | Integration | Order at €8.00, then price €9.50 | Old order €8.00, new order €9.50 | as expected | 1/1 | ✔ |
| TC-22 | FR-25, FR-26 | UC | Integration | Return 1 of 3 back on shelf | Refund €8.00, stock 9→10, status Completed | as expected | 1/1 | ✔ |
| TC-23 | FR-26 | EP | Integration | Return 2 damaged | Stock stays 9 | as expected | 1/1 | ✔ |
| TC-24 | FR-27 | ST | Integration | Return 1 + 1 of 2 | Status Returned | as expected | 1/1 | ✔ |
| TC-25 | FR-25 | BVA | Integration | Return 3 of 2 / return 0 | Refused 'Only 2…' / refused | as expected | 1/1 | ✔ |
| TC-26 | FR-25 | EP | Integration | Return with blank reason | Refused | as expected | 1/1 | ✔ |
| TC-27 | FR-25 | BVA | Integration | Return 13, 14, 15 days after pickup | OK, OK, refused | as expected | 3/3 | ✔ |
| TC-28 | FR-25 | ST | Integration | Return on a New order | Refused | as expected | 1/1 | ✔ |
| TC-29 | FR-33 | UC | Integration | Sale €16 with €8 refund; 8 days later | €8.00 in last 7 days; then €0 | as expected | 1/1 | ✔ |
| TC-30 | FR-11 | UC | Integration | Sell 2 of 3 combs (min 2, target 6) | One ticket Bee Farm: comb 5, total €37.50 | as expected | 1/1 | ✔ |
| TC-31 | FR-12 | UC | Integration | Send 5 comb + empty honey on 20.11, 2 delivery days | Sent, expected 22.11, one line at €7.50 | as expected | 1/1 | ✔ |
| TC-32 | FR-11, FR-12 | UC | Integration | Comb low, then 5 ordered | On the way 5, to buy 0, list empty | as expected | 1/1 | ✔ |
| TC-33 | FR-18, FR-11 | DT | Integration | Comb low with 1, then 5 on the way; 'Order more' picked | Suggest 4, then 0; picked item 5 | as expected | 1/1 | ✔ |
| TC-34 | FR-15, FR-18 | BVA | Integration | Order with honey received, comb not; 3 days later | No late items, then only comb late | as expected | 1/1 | ✔ |
| TC-35 | FR-12 | EP | Integration | All 0 / tea from honey supplier / -2 | Each refused | as expected | 1/1 | ✔ |
| TC-36 | FR-13 | ST | Integration | Order 5 comb + 10 honey; receive 5+4, then 6 | Partly received, then Received; 2 deliveries | as expected | 1/1 | ✔ |
| TC-37 | FR-14 | UC | Integration | Order 10, receive 8 good 2 damaged | Stock +8, still expected 2 | as expected | 1/1 | ✔ |
| TC-38 | FR-13, FR-14 | BVA | Integration | Order 10; good/damaged 10/0, 9/1, 11/0, 6/5, 0/0, -1/0 | First two accepted, rest refused | as expected | 6/6 | ✔ |
| TC-39 | FR-16 | ST | Integration | Close before delivery, cancel after part, close, receive after close, cancel fresh order | Refused, refused, Closed, refused, Cancelled | as expected | 1/1 | ✔ |
| TC-40 | FR-15 | BVA | Integration | Order expected in 2 days; check after 2 and 3 days | Not late, then late | as expected | 1/1 | ✔ |
| TC-41 | FR-17 | EP | Integration | Duplicate name, empty name, -1 days, new name 0 days | 3 refused, last accepted | as expected | 1/1 | ✔ |
| TC-42 | FR-06, FR-07 | UC | Integration | Count 10 with 12 in stock | Change -2, history 'count' | as expected | 1/1 | ✔ |
| TC-43 | FR-06 | BVA | Integration | Count the same number | Change 0 | as expected | 1/1 | ✔ |
| TC-44 | FR-06 | EP | Integration | Count -1, 2.5, 'abc', None | Each refused | as expected | 4/4 | ✔ |
| TC-45 | FR-06, FR-04 | BVA | Integration | Count 0 | Accepted, status Out | as expected | 1/1 | ✔ |
| TC-46 | FR-08 | BVA | Integration | Levels 2/3, 5/5, -1/5 | Accepted, refused, refused | as expected | 1/1 | ✔ |
| TC-47 | FR-10, FR-05 | EP | Integration | Filter Tea, search 'com', only low | Tea / Comb / Comb and Tea | as expected | 1/1 | ✔ |
| TC-48 | FR-33 | UC | Integration | Stock value of the test shop | 12×5.00 + 3×7.50 + 10×2.50 = €107.50 | as expected | 1/1 | ✔ |
| TC-49 | FR-28 | UC | Integration | New price next day | Current €9.00, history 2 rows | as expected | 1/1 | ✔ |
| TC-50 | FR-28 | BVA | Integration | Price planned for 23.11, checked on 20.11 and 23.11 | €8.00, then €9.00 | as expected | 1/1 | ✔ |
| TC-51 | FR-29 | EP | Integration | Start in past, sell < buy, 0, bad date, sell = buy | 4 refused, last accepted | as expected | 1/1 | ✔ |
| TC-52 | FR-28 | EP | Integration | Two changes on the same day | History [€8.00, €9.50] | as expected | 1/1 | ✔ |
| TC-53 | FR-32, FR-05 | UC | Integration | Buying price 5.00 → 5.60 | Change +60 cents, shown in recent changes | as expected | 1/1 | ✔ |
| TC-54 | FR-32 | BVA | Integration | Prices 5.00, 5.20 (day 20), 5.50 (day 35) | Change in 14 days = +30 cents | as expected | 1/1 | ✔ |
| TC-55 | FR-09 | EP | Integration | Valid new item, duplicate code, target ≤ min, sell < buy, no name, negative stock | First accepted, others refused | as expected | 1/1 | ✔ |
| TC-56 | FR-01 | EP | Integration | Upper-case e-mail, wrong password, unknown user | OK, refused, refused | as expected | 1/1 | ✔ |
| TC-60 | NFR-03 | UC | System | GET /stock without login | Redirect to /login | as expected | 1/1 | ✔ |
| TC-61 | FR-01 | UC | System | Login form with wrong and right password | Message, then redirect | as expected | 1/1 | ✔ |
| TC-62 | FR-02, FR-03 | UC | System | Owner opens 15 pages | All answer 200 | as expected | 1/1 | ✔ |
| TC-63 | FR-02, NFR-03 | EP | System | Assistant opens owner pages, posts a price | 403; supplier order page still 200 | as expected | 1/1 | ✔ |
| TC-64 | FR-19, FR-20, FR-22, NFR-02 | UC | System | Assistant: new order with confirm, Ready, Picked up via forms | Confirmed after one form, stock -2, return form shown | as expected | 1/1 | ✔ |
| TC-65 | FR-21 | UC | System | New order for decaf (out) with confirm | Saved but 'not confirmed' message | as expected | 1/1 | ✔ |
| TC-66 | FR-12, FR-13 | UC | System | Owner sends shopping ticket, receives first line | Received or Partly received | as expected | 1/1 | ✔ |
| TC-67 | FR-28 | UC | System | Owner posts price €20.00/€10.00 | 'New price saved', current €20.00 | as expected | 1/1 | ✔ |
| TC-68 | FR-06 | UC | System | Count 3, then -4 via the page | Stock 3; then 'below 0' message | as expected | 1/1 | ✔ |
| TC-69 | NFR-01 | BVA | System | Time every page with demo data | Each page under 1 second | as expected | 13/13 | ✔ |
| TC-70 | NFR-03 | EP | Integration | Read stored password of demo user | Hash, not the password itself | as expected | 1/1 | ✔ |
| TC-71 | NFR-04, FR-21, FR-13 | UC | Integration | Confirm order with one short line; receive with one bad line | No units kept aside; no stock change, status unchanged | as expected | 1/1 | ✔ |
| TC-72 | FR-24 | UC | Integration | Order Confirmed then Cancelled with a note | History New, Confirmed, Cancelled with user and note | as expected | 1/1 | ✔ |
| TC-73 | FR-07 | UC | Integration | Item with start stock, delivery, sale, return | History reasons start, delivery, sale, return | as expected | 1/1 | ✔ |
| TC-74 | NFR-05 | EP | Integration | 10 lines of €0.10 + 1 line of €0.20 | Total exactly 120 cents | as expected | 1/1 | ✔ |
| TC-75 | FR-05 | UC | System | Today page with demo data | Out-of-stock alert and late supplier alert shown | as expected | 1/1 | ✔ |
| TC-76 | NFR-08 | EP | Integration | Customers table columns | Only id, name, phone | as expected | 1/1 | ✔ |
| TC-77 | FR-18, FR-15 | UC | System | Owner opens 'Order more' for decaf (on a late order) | Amount filled in and warning 'already on the way … late' | as expected | 1/1 | ✔ |
| TC-78 | FR-31 | UC | System | Prices page | Margin per item and the 35 % target shown | as expected | 1/1 | ✔ |
| TC-79 | FR-12, FR-25 | EP | System | Post supplier order without supplier; return without item | Message on the page, no error 500 | as expected | 1/1 | ✔ |
| TC-80 | FR-34 | BVA | Integration | Order Ready on 20.11; check 23.11 and 24.11 | Not flagged after 3 days, flagged after 4 | as expected | 3/3 | ✔ |
| TC-81 | FR-34, FR-22 | ST | Integration | Late pickup order is picked up / cancelled | No longer flagged | as expected | 2/2 | ✔ |
| TC-82 | FR-34, FR-05 | UC | System | Today page with an order Ready for 4 days | Alert 'not picked up' with link to the order | as expected | 1/1 | ✔ |
<!-- /AUTO:cases -->

## 2.3 Coverage

<!-- AUTO:coverage -->
| Module | Layer | Statements | Missed | Coverage |
|---|---|---|---|---|
| catalog.py | service | 55 | 1 | 98 % |
| clock.py | service | 13 | 1 | 92 % |
| db.py | data | 13 | 0 | 100 % |
| errors.py | service | 3 | 0 | 100 % |
| money.py | service | 20 | 0 | 100 % |
| orders.py | service | 165 | 5 | 97 % |
| prices.py | service | 73 | 3 | 96 % |
| purchasing.py | service | 146 | 2 | 99 % |
| repos.py | data | 163 | 1 | 99 % |
| seed.py | demo data | 81 | 0 | 100 % |
| shop.py | service | 16 | 0 | 100 % |
| stock.py | service | 83 | 2 | 98 % |
| web.py | presentation | 434 | 73 | 83 % |
| **Total** | | 1265 | 88 | **93 %** |

Service layer only: **98 %** (NFR-06 asks for at least 85 %). The HTML report is in `htmlcov/index.html` after running `run_tests.ps1`.
<!-- /AUTO:coverage -->

**What the coverage number tells me and what it does not.** High line coverage shows that almost every
line of the rules was executed by at least one test, so there is no big piece of logic nobody has run.
It does **not** show that the results were checked correctly: a test can run a line and assert the
wrong thing (D-03, D-06 and D-08 were exactly that – wrong expected values in my own tests). It also
says nothing about combinations: `receive()` is 100 % covered, but only the boundary tests in TC-38 make
sure that 11 of 10 is refused. Missing lines in `web.py` are mostly error branches of forms that the
system tests do not post (for example a bad product id in "add item"); they are thin and only pass
messages from the services, which are tested directly. Coverage also cannot find missing features – a
requirement without any code has no lines to cover; that is what the traceability matrix is for.

## 2.4 Defect log

All defects found during development, with how they were found and fixed.
Severity: High = feature unusable, Medium = wrong result in some cases, Low = cosmetic or a mistake in a test.

<!-- AUTO:defects -->
| ID | Found | How found | Severity | Description | Fix |
|----|-------|-----------|----------|-------------|-----|
| D-01 | 2026-11-29 | Smoke test of all pages with the Flask test client | High | Every page using the macros (badges, icons) crashed with `UndefinedError: 'STATUS_WORDS' is undefined`, because Jinja imports macros without the page context. | Import macros `with context` in all templates. |
| D-02 | 2026-11-29 | Running the demo seed | Low | Demo data tried to confirm an order for decaf beans that were already sold out, so the seed stopped with "Not enough in stock". The stock rule worked; the demo data was wrong. | Changed the cancelled demo order to another item. |
| D-03 | 2026-11-29 | Unit test `test_to_buy_decision_table` | Low (test) | Expected value in the decision table was wrong: with 3 free and 4 on the way the item is above the minimum, so nothing should be bought. | Corrected the test row to 3 free + 1 on the way → buy 16. |
| D-04 | 2026-11-29 | Unit tests `test_new_price_today`, `test_two_changes_same_day_replace` | Low (test) | A price change on the day the item was created replaced its first price, so the history had one row instead of two. This is the chosen rule (one price per day), the tests ignored it. | Tests now move the clock one day before changing the price. |
| D-05 | 2026-11-29 | Unit test `test_cost_change_and_recent` | Medium | The "buying price went up" warning in the order builder returned 0 for items younger than 14 days, so a price rise on a new item was not shown. | `cost_change` compares with the first price when there is no price 14 days back. |
| D-06 | 2026-11-29 | Unit test `test_cost_change_with_old_history` | Low (test) | Wrong expected value: the test forgot that 14 days back the old price was still valid. | Changed the dates in the test. |
| D-07 | 2026-11-29 | Looking at the Today page in the browser | Medium | Shelf cards showed `<built-in method items of dict>` instead of the number of items, because Jinja reads `s.items` as the dict method. | Renamed the key to `count`. |
| D-08 | 2026-11-29 | Unit test `test_order_more_even_when_some_on_the_way` | Low (test) | Expected value forgot that 1 free + 2 on the way is already above the minimum of 2, so the shopping list correctly suggests 0. | Changed the amounts in the test. |
| D-09 | 2026-11-29 | Test `test_cent_totals_are_exact` | Low (test) | The line meant to show a float rounding error used `10 * 0.1 + 0.2`, which happens to be exact in floating point, so the test failed. | Changed it to `sum([0.1] * 10) != 1.0`, which really shows the problem. |
| D-10 | 2026-11-29 | CI run on Python 3.12 (GitHub Actions) | Low (test) | The float example `sum([0.1] * 10) != 1.0` passed on Python 3.8 but failed on 3.12, because `sum()` adds floats more precisely since 3.12. The test depended on the Python version. | Add the floats in a plain loop, which shows the rounding error on every version. Found only because CI runs a second Python version. |
<!-- /AUTO:defects -->

**What the defects say.** Six of ten defects were mistakes in my tests (mostly wrong expected values), not in the
code. Writing the expected value from the requirement first and the test second would have avoided
most of them, and D-10 shows why CI on a second Python version is worth having. The real code defects with Medium/High severity (D-01, D-05) were both found by
automated tests, D-07 only by looking at the page in a browser, which is why manual checking stays part
of the plan.
