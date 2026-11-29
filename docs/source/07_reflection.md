---
title: "THE BEAR – Reflection"
subtitle: "Rashad Hummatov"
---

# Requirement problems I found late

**The scope was too big at the start.** Before THE BEAR I started twice with other ideas from the pool
and a restaurant version of this topic. Each time I had many user types (chef, admin, coach, parent…)
and many screens, and when I tried the first screens myself they were confusing. I lost most of two
days before I accepted that a small shop with only two roles is enough to show the engineering work.
The cost was time: the documents had to be written in the last days instead of along the way.

**"In stock" was the wrong number for low-stock alerts.** My first idea was to compare *in stock* with
the minimum. When I went through the phone-order use case I saw that a confirmed order can take the
last jars while the shelf still looks full. The rule had to use *free to sell* (assumption A-10) and the
shopping list had to subtract what is *on the way*. This changed FR-04 and FR-11 and the decision table,
but because I found it before the tests were written, it cost little.

**Late deliveries were not covered.** When I clicked through the system as the owner I saw decaf beans *out of stock*
with no way to order them: six bags were already on a supplier order that was three days late, so the
shopping list said "buy 0". The requirement "do not order twice" was right, but incomplete. I added
FR-18 (*Order more* with a warning) and the *Late* badge. A similar late find became the change request
CR-01: orders that are ready but never picked up keep stock blocked.

**Unclear price rule.** I had not decided what happens when the price is changed twice on the same day.
Two tests failed (D-04) before I wrote the rule down: the later change replaces the earlier one.

# Where the implementation deviates from the design

- **Supplier orders have no draft state.** Odoo and Loyverse both have a draft purchase order, and in
  my earlier restaurant attempt I had one too. Testing it as the owner, the extra step was only
  confusing, so in THE BEAR an order is sent at once and the state machine starts at *Sent*.
- **Alert texts are built in the web layer.** The architecture says routes only call services. The list of
  alerts on *Today* is put together in `web.py` from three services. It is presentation logic, so I left
  it (code review point 15), but a small `AlertService` would be cleaner.
- **Count progress is kept in the session, not in the database.** Which items were already counted today
  is not part of the domain model; it disappears when the browser is closed. Good enough for one counting
  round, not for a count that takes several days.
- **Two stored totals.** `products.on_hand` and `po_lines.qty_received` can be computed from other
  tables. I kept them on purpose and wrote the reasons in the ERD section.

# What I would do differently

1. **Pick a small scope on day one** and test it on paper with the person who will use it, before
   drawing any diagram.
2. **Write the expected values from the acceptance criteria before writing the test code.** Six of ten
   defects in the log are mistakes in my own tests, mostly wrong expected values.
3. **Show the screens earlier.** The two most useful changes (photos and the *Order more* button) came
   from one look at the running app.
4. **Keep the documents next to the code from the start**, so the traceability matrix grows with the
   work. Generating the tables from the test markers helped a lot here, and I would do that from the
   first test.

# Use of AI tools

I used an AI assistant (Claude) during the whole project. It wrote first versions of most of the code,
the tests, the PlantUML diagrams and drafts of these documents, and it helped me find and explain bugs.
I decided the topic, the scope, the two roles and the shop, I checked every feature in the browser and
asked for changes when something was confusing (simpler words, photos, the *Order more* button, the
pickup reminder). I read the generated code and documents, ran all tests, and changed or removed parts
that did not match what I wanted. Mistakes that came from this work are in the defect log like any other
defect. The design reference (colours, fonts, page layout) came from a Behance concept I chose myself;
the item photos are free Unsplash photos listed in `docs/image_credits.md`.
