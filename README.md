# CanteenIQ — Smart Canteen Food Waste Planner (ML-05)

CanteenIQ is a local-first decision-support prototype for forecasting next-service demand, recommending preparation quantities, comparing waste/shortage policies, auditing inventory and recording manager overrides.

> **Data integrity:** bundled records are synthetic. No genuine canteen observations, spot counts, mentor-approved cost matrix or mentor holdout were provided. Synthetic outputs are not field evidence and must not be reported as actual canteen results.

## Features
- Representative Tamil Nadu college menu: idli, dosai, pongal, poori, medu vadai, meals, sambar rice, lemon rice, curd rice, tomato rice, samosa, bajji, bonda, tea, filter coffee and neer mor.
- Schema validation, row validation and inventory reconciliation without source mutation.
- Explicit stock-out evidence flags; censored target rows excluded from supervised training.
- 7-day rolling baseline and HistGradientBoosting candidate with chronological 80/20 holdout.
- Residual-based uncertainty estimate (approximate, not calibrated).
- Cost-sensitive preparation quantity and three-policy Monte Carlo simulator.
- Manager confirm/override/cancel with SQLite audit history.
- Manual closure correction and CSV upload/download.
- Project evidence and requirement mapping.

## Run on Windows 10/11
1. Install Python 3.11 or 3.12 from https://www.python.org/downloads/ (tick **Add Python to PATH**).
2. Extract the ZIP.
3. Open PowerShell in the extracted `canteeniq_ml05` folder.
4. Run:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m pytest -q
python -m streamlit run app.py
```

Open the local URL printed by Streamlit (normally http://localhost:8501).

If PowerShell blocks activation, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` in that terminal, then activate again.

## Deploy free with Streamlit Community Cloud
1. Create a GitHub repository and upload the extracted project files.
2. Visit https://share.streamlit.io and sign in with GitHub.
3. Select **Create app**, choose the repository, branch `main`, and `app.py`.
4. Deploy. Keep `requirements.txt` in the repository root.
5. Check application logs and verify all pages.

Official guide: https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app

**Cloud persistence warning:** Streamlit Community Cloud is free, but local SQLite/filesystem persistence may not be durable across restarts/redeployments. Use local deployment for durable project demonstration or obtain an approved persistent database if production persistence is required.

## Tests
```powershell
python -m pytest -q
```

## Data import
Upload a CSV containing the nine mandatory columns listed in `docs/data_dictionary.md`. The app validates schema, records and inventory equation. A stock-out is identified only when an explicit `stockout_flag=1` or `stockout_evidence` is supplied. A row where sold equals prepared is not, by itself, proof of stock-out.

## Project files
- `app.py` — interactive manager dashboard
- `src/canteeniq/` — data, forecast, decision, persistence and reporting modules
- `tests/` — automated tests
- `data/` — synthetic demo dataset and import template
- `models/` — model artifact output folder
- `reports/figures/` — EDA visualizations
- `docs/` — source manifest, data dictionary, assumptions, issue log, traceability

## Academic limitations
The original ML-05 specification requires genuine spot-count evidence (or approved daily records) and a mentor-provided holdout/variant. These were not available during development. Ask the mentor to approve an alternative evidence arrangement. Do not present synthetic test outputs as real observations or mentor-approved validation.


## Generated submission documents
- `SRS.pdf` — project requirements and acceptance-test baseline.
- `final_report.pdf` — report with a 171-word abstract, methods, synthetic evaluation examples, EDA charts and limitations.
- `reports/figures/` — three generated EDA charts.
- `reports/model_evaluation_synthetic.csv` — per-item chronological metrics on synthetic data.
- `models/*.joblib` — 16 saved candidate models trained on synthetic demo data only.

For a guided Windows setup, double-click `run_local.bat`. It creates the virtual environment, installs dependencies, runs tests, regenerates EDA and models, then launches Streamlit.
