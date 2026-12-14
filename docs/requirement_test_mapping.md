# Requirement-to-test mapping

| Requirement | Implementation | Test / evidence |
|---|---|---|
| FR-01 inventory reconciliation | `data.reconcile_inventory` | `test_inventory_reconciliation_does_not_mutate` |
| FR-02 baseline + candidate | `forecast.evaluate_item` | `test_three_policies_and_chronological_metrics` |
| FR-03 censoring | `data.identify_censoring`, censored training rows excluded | `test_stockout_requires_explicit_flag` |
| FR-04 three policies | `decision.simulate_policies` | `test_three_policies_and_chronological_metrics` |
| FR-05 uncertainty/override | `forecast.forecast_next_service`, SQLite manager actions | manual UI evidence; DB audit |
| AT-01 | Synthetic explicit stockout flags; flagged records excluded from supervised target | `test_stockout_requires_explicit_flag` + Project Evidence page |
| AT-02 | Event input affects forecast where historical event uplift estimable | `test_forecast_event_and_penalty_sensitivity` |
| AT-03 | Shortage penalty controls newsvendor critical fractile | `test_forecast_event_and_penalty_sensitivity` |
| NFR-03 | Manual closure correction function | `test_closure_correction_preserves_original_flag` |
