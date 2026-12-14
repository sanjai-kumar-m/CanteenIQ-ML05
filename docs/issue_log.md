# Issue and resolution log

| ID | Issue / limitation | Resolution / status |
|---|---|---|
| I-01 | Genuine two-day spot counts unavailable | Open; synthetic demo explicitly labelled; request mentor-approved alternative |
| I-02 | Mentor holdout and team-specific cost matrix unavailable | Open; placeholders clearly marked; do not claim final field validation |
| I-03 | Sales may be censored at stock-out | Implemented explicit evidence-based flag; flagged target rows excluded from supervised fit |
| I-04 | Local SQLite persistence on free cloud may be ephemeral | Documented; local deployment is reliable fallback; cloud persistence requires external service (not added) |
| I-05 | Forecast uncertainty uses residual SD approximation | Disclosed; calibration requires real holdout data |

| I-06 | Seaborn barplot raised `ValueError: Invalid RGBA argument: None` in the execution environment | Replaced categorical plotting with Matplotlib `Axes.barh`/`Axes.bar`; EDA generation then succeeded |
| I-07 | Baseline metric prediction vector had mismatched length (test rows squared) | Replaced `np.repeat` on a vector with a fixed-length `np.full`; model evaluation succeeded |
| I-08 | Chronological feature lags were being computed after censored-row removal | Moved lag/rolling feature construction before filtering censored target rows, preserving the original time axis |
| I-09 | One test omitted the pandas import | Added `import pandas as pd`; full current test suite passed |
