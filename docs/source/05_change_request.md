---
title: "THE BEAR – Change Request CR-01"
subtitle: "Reminder for customer orders that are not picked up"
---

# 1. The request

| | |
|---|---|
| **ID** | CR-01 |
| **Asked by** | Owner (Aysel) |
| **Date** | 29.11.2026, after the first version of the system was shown |
| **Issue** | [#9](https://github.com/RashadHummatov85/the-bear-shop/issues/9) |
| **Priority** | Should |

> "Some customers phone in an order and then do not come. The jars stay packed behind the counter for
> a week and we tell other customers that we have none. I want to see these orders without searching,
> so we can call the customer or cancel the order."

**Problem behind it.** Units of a *Ready* order are kept aside (FR-21). As long as nobody picks them up,
they are not free to sell and they also keep the item *Low* on the shopping list. Nothing in version 1
showed how long an order had been waiting.

# 2. Options

| Option | Effort | Risk | Decision |
|--------|--------|------|----------|
| A. Cancel Ready orders automatically after 3 days | Small | High: a customer who is only one day late loses the order without anyone noticing; the stock moves without a user action. | Rejected |
| B. Show orders waiting longer than 3 days as an alert and a badge; people decide | Small | Low: no data changes automatically, uses the existing cancel step. | **Chosen** |
| C. Send an SMS reminder to the customer | Large | Needs an SMS service and consent; out of scope (FR-38 Won't). | Rejected |

# 3. Impact analysis

**New requirement:** FR-34 (Should) with acceptance criteria – added to the requirements specification.

| Artifact | Change | Size |
|----------|--------|------|
| Requirements | New FR-34 with acceptance criteria. No existing requirement changes. | small |
| Use case diagram | New use case UC-12 *Follow up orders not picked up*, `<<extend>>` of UC-05 (cancel). | small |
| State machine (customer order) | Sub-state *Waiting → NotPickedUp* inside *Ready*. No new database status. | small |
| Sequence diagrams | New SD-09. | small |
| Domain model / ERD | **No change.** The time an order became Ready is already stored in `order_events`. | none |
| Design class diagram | New method `OrderService.not_picked_up(days)`; constant `PICKUP_DAYS = 3`. | small |
| Code | `repos.py`: `step_at(order, status)` (also reused by `completed_at`). `orders.py`: `not_picked_up()`, `list()` marks late pickups. `web.py`: new alert on *Today*. Templates: badge in *Ready for pickup* and in the order list. Demo data: one order waits 5 days. | ~40 lines |
| Tests | New TC-80 (boundary 72 h / 73 h / 96 h), TC-81 (flag disappears after pickup or cancel), TC-82 (system test of the alert). All old tests must still pass. | 3 test cases, 6 runs |
| Traceability matrix | New row FR-34. | small |
| Database | No migration needed. | none |

**What could break:** the *Today* page (new alert) and the order list (new badge). The existing system
tests TC-62 and TC-75 open these pages and still pass, so the risk is covered.

**Effort estimate:** 1.5 hours. **Real effort:** about 1 hour for code and tests, 1 hour for
updating the documents.

# 4. How it was done

1. Branch `feature/cr-01-pickup-reminder` from `main`.
2. Code and tests in one commit, then the updated diagrams and documents.
3. Full test suite run (159 tests passing), then pull request into `main`.

# 5. Updated artifacts (where to look)

- Requirements: FR-34 in section 4.7.
- Models: UC-12 in the use case table and diagram, *NotPickedUp* in the state machine, SD-09, `not_picked_up()` in the design class diagram.
- Code: `src/thebear/orders.py` (`not_picked_up`, `PICKUP_DAYS`), `src/thebear/repos.py` (`step_at`), `src/thebear/web.py` (alert).
- Tests: `tests/test_cr01.py` (TC-80, TC-81, TC-82).
- Traceability matrix: row FR-34.

# 6. Before and after

**Before:** order #14 (Kamila) was Ready since Tuesday and only visible when someone opened
*Customer orders → Ready*.

**After:** *Today* shows the alert "#14 Kamila Rzayeva not picked up – Ready for 5 days – call the
customer or cancel", and the order has a red *Not picked up* badge in all lists.
