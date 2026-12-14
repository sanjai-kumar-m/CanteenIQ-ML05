from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/"src"))

import streamlit as st
import pandas as pd
import plotly.express as px
from canteeniq.menu import MENU
from canteeniq.data import make_synthetic_data, validate_schema, validate_records, reconcile_inventory, identify_censoring, correct_closure_days
from canteeniq.forecast import forecast_next_service, evaluate_item, evaluate_all_items
from canteeniq.decision import recommend_quantity, simulate_policies, scenario_sensitivity
from canteeniq.store import init_db, save_action, get_actions

st.set_page_config(page_title="CanteenIQ | Smart Food Planning",page_icon="🥗",layout="wide")
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@600;700;800&display=swap');
html,body,[class*="css"]{font-family:'DM Sans',sans-serif}
[data-testid="stAppViewContainer"]{background:linear-gradient(145deg,#f4f8f6,#eaf2ef)}
[data-testid="stSidebar"]{background:#102d35}
[data-testid="stSidebar"] *{color:#f4fbf8}
h1,h2,h3{font-family:'Manrope',sans-serif;color:#102d35;letter-spacing:-.03em}
div[data-testid="stMetric"]{background:white;border:1px solid #dce9e4;border-radius:16px;padding:15px;box-shadow:0 5px 18px #102d3510}
.stButton>button{border-radius:10px;background:#087e78;color:white;border:0;transition:all .18s ease}
.stButton>button:hover{background:#06615d;transform:translateY(-1px)}
[data-testid="stDataFrame"]{border-radius:12px}
section[data-testid="stSidebar"] .stRadio label{font-weight:600}
</style>
""",unsafe_allow_html=True)

@st.cache_data
def demo_data():
    return make_synthetic_data()

df=demo_data()
init_db()
st.sidebar.markdown("# 🥗 CanteenIQ")
st.sidebar.caption("SMART CANTEEN FOOD-WASTE PLANNER")
page=st.sidebar.radio("WORKSPACE",["Overview","Demand Forecast","Preparation Planner","Policy Simulator","Data Quality","Manager Overrides","Project Evidence"])
st.sidebar.divider()
st.sidebar.warning("SYNTHETIC DEMO MODE\nNo genuine canteen observations supplied.")
st.sidebar.caption("Local-first · No paid services")

menu_df=pd.DataFrame(MENU)
def item_name(item_id):
    x=menu_df[menu_df.item_id.eq(item_id)]
    return x.item_name.iloc[0] if len(x) else item_id
def item_assumptions(item_id):
    x=menu_df[menu_df.item_id.eq(item_id)].iloc[0]
    return float(x.unit_cost),float(x.shortage_penalty),float(x.perishability)

if page=="Overview":
    st.title("Food intelligence, made practical.")
    st.caption("Plan the next service with demand, uncertainty, waste and shortage costs in one place.")
    st.info("All records and metrics in this demonstration are synthetic. Replace with approved canteen records before making operational decisions.")
    c1,c2,c3,c4=st.columns(4)
    c1.metric("Menu items",len(MENU)); c2.metric("Synthetic service days",df.service_date.nunique())
    c3.metric("Inventory discrepancies",int((~reconcile_inventory(df).reconciled).sum()))
    c4.metric("Simulated censored records",int(df.stockout_flag.sum()))
    st.subheader("Menu portfolio")
    st.dataframe(menu_df[["item_name","meal_slot","category","unit_cost"]].rename(columns={"item_name":"Menu item","meal_slot":"Service","category":"Category","unit_cost":"Demo unit cost (₹)"}),use_container_width=True,hide_index=True)
    daily=df.groupby("service_date",as_index=False).units_sold.sum()
    st.plotly_chart(px.area(daily,x="service_date",y="units_sold",title="Synthetic daily sales trend",template="plotly_white"),use_container_width=True)
    st.caption("Demo cost values are illustrative placeholders, not mentor-approved canteen costs.")

elif page=="Demand Forecast":
    st.title("Demand forecast")
    item=st.selectbox("Menu item",menu_df.item_id.tolist(),format_func=item_name)
    event=st.toggle("Planned event for next service",False)
    f=forecast_next_service(df,item,int(event))
    a,b,c=st.columns(3); a.metric("Expected demand",f"{f['mean']:.1f} units"); b.metric("Uncertainty (SD)",f"{f['std']:.1f} units"); c.metric("Censored history rows",f["censored_history_rows"])
    st.caption(f"{f['model']} · {f['forecast_date']} · {f['uncertainty_method']}")
    hist=df[df.item_id.eq(item)].copy()
    st.plotly_chart(px.line(hist,x="service_date",y="units_sold",title=f"{item_name(item)} — synthetic sales history",template="plotly_white"),use_container_width=True)
    metrics,evidence=evaluate_item(df,item)
    st.subheader("Chronological holdout comparison")
    st.dataframe(metrics,use_container_width=True,hide_index=True)
    if not evidence.empty:
        long=evidence.melt(id_vars="service_date",value_vars=["units_sold","baseline_prediction","ml_prediction"],var_name="series",value_name="units")
        st.plotly_chart(px.line(long,x="service_date",y="units",color="series",title="Holdout actual vs predictions",template="plotly_white"),use_container_width=True)
    st.caption("Censored rows are excluded from supervised target fitting; they are retained as lower-bound observations in the source data. Residual SD is approximate, not a calibrated interval.")

elif page=="Preparation Planner":
    st.title("Next-service preparation")
    item=st.selectbox("Choose menu item",menu_df.item_id.tolist(),format_func=item_name,key="prep_item")
    event=st.toggle("Event expected",False,key="prep_event")
    f=forecast_next_service(df,item,int(event)); cost,penalty,perish=item_assumptions(item)
    cost=st.number_input("Unit preparation cost (₹)",min_value=0.0,value=cost,step=1.0)
    penalty=st.number_input("Shortage penalty per unmet unit (₹)",min_value=0.0,value=penalty,step=1.0)
    perish=st.slider("Manager-approved perishability factor",0.0,1.0,perish,.05)
    r=recommend_quantity(f["mean"],f["std"],cost,penalty,perish)
    x,y,z=st.columns(3); x.metric("Forecast",f"{f['mean']:.1f}"); y.metric("Uncertainty SD",f"{f['std']:.1f}"); z.metric("Suggested preparation",f"{r['quantity']} units")
    st.write(f"Critical fractile: **{r['critical_fractile']:.3f}**. Estimated waste burden per excess unit: **₹{r['waste_cost_per_unit']:.2f}**.")
    st.caption("Formula: shortage penalty / (shortage penalty + assumed waste burden). No food-safety judgement is automated.")
    manager_qty=st.number_input("Manager quantity",min_value=0,max_value=10000,value=int(r["quantity"]),step=1)
    reason=st.text_input("Decision reason")
    c1,c2,c3=st.columns(3)
    if c1.button("Confirm recommendation"):
        save_action(item,f["forecast_date"],r["quantity"],r["quantity"],"confirmed","Manager confirmed")
        st.success("Confirmation saved.")
    if c2.button("Save override"):
        if manager_qty==r["quantity"]: st.warning("Change the quantity to save an override.")
        elif not reason.strip(): st.error("A reason is required.")
        else:
            save_action(item,f["forecast_date"],r["quantity"],manager_qty,"overridden",reason.strip()); st.success("Override saved.")
    if c3.button("Cancel recommendation"):
        if not reason.strip(): st.error("Enter a cancellation reason.")
        else: save_action(item,f["forecast_date"],r["quantity"],r["quantity"],"cancelled",reason.strip()); st.success("Cancellation recorded.")

elif page=="Policy Simulator":
    st.title("Waste vs. shortage simulator")
    item=st.selectbox("Menu item",menu_df.item_id.tolist(),format_func=item_name,key="policy_item")
    f=forecast_next_service(df,item)
    cost,penalty,perish=item_assumptions(item)
    cost=st.number_input("Unit cost (₹)",min_value=0.0,value=cost,key="sim_cost")
    penalty=st.number_input("Shortage penalty (₹)",min_value=0.0,value=penalty,key="sim_penalty")
    perish=st.slider("Perishability factor",0.0,1.0,perish,.05,key="sim_perish")
    sim=simulate_policies(f["mean"],f["std"],cost,penalty,perish)
    st.dataframe(sim,use_container_width=True,hide_index=True)
    st.plotly_chart(px.bar(sim,x="policy",y="expected_total_cost",color="policy",title="Expected simulated cost by policy",template="plotly_white"),use_container_width=True)
    st.subheader("AT-03 — shortage penalty sensitivity")
    penalties=st.slider("Penalty range",0,200,(10,100))
    sensitivity=scenario_sensitivity(f["mean"],f["std"],cost,[penalties[0],30,penalties[1]],perish)
    st.dataframe(sensitivity,use_container_width=True,hide_index=True)
    st.plotly_chart(px.line(sensitivity,x="shortage_penalty",y="recommended_quantity",markers=True,title="Preparation quantity as shortage penalty changes",template="plotly_white"),use_container_width=True)
    st.caption("Expected costs use a seeded normal-demand Monte Carlo approximation. Values are illustrative and depend on the displayed assumptions.")

elif page=="Data Quality":
    st.title("Data quality & inventory audit")
    st.caption("Upload a CSV using the nine mandatory ML-05 columns. Original rows are not modified.")
    upload=st.file_uploader("Upload approved canteen CSV",type=["csv"])
    source=df.copy()
    if upload:
        try:
            source=pd.read_csv(upload)
            schema=validate_schema(source)
            if schema: st.error("Schema errors: "+"; ".join(schema))
            else: st.success(f"Loaded {len(source)} rows. Check row-level validation below.")
        except Exception as exc:
            st.error(f"Could not read CSV: {exc}")
    if not validate_schema(source):
        validated=validate_records(source)
        audit=reconcile_inventory(validated)
        censored=identify_censoring(audit)
        a,b,c=st.columns(3); a.metric("Rows",len(source)); b.metric("Invalid rows",int((~validated.is_valid).sum())); c.metric("Reconciliation discrepancies",int((~audit.reconciled).sum()))
        st.dataframe(censored,use_container_width=True,hide_index=True)
        st.download_button("Download audit CSV",censored.to_csv(index=False),"canteen_data_audit.csv","text/csv")
        st.subheader("Manual closure-day correction")
        dates=st.text_input("Closure dates (YYYY-MM-DD, comma-separated)")
        if st.button("Apply closure correction"):
            try:
                selected=[x.strip() for x in dates.split(",") if x.strip()]
                corrected=correct_closure_days(source,selected)
                st.success("Correction prepared in a separate view; original uploaded records remain unchanged.")
                st.dataframe(corrected[["service_date","closure_flag","closure_correction_applied"]].head(30),use_container_width=True)
            except Exception as exc: st.error(str(exc))
        st.download_button("Download original uploaded data",source.to_csv(index=False),"source_records_unchanged.csv","text/csv")
    st.warning("A row is marked censored only when an explicit stockout_flag or stockout_evidence field is supplied. Equality of prepared and sold units alone is not proof.")

elif page=="Manager Overrides":
    st.title("Manager decision history")
    actions=get_actions()
    if actions.empty: st.info("No manager actions recorded yet.")
    else:
        st.dataframe(actions,use_container_width=True,hide_index=True)
        st.download_button("Export decision history",actions.to_csv(index=False),"manager_action_history.csv","text/csv")
    st.caption("SQLite history is local to this application instance. Free cloud hosting may not preserve local database files across restarts.")

elif page=="Project Evidence":
    st.title("Project evidence & acceptance tests")
    st.markdown("""
    **AT-01 — Early stock-out:** synthetic source records contain an explicit stockout flag. Forecast training excludes flagged rows instead of treating sold units as exact unconstrained demand. This is a simulated test, not observed canteen evidence.

    **AT-02 — Event cancelled:** toggle the planned-event input off/on and compare the forecast. The event uplift is estimated only when sufficient historical event/non-event examples exist.

    **AT-03 — Shortage penalty changed:** use the penalty slider in Policy Simulator. Higher shortage penalty should increase or preserve the recommended preparation quantity.
    """)
    st.subheader("Requirement coverage")
    coverage=pd.DataFrame([
        ("FR-01","Inventory reconciliation","Implemented; row-level audit"),
        ("FR-02","Baseline and candidate model","Implemented; chronological holdout"),
        ("FR-03","Stock-out censoring","Partial; explicit evidence-based exclusion"),
        ("FR-04","Three-policy cost simulation","Implemented with explicit assumptions"),
        ("FR-05","Uncertainty and manager override","Implemented; SQLite audit"),
        ("NFR-03","Manual closure correction","Implemented"),
    ],columns=["ID","Requirement","Evidence"])
    st.dataframe(coverage,use_container_width=True,hide_index=True)
    st.warning("Mentor-specific holdout, genuine spot counts and mentor approval remain outstanding. Do not present synthetic test results as field validation.")
