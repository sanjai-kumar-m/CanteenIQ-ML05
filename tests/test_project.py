import sys
import pandas as pd
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parents[1]/"src"))
from canteeniq.menu import MENU
from canteeniq.data import make_synthetic_data, validate_schema, validate_records, reconcile_inventory, identify_censoring, correct_closure_days
from canteeniq.forecast import forecast_next_service, evaluate_item
from canteeniq.decision import recommend_quantity, simulate_policies

def test_menu_has_tamil_nadu_items_and_all_slots():
    assert len(MENU)==16
    assert {x["meal_slot"] for x in MENU}=={"BREAKFAST","LUNCH","SNACKS","BEVERAGE"}

def test_schema_and_synthetic_origin():
    df=make_synthetic_data()
    assert validate_schema(df)==[]
    assert set(df.data_origin)=={"SYNTHETIC"}

def test_inventory_reconciliation_does_not_mutate():
    df=make_synthetic_data().head(3).copy()
    df.loc[df.index[0],"leftover_units"]+=2
    before=df.copy(deep=True)
    audit=reconcile_inventory(df)
    assert audit.reconciliation_status.iloc[0]=="DISCREPANCY"
    assert df.equals(before)

def test_stockout_requires_explicit_flag():
    df=make_synthetic_data().head(5).drop(columns=["stockout_flag"])
    assert not identify_censoring(df).demand_censored.any()

def test_closure_correction_preserves_original_flag():
    df=make_synthetic_data().head(10)
    corrected=correct_closure_days(df,[df.service_date.iloc[0]])
    assert corrected.closure_flag.iloc[0]==1
    assert "closure_flag_original" in corrected

def test_forecast_event_and_penalty_sensitivity():
    df=make_synthetic_data()
    item="IDLI"
    normal=forecast_next_service(df,item,0)
    event=forecast_next_service(df,item,1)
    assert event["mean"]>=normal["mean"]
    low=recommend_quantity(30,5,8,5,.9)["quantity"]
    high=recommend_quantity(30,5,8,100,.9)["quantity"]
    assert high>=low

def test_three_policies_and_chronological_metrics():
    df=make_synthetic_data()
    sim=simulate_policies(30,5,12,20,.8)
    assert len(sim)==3 and sim.expected_total_cost.notna().all()
    metrics,evidence=evaluate_item(df,"IDLI")
    assert len(metrics)>=1
    if not evidence.empty:
        assert pd.to_datetime(evidence.service_date).is_monotonic_increasing


def test_flagged_stockout_is_excluded_from_training_targets():
    from canteeniq.forecast import prepare_item_frame
    df=make_synthetic_data()
    item="IDLI"
    flagged=df[(df.item_id==item) & (df.stockout_flag==1)]
    assert not flagged.empty
    prepared=prepare_item_frame(df,item,use_uncensored_only=True)
    prepared_dates=set(pd.to_datetime(prepared.service_date).dt.strftime("%Y-%m-%d"))
    flagged_dates=set(pd.to_datetime(flagged.service_date).dt.strftime("%Y-%m-%d"))
    assert prepared_dates.isdisjoint(flagged_dates)

def test_manager_action_audit_roundtrip(tmp_path, monkeypatch):
    from canteeniq import store
    monkeypatch.setattr(store,"db_path",lambda: tmp_path/"test.sqlite")
    store.save_action("IDLI","2026-10-26",40,42,"overridden","Event estimate")
    actions=store.get_actions()
    assert len(actions)==1
    assert actions.iloc[0]["action"]=="overridden"
    assert int(actions.iloc[0]["manager_quantity"])==42
