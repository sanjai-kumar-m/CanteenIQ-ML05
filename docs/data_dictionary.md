# Data dictionary

Required ML-05 columns:
| Column | Meaning |
|---|---|
| service_date | Service date (ISO YYYY-MM-DD preferred) |
| meal_slot | BREAKFAST, LUNCH, SNACKS or BEVERAGE |
| item_id | Stable menu item key |
| units_prepared | Quantity prepared |
| units_sold | Quantity sold |
| leftover_units | Quantity recorded as leftover |
| price_band | LOW, MEDIUM or HIGH (or approved local categories) |
| event_flag | 0/1 planned-event indicator |
| day_type | WEEKDAY/WEEKEND or approved local type |

Supplementary columns: `stockout_flag` or `stockout_evidence` (must be evidence-backed), `closure_flag`, `data_origin`. The synthetic-only `demo_latent_demand` field is not valid observed data and must never be used as a real target or reported as real demand.

Inventory rule: where no other stock movement/disposal is documented, prepared = sold + leftover. Reconciliation adds diagnostics without changing the input source.
