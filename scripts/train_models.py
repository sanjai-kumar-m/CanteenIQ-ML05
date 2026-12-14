
from pathlib import Path
import sys
import joblib
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
import pandas as pd
from canteeniq.data import make_synthetic_data
from canteeniq.forecast import prepare_item_frame, FEATURES, _new_model, evaluate_all_items

def main():
    data_path=ROOT/"data/processed/synthetic_demo_data.csv"
    if data_path.exists():
        df=pd.read_csv(data_path)
    else:
        df=make_synthetic_data()
        data_path.parent.mkdir(parents=True,exist_ok=True)
        df.to_csv(data_path,index=False)
    model_dir=ROOT/"models"
    model_dir.mkdir(exist_ok=True)
    saved=0
    for item in sorted(df.item_id.unique()):
        train=prepare_item_frame(df,item)
        if len(train)<18:
            continue
        model=_new_model()
        model.fit(train[FEATURES],train.units_sold)
        joblib.dump({"model":model,"features":FEATURES,"item_id":item,
                     "data_origin":"SYNTHETIC","training_rows":len(train)},
                    model_dir/f"{item}.joblib")
        saved+=1
    metrics=evaluate_all_items(df)
    (ROOT/"reports").mkdir(exist_ok=True)
    metrics.to_csv(ROOT/"reports/model_evaluation_synthetic.csv",index=False)
    print(f"Saved {saved} synthetic-demo item models.")
    print("WARNING: These artifacts are trained on synthetic data; replace with approved data before operational use.")
    print(metrics.to_string(index=False))
if __name__=="__main__":
    main()
