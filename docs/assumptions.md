# Assumptions and decision-cost sheet

All defaults in the menu catalogue are illustrative development assumptions and must be replaced by mentor/canteen-approved values.

## Preparation decision
A normal-approximation newsvendor rule is used:
- critical fractile = shortage penalty / (shortage penalty + assumed waste burden)
- assumed waste burden per excess unit = unit cost × (0.5 + perishability factor)
- preparation quantity = ceil(forecast mean + z × residual standard deviation), clipped at zero.

The waste burden multiplier and perishability factor are decision assumptions, not food-safety classifications. The system never decides whether food is safe to serve, retain or discard.

## Three policies
- Waste-minimizing: prepare approximately mean − 0.5 SD.
- Balanced: prepare at the cost-fractile recommendation.
- Shortage-minimizing: prepare approximately mean + 1.28 SD.

Policy costs use seeded Monte Carlo draws from a nonnegative normal approximation. They are expected simulated costs, not realized savings. A real deployment should estimate the demand distribution and penalties from approved local records.
