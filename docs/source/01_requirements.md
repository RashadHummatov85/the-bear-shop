---
title: "THE BEAR – Requirements Specification"
subtitle: "Inventory and Order System for a Small Shop (project idea 7)"
---

# 1. Introduction

THE BEAR is a small shop that sells honey, tea, coffee and pantry goods (oats, jam, nuts, olive oil).
The owner works in the shop together with two assistants. Until now stock was written on paper and
supplier orders were made by looking at the shelves. Customers often phone in an order and pick it up
later, and sometimes items were sold twice because nobody had put the phone order aside.

This document describes what the new system has to do. It is the base for the models, the code and the
tests. Every requirement has an ID (FR-xx for functional, NFR-xx for non-functional) and a MoSCoW
priority. Must requirements have acceptance criteria.

## 1.1 Purpose of the system

- know what is on the shelf and what is really free to sell,
- see early which items are running low and order them from the right supplier,
- receive supplier deliveries, also when they come in parts or with broken items,
- handle customer orders from the phone call until pickup, and returns after that,
- keep the history of buying and selling prices.

## 1.2 Words used

| Word | Meaning |
|------|---------|
| In stock (on hand) | Units physically in the shop. |
| Kept aside (reserved) | Units in customer orders that are Confirmed or Ready but not picked up yet. |
| Free to sell (available) | In stock minus kept aside. |
| Minimum | When free to sell drops to this number, the item is *Low*. |
| Target | The amount the owner wants to have after a delivery. |
| On the way | Units in supplier orders that are sent but not delivered yet. |
| Supplier order | An order from the shop to a supplier (purchase order). |
| Customer order | An order from a customer to the shop, picked up in the shop. |

# 2. Scope

**In scope (this version):** one shop, two user roles, items with one supplier each, stock counts,
low-stock alerts and shopping list, supplier orders with partial deliveries, customer orders with
pickup, returns within 14 days, price history with planned price changes, simple key numbers on a
start page.

**Out of scope:** online shop for customers, payments and the cash register, several shop locations,
sending e-mails or SMS, barcode scanning, items sold by weight, VAT handling. These are listed as
*Won't* requirements in section 4.7 so that the decision is visible.

# 3. Stakeholders

| Stakeholder | Interest | How involved |
|-------------|----------|--------------|
| Owner (Aysel) | Wants fewer empty shelves, wants to know the margin, orders from suppliers. | Main user, full rights. |
| Shop assistants (Nigar, Elvin) | Take customer orders, count shelves, unpack deliveries. Want simple screens. | Users with limited rights. |
| Customers | Want their phone order to be ready when they come, want fair returns. | Indirect, data stored about them (name, phone). |
| Suppliers | Want clear orders; deliver late or in parts sometimes. | Indirect, no access to the system. |
| Developer (me) | Must deliver a working, tested system by 02.12.2026. | Builds and tests the system. |
| Teacher | Assesses the engineering process. | Reads the documents and the repository. |

# 4. Functional requirements

Priority: **M** = Must, **S** = Should, **C** = Could, **W** = Won't (this version).

## 4.1 Access

| ID | Requirement | Prio |
|----|-------------|------|
| FR-01 | The system shall let a user log in with e-mail and password and shall refuse wrong combinations with a message. | M |
| FR-02 | The system shall have two roles. Only the **owner** shall send, close or cancel supplier orders, change prices, change minimum/target, add items and add suppliers. The **assistant** can do everything else. | M |

**Acceptance criteria**

- FR-01: Given the right e-mail and password, the user lands on *Today*. Given a wrong password, the login page shows "Wrong email or password" and no session is created. E-mail is not case sensitive.
- FR-02: When an assistant opens an owner page (supplier order builder, suppliers, new item) the system answers *403 Owner only*. When an assistant posts a price change, it is refused with 403 and the price stays the same. The assistant can still open a supplier order to receive a delivery.

## 4.2 Stock

| ID | Requirement | Prio |
|----|-------------|------|
| FR-03 | The system shall show for every item: in stock, kept aside, free to sell, minimum, target, on the way and a status. | M |
| FR-04 | The system shall give each item a status: **Out** when free to sell ≤ 0, **Low** when free to sell ≤ minimum, otherwise **OK**. | M |
| FR-05 | The start page (*Today*) shall list all Low and Out items and show alerts for: items out of stock, late supplier orders and buying price changes in the last 7 days or planned for the next 30 days. | M |
| FR-06 | Any user shall be able to count an item and enter the counted number. The system shall set *in stock* to that number and store the difference in the stock history. | M |
| FR-07 | The system shall keep a stock history per item: every change with amount, reason (sale, delivery, return, count, starting stock), time and user. | S |
| FR-08 | The owner shall be able to change minimum and target of an item. Target must be higher than minimum, minimum ≥ 0. | S |
| FR-09 | The owner shall be able to add a new item with a unique code, name, category, unit, minimum, target, supplier, selling and buying price and starting stock. | M |
| FR-10 | Users shall be able to filter the stock list by category, search by name or code and show only low items. | C |

**Acceptance criteria**

- FR-03: For an item with 12 in stock and a confirmed order of 5, the stock page shows in stock 12, kept aside 5, free to sell 7.
- FR-04: With minimum 5: free 6 → OK, free 5 → Low, free 1 → Low, free 0 → Out.
- FR-05: An item with free to sell 0 appears in *Running low* with status Out and in the alerts. A supplier order whose expected day has passed appears as "… is late".
- FR-06: Counting 10 for an item with 12 in stock sets in stock to 10 and adds a history line "Stock count, −2". Negative numbers and decimals are refused with a message and nothing changes.
- FR-09: The code is stored in capitals and must be unique; target must be higher than minimum; selling price must not be lower than buying price; the item gets its first price from today.

## 4.3 Supplier orders

| ID | Requirement | Prio |
|----|-------------|------|
| FR-11 | The system shall make a shopping list: for each item where *free to sell + on the way ≤ minimum* it suggests *target − free to sell − on the way*, grouped by supplier, with the estimated total at the current buying price. | M |
| FR-12 | The owner shall be able to send a supplier order with amounts per item. Only items of that supplier are allowed. The order gets status *Sent* and an expected day = today + the supplier's delivery days. Buying prices are copied into the order. | M |
| FR-13 | Any user shall be able to receive a delivery for a sent order, also only a part of it. Good units are added to stock. The order becomes *Partly received* or, when everything has arrived, *Received*. More than the amount still expected is refused. | M |
| FR-14 | When receiving, the user shall be able to enter damaged units. They are sent back, are not added to stock and are still expected from the supplier. | S |
| FR-15 | The system shall mark a supplier order as *late* when its expected day has passed and it is not fully received. | S |
| FR-16 | The owner shall be able to close a *Partly received* order when the rest will not come, and cancel a *Sent* order when nothing has arrived yet. | S |
| FR-17 | The owner shall be able to add a supplier with a unique name and delivery days ≥ 0. | S |
| FR-18 | The owner shall be able to order an item from the *Today* page or the item page in one click, also when enough is already on the way (for example a late delivery). The system shall warn that units are already on the way. | C |

**Acceptance criteria**

- FR-11: Comb has min 2, target 6, free 1, nothing on the way → suggest 5. With 3 on the way → nothing suggested (1 + 3 > 2).
- FR-12: A supplier with 2 delivery days, order sent on 20.11 → expected 22.11. Ordering a tea from the honey supplier is refused. An order with all amounts 0 is refused.
- FR-13: Order of 10 honey: receive 4 → Partly received, stock +4, on the way 6. Receive 6 more → Received. Receiving 11 at once is refused and nothing changes.

## 4.4 Customer orders

| ID | Requirement | Prio |
|----|-------------|------|
| FR-19 | Any user shall be able to create a customer order with customer name (required), phone (optional), pickup day (optional, not in the past) and at least one item with a whole amount ≥ 1. The order starts as *New*. A customer with the same phone number is reused. | M |
| FR-20 | A customer order shall follow this life cycle: New → Confirmed → Ready → Completed (picked up). New, Confirmed and Ready orders can be Cancelled. Completed orders become Returned when everything is returned. All other changes shall be refused. | M |
| FR-21 | An order can be confirmed only if every item has enough free to sell. Confirmed and Ready orders keep their units aside. | M |
| FR-22 | When an order is picked up (Completed), its units are taken from stock and written in the stock history as sale. Cancelling a Confirmed or Ready order makes the kept-aside units free again. | M |
| FR-23 | Items of an order can be added or removed only while it is New. An order keeps at least one item. | S |
| FR-24 | The system shall show the history of each order (status changes with time, user and note). | S |

**Acceptance criteria**

- FR-19: An order without a name, without items, with amount 0 or 1.5, or with a pickup day in the past is refused with a message.
- FR-20: Every pair (old status, new status) not in the life cycle is refused, e.g. New → Ready, Completed → Cancelled, Cancelled → Confirmed.
- FR-21: Comb has 3 in stock. Order A confirms 2 → OK. Order B for 2 → refused "Not enough in stock … free 1"; B stays New. Confirming exactly the free amount works.
- FR-22: 12 honey, order of 4 → after Confirmed and Ready still 12 in stock, after pickup 8 in stock and 0 kept aside. After cancel of a confirmed order, free to sell is back to 12.

## 4.5 Returns

| ID | Requirement | Prio |
|----|-------------|------|
| FR-25 | Any user shall be able to register a return for a picked-up order within 14 days after pickup. The amount must be between 1 and *bought − already returned*, and a reason is required. The refund is amount × the price paid. | M |
| FR-26 | For each return the user chooses *back on shelf* (stock goes up, history line "return") or *damaged* (stock does not change). | M |
| FR-27 | When all units of an order are returned, the order becomes *Returned*. | S |

**Acceptance criteria**

- FR-25: Pickup on day 0: a return on day 13 and day 14 works, on day 15 it is refused. Returning 3 of 2 bought is refused. An order that is not picked up cannot have returns.
- FR-26: Bought 3 honey (stock 9 after pickup). Return 1 back on shelf → stock 10, refund €8.00. Return 2 damaged → stock stays 9.

## 4.6 Prices

| ID | Requirement | Prio |
|----|-------------|------|
| FR-28 | The owner shall be able to set a new selling and buying price starting today or on a later day. Old prices stay in the history. Two changes on the same day: the later one replaces the earlier one. | M |
| FR-29 | Prices shall be above 0, have at most 2 decimals, the selling price shall not be lower than the buying price, and the start day shall not be in the past. | M |
| FR-30 | Order lines shall keep the price that was valid when the item was added, so price changes never change existing orders. Supplier order lines keep the buying price of the day they were sent. | M |
| FR-31 | The system shall show the margin of each item ((sell − buy) / sell) against a target of 35 %, and a simulator that shows the margin of a new price before saving. | C |
| FR-32 | In the supplier order page the system shall warn when the buying price of an item went up in the last 14 days. | C |
| FR-33 | The start page shall show the stock value at buying price and the sales of the last 7 days minus refunds. | C |

**Acceptance criteria**

- FR-28: A price planned for 23.11 is not used on 20.11 and is used from 23.11 on. The history shows both prices.
- FR-29: Sell 4.00 / buy 5.00 → refused. Start day yesterday → refused. "abc" or "4.505" → refused. Sell = buy is allowed.
- FR-30: Order with honey at €8.00, then price changes to €9.50: the old order total stays €8.00, a new order uses €9.50.

## 4.7 Won't (this version)

| ID | Requirement | Prio |
|----|-------------|------|
| FR-35 | Online shop where customers order themselves. | W |
| FR-36 | Payments, cash register and receipts. | W |
| FR-37 | Several shops or storage locations. | W |
| FR-38 | Sending supplier orders by e-mail or reminders by SMS. | W |
| FR-39 | Barcode scanning in count mode. | W |

FR-34 was added later by the change request CR-01 (see the change request document):

| ID | Requirement | Prio |
|----|-------------|------|
| FR-34 | Orders that are *Ready* for more than 3 days without pickup shall be shown as an alert "not picked up" on *Today* and marked in the order list, so the shop can call the customer or cancel the order and free the units. | S |

**Acceptance criteria FR-34:** An order marked Ready on 20.11 is not flagged on 23.11 (3 days) and is flagged on 24.11. It disappears from the alerts when it is picked up or cancelled.

# 5. Non-functional requirements

| ID | Type | Requirement | How it is measured | Prio |
|----|------|-------------|--------------------|------|
| NFR-01 | Performance | Every page shall be generated in under 1 second with the demo data (16 items, ~20 orders) on a normal laptop. | System test measures each page; all under 1 s. | M |
| NFR-02 | Usability | Creating and confirming a customer order shall need only one form (one submit) after opening *New order*. All screens use plain shop words (no "SKU", "PO", "par"). | Counted in the system test: one POST from the form gives a Confirmed order. Review of page texts. | S |
| NFR-03 | Security | Passwords shall be stored only as salted hashes, never as plain text. Owner pages shall answer 403 to assistants and redirect to login when nobody is logged in. | Test checks the stored hash is not the password; tests for 403 and redirect. | M |
| NFR-04 | Integrity | Every action that changes stock (pickup, delivery, return, count) shall run in one database transaction: when a rule fails, nothing is saved. Stock in the database can never be negative (CHECK constraint). | Tests: failed confirm/receive leaves stock and status unchanged. | M |
| NFR-05 | Accuracy | Money shall be stored in whole cents (integers) so totals have no rounding errors. | Unit tests on money parsing and totals. | M |
| NFR-06 | Maintainability | Line coverage of the service layer shall be at least 85 %. All SQL is in one module (`repos.py`). | Coverage report. | S |
| NFR-07 | Portability | The system shall run on Python 3.8+ on Windows and Linux with Flask as the only runtime library and SQLite as database; the tests run on every push in CI (Ubuntu). | CI run on GitHub Actions; local run on Windows. | S |
| NFR-08 | Privacy | Only customer name and an optional phone number are stored; no payment or address data. | Review of the database schema. | M |

# 6. Assumptions

| ID | Assumption | Why |
|----|------------|-----|
| A-01 | There is one shop and one currency (euro). | The brief talks about *a* small shop. |
| A-02 | All items are counted in whole units (jar, pack, bag). Items sold by weight are not sold. | Keeps stock numbers simple; the shop sells packed goods only. |
| A-03 | Every item has exactly one supplier. | True for the current shop; makes the shopping list clear. |
| A-04 | Customers pay when they pick up. So stock goes down at pickup, not at confirmation. | Matches how phone orders work in small shops. |
| A-05 | "Sending" a supplier order means recording it; the owner calls or e-mails the supplier outside the system. | E-mail integration is out of scope (FR-38). |
| A-06 | The return period is 14 days after pickup (shop policy). | Common period in shops, easy to explain to customers. |
| A-07 | Damaged units in a delivery are sent back and the supplier still owes them. | Suppliers we looked at replace broken goods. |
| A-08 | Prices include VAT; VAT is not handled separately. | Small shop, prices on the shelf already include VAT. |
| A-09 | Only one person uses the system at the same moment. | Small shop with one computer at the counter. |
| A-10 | Low stock is judged on *free to sell*, not on *in stock*. | A phone order already kept aside should not hide a shortage. |

# 7. Constraints

- One developer, about four days of work, deadline 02.12.2026.
- Python 3.8, Flask and SQLite (what is installed on my laptop and easy to run for the teacher).
- The web server runs single-threaded because the app shares one SQLite connection (fits A-09).
- Only demo data; no real customers.

# 8. Open issues

| ID | Question | Current decision |
|----|----------|------------------|
| O-01 | Should assistants be allowed to cancel customer orders? | Yes for now; could become owner-only. |
| O-02 | What happens to a confirmed order when a count shows less stock than kept aside? | The count is saved; pickup then fails with "count it again". A better rule is open. |
| O-03 | Should a late supplier order send a reminder automatically? | No (FR-38 Won't), only the alert. |
| O-04 | Items sold by weight (e.g. loose tea) | Not supported (A-02). |
| O-05 | Same-day price changes replace each other; is a full audit of every change needed? | Not for this shop; the user name is stored on the price row. |

# Appendix A – Existing systems I looked at

**Loyverse POS (free point-of-sale app with inventory).** It shows a stock list with a low-stock
notification per item, lets you create purchase orders for a supplier and receive them partly, and
has stock adjustments and inventory counts. What I took from it: the *partial receive* of a purchase
order with "still to come" numbers, and the idea that a count only stores the difference. What I left
out: the full cash register, because the shop already has one (FR-36).

**Odoo Inventory and Purchase (open source ERP).** Odoo uses *reordering rules* with a minimum and a
maximum quantity per product; when the forecast drops below the minimum it proposes to buy up to the
maximum, and it counts incoming quantities in the forecast. Receipts can be split, the rest becomes a
*backorder*. What I took from it: the min/target rule including "on the way" (FR-11) and keeping the
rest of a partly delivered order open until it arrives or is closed (FR-13, FR-16). What I left out:
warehouses, routes and multi-step receipts, which are far too much for a small shop.

**Parcount (design concept on Behance for kitchen inventory).** Not a real product but a UI concept:
a counting mode with a very large +/− stepper, a stock table with level-versus-minimum bars, supplier
order "tickets" and a plate-cost donut. What I took from it: the visual style (red for actions,
brass for highlights, condensed headings), the level bars, the big counter and the supplier ticket.
I changed the content to a shop: plate cost became selling price split into buying price and margin.

**What I learned overall:** real systems separate *in stock* from *available* and count what is
already ordered from suppliers. Without that, the shop would order twice. Both real systems are much
bigger than what a small shop needs, so I kept only the parts that the hints in the brief asked for
(low stock, partial deliveries, returns, price changes over time, order life cycle).
