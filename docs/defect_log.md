# Defect log (draft)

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
