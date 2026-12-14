from __future__ import annotations
import numpy as np
import pandas as pd
from statistics import NormalDist

def recommend_quantity(mean: float, std: float, unit_cost: float, shortage_penalty: float,
                       perishability: float=1.0, waste_multiplier: float=1.0) -> dict:
    mean=max(0.0,float(mean)); std=max(0.0,float(std))
    unit_cost=max(0.0,float(unit_cost)); shortage_penalty=max(0.0,float(shortage_penalty))
    perishability=float(np.clip(perishability,0,1))
    # Transparent assumption: expected waste burden = purchase cost x (0.5 + perishability) x multiplier.
    waste_cost=unit_cost*(0.5+perishability)*max(0,float(waste_multiplier))
    total=shortage_penalty+waste_cost
    fractile=shortage_penalty/total if total>0 else .5
    z=NormalDist().inv_cdf(float(np.clip(fractile,.001,.999)))
    qty=max(0,int(np.ceil(mean+z*std)))
    return {"quantity":qty,"critical_fractile":fractile,"waste_cost_per_unit":waste_cost,"z_value":z}

def simulate_policies(mean,std,unit_cost,shortage_penalty,perishability=1.0,seed=17,n=30000):
    rng=np.random.default_rng(seed)
    demand=np.maximum(0,rng.normal(max(0,mean),max(.1,std),n))
    waste_cost=float(unit_cost)*(.5+float(np.clip(perishability,0,1)))
    balanced=recommend_quantity(mean,std,unit_cost,shortage_penalty,perishability)["quantity"]
    quantities=[
        ("Waste-minimizing",max(0,int(np.floor(mean-.5*std)))),
        ("Balanced",balanced),
        ("Shortage-minimizing",max(0,int(np.ceil(mean+1.28*std))))
    ]
    rows=[]
    for policy,q in quantities:
        waste=np.maximum(q-demand,0)
        shortage=np.maximum(demand-q,0)
        ew=float(waste.mean()); es=float(shortage.mean())
        wc=ew*waste_cost; sc=es*float(shortage_penalty)
        rows.append({"policy":policy,"prep_quantity":q,"expected_waste_units":ew,"expected_shortage_units":es,
                     "expected_waste_cost":wc,"expected_shortage_cost":sc,"expected_total_cost":wc+sc})
    return pd.DataFrame(rows)

def scenario_sensitivity(mean,std,unit_cost,penalties,perishability):
    rows=[]
    for p in penalties:
        r=recommend_quantity(mean,std,unit_cost,p,perishability)
        rows.append({"shortage_penalty":float(p),"recommended_quantity":r["quantity"],"critical_fractile":r["critical_fractile"]})
    return pd.DataFrame(rows)
