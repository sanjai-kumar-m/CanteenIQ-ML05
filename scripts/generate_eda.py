
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
import pandas as pd
from canteeniq.data import make_synthetic_data
from canteeniq.reporting import create_eda
p=ROOT/"data/processed/synthetic_demo_data.csv"
df=pd.read_csv(p) if p.exists() else make_synthetic_data()
if not p.exists():
    p.parent.mkdir(parents=True,exist_ok=True); df.to_csv(p,index=False)
for fig in create_eda(df,ROOT/"reports/figures"):
    print(fig)
