---
title: "THE BEAR – Analysis and Design Models"
subtitle: "Use cases, domain model, state machines, ERD, design classes, sequence diagrams, architecture"
---

All diagrams are written in PlantUML. The sources are in `docs/diagrams/*.puml` and the pictures in
`docs/diagrams/png/`. They are rendered with `python tools/render_diagrams.py`.
Requirement IDs (FR-xx) refer to the requirements specification.

# 1. Use cases

![Use case diagram](../diagrams/png/use_cases.png)

**What it shows:** the two actors and the twelve use cases. The owner inherits everything the assistant
can do and has four more use cases (supplier orders, closing orders, prices, items and suppliers).
**Decision it supports:** rights are split by role exactly like FR-02, so the web layer needs only one
check (`owner_only`) instead of rules per page. Receiving a delivery stays with the assistant because
assistants unpack the boxes.

| Use case | Actor | Requirements | Sequence diagram |
|----------|-------|--------------|------------------|
| UC-01 Log in | both | FR-01, FR-02 | SD-01 |
| UC-02 View stock and alerts | both | FR-03, FR-04, FR-05, FR-07, FR-10, FR-33 | SD-02 |
| UC-03 Count stock | both | FR-06, FR-07 | SD-03 |
| UC-04 Create customer order | both | FR-19, FR-23, FR-30 | SD-04 |
| UC-05 Move customer order | both | FR-20, FR-21, FR-22, FR-24 | SD-04, SD-05 |
| UC-06 Register return | both | FR-25, FR-26, FR-27 | SD-05 |
| UC-07 Send supplier order | owner | FR-11, FR-12, FR-18, FR-32 | SD-02 |
| UC-08 Receive delivery | both | FR-13, FR-14, FR-15 | SD-06 |
| UC-09 Close or cancel supplier order | owner | FR-16 | SD-06 |
| UC-10 Change price | owner | FR-28, FR-29, FR-30, FR-31 | SD-07 |
| UC-11 Manage items and suppliers | owner | FR-08, FR-09, FR-17 | SD-08 |
| UC-12 Follow up orders not picked up (added by CR-01) | both | FR-34 | SD-09 |

## 1.1 UC-04 Create customer order

- **Actor:** shop assistant (or owner)
- **Precondition:** the user is logged in; the items exist and have a selling price.
- **Main flow:**
  1. The customer calls or comes in and says what they want.
  2. The user opens *New order*, types the customer name and (optional) phone and pickup day.
  3. The user sets the amount of each item with the +/− buttons. The page shows free-to-sell numbers and a running total.
  4. The user presses *Save and confirm*.
  5. The system checks the input, finds or creates the customer, saves the order as *New* with today's prices and then confirms it (UC-05).
  6. The system shows the order page with status *Confirmed*.
- **Alternative flows:**
  - 4a. The user presses *Save as New* instead: the order stays New (e.g. the customer still has to decide).
  - 5a. Name missing, no item, amount not a whole number, or pickup day in the past: the form is shown again with a message, nothing is saved.
  - 5b. Not enough free to sell for some item: the order is saved as *New* and the message names the items that are short.
- **Postcondition:** an order with at least one line exists; its prices are fixed (FR-30). If confirmed, the units are kept aside.

## 1.2 UC-05 Move customer order through its life cycle

- **Actor:** shop assistant (or owner)
- **Precondition:** the order exists and is not Cancelled or Returned.
- **Main flow:**
  1. The user opens the order. The page shows the steps New → Confirmed → Ready → Picked up and one red button for the next step.
  2. *Confirm*: the system checks free to sell for every line and keeps the units aside.
  3. *Packed, ready for pickup*: the status becomes Ready.
  4. *Picked up and paid*: the system takes the units from stock and writes a *sale* line in the stock history.
  5. Every step is added to the order history with time and user.
- **Alternative flows:**
  - 2a. Not enough free to sell: message "Not enough in stock: …", status stays New.
  - 1a. The customer cancels: the user writes an optional reason and presses *Cancel order*; units kept aside are free again.
  - 4a. A count after confirming showed fewer units than the order needs: pickup is refused with "count it again first".
  - Any step not allowed by the life cycle (e.g. New → Ready) is refused (FR-20).
- **Postcondition:** the order has the new status and a new history line; stock numbers match the status.

## 1.3 UC-06 Register return

- **Actor:** shop assistant (or owner)
- **Precondition:** the order is *Completed* and was picked up at most 14 days ago.
- **Main flow:**
  1. The customer brings back an item. The user opens the order.
  2. In *Customer brings something back* the user picks the item, the amount, writes why and chooses *Fine – back on shelf* or *Damaged – throw away*.
  3. The system checks the amount and the 14 days, saves the return with the refund (amount × price paid).
  4. If back on shelf, stock goes up and a *return* line is written.
  5. The system shows "Give back €x to the customer".
- **Alternative flows:**
  - 3a. More than still returnable, 0, no reason, or more than 14 days: message, nothing saved.
  - 4a. Every unit of the order is now returned: the order becomes *Returned*.
- **Postcondition:** the return and the refund are stored; stock is correct.

## 1.4 UC-07 Send supplier order

- **Actor:** owner
- **Precondition:** logged in as owner; the supplier has items.
- **Main flow:**
  1. The owner sees on *Today* that items are low and clicks *Build order* (or *Order* on an item row).
  2. The system shows the suppliers on the left, with the estimated total of what is low.
  3. For the chosen supplier the system lists all its items; low items already have the amount that brings them back to target (FR-11).
  4. The owner changes amounts if needed, adds a note and presses *Send*.
  5. The system saves the order as *Sent* with the buying prices of today and the expected day.
- **Alternative flows:**
  - 1a. The owner clicks *Order more* for an item that already has enough on the way: the system fills it up to target anyway and shows a warning that units are already on the way (FR-18).
  - 3a. A buying price went up in the last 14 days: a yellow note is shown (FR-32).
  - 5a. All amounts are 0, or an item of another supplier is posted: message, nothing saved.
- **Postcondition:** a Sent supplier order exists; its units count as *on the way*, so the item leaves the shopping list.

## 1.5 UC-08 Receive delivery

- **Actor:** shop assistant (or owner)
- **Precondition:** a supplier order is *Sent* or *Partly received*.
- **Main flow:**
  1. The boxes arrive. The user opens the supplier order (from *Today → Waiting for delivery*).
  2. For each line the page shows ordered, arrived, still to come; the *good* field is filled with what is still to come.
  3. The user corrects the numbers to what really arrived and enters damaged units.
  4. The system adds good units to stock, writes *delivery* lines and saves the delivery.
  5. The order becomes *Received* when everything arrived, otherwise *Partly received*.
- **Alternative flows:**
  - 3a. Good + damaged is more than still expected: message, nothing saved.
  - 3b. Everything 0: message, nothing saved.
  - 5a. The supplier says the rest will not come: the owner closes the order (UC-09).
- **Postcondition:** stock and *on the way* numbers are correct; each delivery is stored separately.

# 2. Domain model

![Domain model](../diagrams/png/domain_model.png)

**What it shows:** the concepts of the shop without any technical detail: items with their supplier and
prices, customer orders with lines, history steps and returns, supplier orders with lines and
deliveries, and the stock history. **Decision it supports:** *Price* is its own concept (not a field
of Item) because the brief asks for price changes over time, and *Delivery* is its own concept because
one supplier order can arrive in several parts.

# 3. State machines

## 3.1 Customer order (most important entity)

![State machine customer order](../diagrams/png/state_customer_order.png)

**What it shows:** the life cycle of a customer order with guards and actions. Every transition is
labelled with the requirement that asks for it. **Decision it supports:** stock is only *kept aside*
in Confirmed/Ready and only *taken* at pickup (assumption A-04). The allowed transitions are coded as
one table (`NEXT` in `orders.py`), so the code and this diagram can be compared line by line.
The sub-state *NotPickedUp* inside *Ready* was added by the change request CR-01 (FR-34); it is not a new
status in the database but a condition (Ready for more than 3 days) that the system shows as an alert.

## 3.2 Supplier order

![State machine supplier order](../diagrams/png/state_supplier_order.png)

**What it shows:** a supplier order is sent at once (there is no draft state; the owner found a draft
step confusing) and can be received in parts. **Decision it supports:** *Closed* is separate from
*Received*, so the owner can stop waiting for missing units and the shopping list shows them again.

# 4. Entity-relationship diagrams

## 4.1 Conceptual ERD

![Conceptual ERD](../diagrams/png/erd_conceptual.png)

**What it shows:** the entities and their relationships with cardinalities (crow's foot). Every entity
matches a domain concept:

| ERD entity | Domain concept |
|------------|----------------|
| USER | User |
| SUPPLIER | Supplier |
| PRODUCT | Item |
| PRICE | Price |
| STOCK_MOVEMENT | StockChange |
| CUSTOMER | Customer |
| CUSTOMER_ORDER | CustomerOrder |
| ORDER_LINE | OrderLine |
| ORDER_EVENT | OrderStep |
| RETURN | Return |
| PURCHASE_ORDER | SupplierOrder |
| PO_LINE | SupplierOrderLine |
| DELIVERY | Delivery |
| DELIVERY_LINE | DeliveryLine |

## 4.2 Logical ERD

![Logical ERD](../diagrams/png/erd_logical.png)

**What it shows:** the tables as they are in `schema.sql`, with keys, types and constraints.
**Decision it supports:** money is stored as whole cents (NFR-05) and important rules are also
checked by the database (`on_hand >= 0`, `target_level > min_level`, `qty_received <= qty_ordered`,
allowed status values), so a bug in the code cannot store an impossible state (NFR-04).

## 4.3 Normalisation (3NF)

- **1NF:** every column holds one value; order lines, supplier order lines and deliveries are separate tables instead of lists in one column.
- **2NF:** every table has a single-column surrogate key (`id`), so no attribute can depend on only part of a key. Natural keys are kept as `UNIQUE` constraints (`sku`, `email`, `(order_id, product_id)`, `(po_id, product_id)`).
- **3NF:** no non-key column depends on another non-key column. For example the supplier name is not stored in `products` (only `supplier_id`), the customer name is not stored in `customer_orders`, and the current price is not stored in `products` but found in `prices` by date.

**Price snapshots are not denormalisation.** `order_lines.unit_price_cents` and
`po_lines.unit_cost_cents` look like copies of `prices`, but they store a different fact: the price
that was agreed for this order. FR-30 requires that this does not change later.

**Denormalisation I accepted, with reasons:**

| Column | Could be computed from | Why it is stored |
|--------|------------------------|------------------|
| `products.on_hand` | sum of `stock_movements.change` | Read on almost every page; the `CHECK (on_hand >= 0)` protects against selling stock that is not there. It is always changed in the same transaction as the movement row (NFR-04). |
| `po_lines.qty_received`, `qty_rejected` | sums of `delivery_lines` | Needed for "still to come", for *on the way* and for the status after each delivery; with the `CHECK (qty_received <= qty_ordered)` the database refuses over-deliveries. Updated in the same transaction as the delivery line. |

*Kept aside* and *on the way* are **not** stored; they are computed in one query from the open orders,
so they can never be out of date.

# 5. Design class diagram

![Design class diagram](../diagrams/png/design_classes.png)

**What it shows:** the classes of the code with attributes, key methods, visibility (+ public,
− private) and associations. **Design patterns used:**

- **Facade – `Shop`.** The web layer talks to one object that holds all services. Routes stay thin and tests can build a `Shop` with an in-memory database.
- **Strategy – `ReorderRule` / `MinTargetRule`.** The rule for "low" and "how much to buy" is an interchangeable object. Another rule (for example based on sales speed) can be added without touching `StockService`. The decision table tests (TC-02) test this class alone.
- **Repository – `ProductRepo`, `OrderRepo`, …** All SQL is in `repos.py` (NFR-06). Services contain only rules.
- **State table – `NEXT`.** The allowed status changes of a customer order are data, not `if` chains; `can_move()` reads it. This makes the state machine of section 3.1 directly testable (TC-05, 36 combinations).
- **Dependency injection of `Clock`.** Services ask an injected clock for the time. Tests use `FixedClock` and move it forward to test the 14-day return window and late deliveries.

# 6. Sequence diagrams

Every use case appears in at least one sequence diagram (see the table in section 1).

## SD-01 Log in and open an owner page
![SD-01](../diagrams/png/seq_01_login.png)

Shows the login check and the role check. Includes the error path (wrong password) and the 403 path. Supports FR-01, FR-02.

## SD-02 Shopping list and sending a supplier order
![SD-02](../diagrams/png/seq_02_shopping_list_send.png)

Shows how the Strategy object is asked for every item and how sending copies today's buying price. Error path: nothing to order / wrong supplier.

## SD-03 Counting an item
![SD-03](../diagrams/png/seq_03_count.png)

Shows that only the difference is written to the history and that stock and history change in one transaction.

## SD-04 Create and confirm a customer order (with error path)
![SD-04](../diagrams/png/seq_04_create_confirm.png)

The key scenario of the system. The *alt* block is the error path: when one line wants more than is
free to sell, the transaction is rolled back and the order stays New.

## SD-05 Pickup and return
![SD-05](../diagrams/png/seq_05_pickup_return.png)

Shows that stock goes down at pickup and up again only for returns that go back on the shelf.

## SD-06 Partial delivery and closing the rest (with error path)
![SD-06](../diagrams/png/seq_06_receive.png)

The second error path: entering more than is still expected is refused before anything is written.

## SD-07 Change a price
![SD-07](../diagrams/png/seq_07_price.png)

Shows the price rules and the "one price per day" rule (replace instead of add).

## SD-08 Add a supplier and an item
![SD-08](../diagrams/png/seq_08_add_item.png)

Shows that a new item always gets a first price and, if it has starting stock, a *start* line in the history.

## SD-09 Orders not picked up (change request CR-01)
![SD-09](../diagrams/png/seq_09_not_picked_up.png)

Added for CR-01. The *Ready* time is read from the order history, so no new column was needed.
The alternative path is the cancel, which reuses the existing transition from UC-05.

# 7. Architecture

![Architecture](../diagrams/png/architecture.png)

**What it shows:** three layers. The presentation layer (Flask routes and Jinja templates) only reads
form fields, calls a service and chooses a page. The service layer holds all business rules and raises
`ShopError` with a message for the user. The data layer is the only place with SQL.
**Decision it supports:** the rules can be tested without a browser or web server (most tests call the
services directly), and the database could be changed by rewriting only `repos.py`.

**Alternatives I considered:**

| Option | Why not chosen |
|--------|----------------|
| ORM (SQLAlchemy) instead of hand-written repositories | One more library to learn and install; the schema is small and the SQL stays readable. |
| Single-page app (React) + JSON API | More code for the same screens; server-rendered pages are enough for one computer in a shop. |
| Store only stock movements and compute stock every time | Cleaner in theory (no denormalisation), but every page would sum the whole history; see 4.3. |
| Reduce stock at confirmation instead of at pickup | Simpler, but a cancelled order would need a "return" movement and the stock history would show sales that never happened. |
