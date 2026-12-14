from __future__ import annotations
import numpy as np
import pandas as pd
from pathlib import Path
import joblib
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error
from .data import identify_censoring

FEATURES=["dow","day_of_year","event_flag","lag_1","lag_7","rolling_7","rolling_28"]

def prepare_item_frame(df: pd.DataFrame, item_id: str, use_uncensored_only: bool=True) -> pd.DataFrame:
    d=df[df.item_id.eq(item_id)].copy()
    d["service_date"]=pd.to_datetime(d["service_date"])
    d=d.sort_values("service_date").reset_index(drop=True)
    d=identify_censoring(d)
    # Build time features on the full chronological series so lag_1/lag_7 retain calendar meaning.
    d["dow"]=d.service_date.dt.dayofweek
    d["day_of_year"]=d.service_date.dt.dayofyear
    d["lag_1"]=d.units_sold.shift(1)
    d["lag_7"]=d.units_sold.shift(7)
    d["rolling_7"]=d.units_sold.shift(1).rolling(7,min_periods=3).mean()
    d["rolling_28"]=d.units_sold.shift(1).rolling(28,min_periods=7).mean()
    d=d.dropna(subset=FEATURES+["units_sold"]).copy()
    # Censored sales are lower bounds, not exact demand targets.
    if use_uncensored_only:
        d=d[~d["demand_censored"]].copy()
    return d

def _new_model():
    return HistGradientBoostingRegressor(max_iter=120, learning_rate=.06, max_leaf_nodes=7, l2_regularization=2.0, random_state=42)

def evaluate_item(df: pd.DataFrame, item_id: str) -> tuple[pd.DataFrame,pd.DataFrame]:
    d=prepare_item_frame(df,item_id)
    if len(d)<18:
        return pd.DataFrame([{"model":"Insufficient data","MAE":np.nan,"RMSE":np.nan,"holdout_rows":0}]), pd.DataFrame()
    split=max(1,int(len(d)*.8))
    train,test=d.iloc[:split],d.iloc[split:]
    xcols=FEATURES
    baseline_value=max(0.0,float(train.units_sold.tail(7).mean()))
    baseline_pred=np.full(len(test),baseline_value,dtype=float)
    model=_new_model()
    model.fit(train[xcols],train.units_sold)
    pred=np.maximum(0,model.predict(test[xcols]))
    metrics=pd.DataFrame([
        {"model":"7-day rolling mean","MAE":mean_absolute_error(test.units_sold,baseline_pred),"RMSE":mean_squared_error(test.units_sold,baseline_pred)**.5,"holdout_rows":len(test)},
        {"model":"HistGradientBoosting","MAE":mean_absolute_error(test.units_sold,pred),"RMSE":mean_squared_error(test.units_sold,pred)**.5,"holdout_rows":len(test)}
    ])
    evidence=test[["service_date","units_sold"]].copy()
    evidence["baseline_prediction"]=baseline_pred
    evidence["ml_prediction"]=pred
    return metrics,evidence

def forecast_next_service(df: pd.DataFrame, item_id: str, event_flag: int=0, service_date=None) -> dict:
    all_item=df[df.item_id.eq(item_id)].copy()
    if all_item.empty:
        raise ValueError(f"No observations for {item_id}")
    all_item["service_date"]=pd.to_datetime(all_item["service_date"])
    all_item=all_item.sort_values("service_date")
    # Lag features use the latest observed sales, including censored rows only as observed lower bounds;
    # this is conservative and explicitly identified in returned metadata.
    y=all_item.units_sold.astype(float).to_numpy()
    last_date=all_item.service_date.max()
    next_date=pd.Timestamp(service_date) if service_date is not None else last_date+pd.Timedelta(days=1)
    dow=next_date.dayofweek
    doy=next_date.dayofyear
    lag1=float(y[-1])
    lag7=float(y[-7]) if len(y)>=7 else float(y[0])
    roll7=float(np.mean(y[-7:]))
    roll28=float(np.mean(y[-28:]))
    row=pd.DataFrame([{"dow":dow,"day_of_year":doy,"event_flag":int(event_flag),"lag_1":lag1,"lag_7":lag7,"rolling_7":roll7,"rolling_28":roll28}])
    train=prepare_item_frame(df,item_id)
    model_name="7-day rolling baseline"
    point=roll7
    residuals=np.diff(y)
    sigma=float(np.std(residuals,ddof=1)) if len(residuals)>1 else max(1.0,roll7*.2)
    if len(train)>=18:
        model_path=Path(__file__).resolve().parents[2]/"models"/f"{item_id}.joblib"
        model=None
        if model_path.exists():
            try:
                bundle=joblib.load(model_path)
                model=bundle.get("model")
            except Exception:
                model=None
        if model is None:
            model=_new_model()
            model.fit(train[FEATURES],train.units_sold)
        point=float(model.predict(row[FEATURES])[0])
        model_name="Saved HistGradientBoosting candidate" if model_path.exists() else "HistGradientBoosting candidate"
        fitted=np.maximum(0,model.predict(train[FEATURES]))
        sigma=max(1.0,float(np.std(train.units_sold.to_numpy()-fitted,ddof=1)))
    # Estimate event uplift only from historical event vs non-event records, if enough examples exist.
    event_rows=all_item[all_item.event_flag.astype(int).eq(1)].units_sold
    normal_rows=all_item[all_item.event_flag.astype(int).eq(0)].units_sold
    uplift=0.0
    if int(event_flag)==1 and len(event_rows)>=2 and len(normal_rows)>=5:
        uplift=max(0.0,float(event_rows.mean()-normal_rows.mean()))
        point+=uplift
    censored_count=int(all_item.get("stockout_flag",pd.Series(0,index=all_item.index)).fillna(0).astype(int).sum())
    return {"mean":max(0.0,point),"std":max(1.0,sigma),"model":model_name,"event_uplift":uplift,"forecast_date":next_date.date().isoformat(),"training_rows":len(train),"censored_history_rows":censored_count,"uncertainty_method":"in-sample residual standard deviation; approximate, not calibrated prediction interval"}

def evaluate_all_items(df):
    frames=[]
    for item in sorted(df.item_id.unique()):
        metrics,_=evaluate_item(df,item)
        metrics.insert(0,"item_id",item)
        frames.append(metrics)
    return pd.concat(frames,ignore_index=True)
