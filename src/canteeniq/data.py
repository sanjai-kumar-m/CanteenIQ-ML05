from __future__ import annotations
import numpy as np
import pandas as pd
from .menu import MENU

REQUIRED_COLUMNS = [
    "service_date","meal_slot","item_id","units_prepared","units_sold",
    "leftover_units","price_band","event_flag","day_type"
]
NONNEGATIVE = ["units_prepared","units_sold","leftover_units"]

def make_synthetic_data(days: int = 84, seed: int = 2026) -> pd.DataFrame:
    """Generate explicitly synthetic service records. Latent demand is retained only in a separate demo-only column."""
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2026-08-03", periods=days, freq="D")
    rows = []
    for item in MENU:
        base = {
            "BREAKFAST": {"IDLI":52,"DOSA":34,"PONGAL":29,"POORI":24,"VADAI":20},
            "LUNCH": {"MEALS":48,"SAMBAR_RICE":36,"LEMON_RICE":30,"CURD_RICE":27,"TOMATO_RICE":24},
            "SNACKS": {"SAMOSA":38,"BAJJI":25,"BONDA":28},
            "BEVERAGE": {"TEA":65,"COFFEE":42,"NEER_MOR":22},
        }[item["meal_slot"]][item["item_id"]]
        for i, date in enumerate(dates):
            dow = date.dayofweek
            weekend = dow >= 5
            event = int(i in {10, 23, 38, 57, 72})
            closure = int(i in {16, 45})
            seasonal = 1 + 0.10*np.sin(2*np.pi*i/7) + 0.06*np.sin(2*np.pi*i/30)
            day_factor = 0.72 if weekend else 1.0
            event_factor = 1.22 if event else 1.0
            if closure:
                day_factor = 0.0
            latent = max(0, int(round(base*seasonal*day_factor*event_factor + rng.normal(0, max(2,base*.12)))))
            # Planned preparation is deliberately sometimes insufficient to create known synthetic censored cases.
            prepared = max(0, int(round(base*seasonal*day_factor*(0.92 if i % 11 == 0 else 1.08) + rng.normal(0, max(1,base*.07)))))
            if closure:
                prepared = 0
            sold = min(latent, prepared)
            leftover = max(0, prepared-sold)
            rows.append({
                "service_date":date.date().isoformat(),
                "meal_slot":item["meal_slot"],
                "item_id":item["item_id"],
                "units_prepared":prepared,
                "units_sold":sold,
                "leftover_units":leftover,
                "price_band":"LOW" if item["unit_cost"] < 12 else ("MEDIUM" if item["unit_cost"] < 25 else "HIGH"),
                "event_flag":event,
                "day_type":"WEEKEND" if weekend else "WEEKDAY",
                "closure_flag":closure,
                "stockout_flag":int(prepared > 0 and sold == prepared and latent >= prepared),
                "data_origin":"SYNTHETIC",
                "demo_latent_demand":latent
            })
    return pd.DataFrame(rows)

def validate_schema(df: pd.DataFrame) -> list[str]:
    return [f"Missing required column: {c}" for c in REQUIRED_COLUMNS if c not in df.columns]

def validate_records(df: pd.DataFrame) -> pd.DataFrame:
    """Return row-level validation findings without silently dropping or mutating source rows."""
    out = df.copy()
    issues = []
    for idx, row in out.iterrows():
        problems=[]
        for col in NONNEGATIVE:
            value = pd.to_numeric(pd.Series([row.get(col)]), errors="coerce").iloc[0]
            if pd.isna(value) or value < 0:
                problems.append(f"{col} must be a non-negative number")
        if pd.notna(row.get("service_date")) and pd.isna(pd.to_datetime(row.get("service_date"), errors="coerce")):
            problems.append("service_date is not parseable")
        if str(row.get("event_flag")) not in {"0","1","0.0","1.0"}:
            problems.append("event_flag must be 0 or 1")
        issues.append("; ".join(problems))
    out["validation_issues"] = issues
    out["is_valid"] = out["validation_issues"].eq("")
    return out

def reconcile_inventory(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for c in NONNEGATIVE:
        out[c] = pd.to_numeric(out[c], errors="coerce")
    complete = out[NONNEGATIVE].notna().all(axis=1)
    out["reconciliation_difference"] = out["units_prepared"] - out["units_sold"] - out["leftover_units"]
    out["reconciled"] = complete & out["reconciliation_difference"].eq(0)
    out["reconciliation_status"] = np.where(~complete, "INCOMPLETE", np.where(out["reconciled"], "MATCH", "DISCREPANCY"))
    return out

def identify_censoring(df: pd.DataFrame) -> pd.DataFrame:
    """Only uses explicit stockout evidence/flag; equality alone is not treated as proof of stock-out."""
    out = df.copy()
    if "stockout_flag" in out:
        flags = pd.to_numeric(out["stockout_flag"], errors="coerce").fillna(0).eq(1)
        evidence_col = "stockout_flag"
    elif "stockout_evidence" in out:
        flags = out["stockout_evidence"].astype(str).str.strip().str.lower().isin(["yes","true","1","sold out"])
        evidence_col = "stockout_evidence"
    else:
        flags = pd.Series(False, index=out.index)
        evidence_col = "No stock-out evidence column"
    out["demand_censored"] = flags
    out["observed_sales_lower_bound"] = np.where(flags, pd.to_numeric(out["units_sold"], errors="coerce"), np.nan)
    out["censoring_evidence_source"] = evidence_col
    return out

def correct_closure_days(df: pd.DataFrame, dates: list[str]) -> pd.DataFrame:
    """Manager-entered closure correction; returns a new copy and keeps the original flag."""
    out=df.copy()
    if "closure_flag_original" not in out:
        out["closure_flag_original"] = out.get("closure_flag", 0)
    out["closure_flag"] = pd.to_datetime(out["service_date"]).dt.strftime("%Y-%m-%d").isin(dates).astype(int)
    out["closure_correction_applied"] = True
    return out
