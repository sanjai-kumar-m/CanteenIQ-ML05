from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

def create_eda(df, output_dir):
    out=Path(output_dir)
    out.mkdir(parents=True,exist_ok=True)
    d=df.copy()
    d["service_date"]=pd.to_datetime(d.service_date)

    daily=d.groupby("service_date",as_index=False).units_sold.sum()
    fig,ax=plt.subplots(figsize=(11,4))
    ax.plot(daily.service_date,daily.units_sold,linewidth=1.8)
    ax.set(title="Synthetic total units sold by service date",xlabel="Date",ylabel="Units sold")
    fig.tight_layout()
    fig.savefig(out/"eda_daily_sales.png",dpi=150)
    plt.close(fig)

    item=d.groupby("item_id",as_index=False).units_sold.mean().sort_values("units_sold")
    fig,ax=plt.subplots(figsize=(10,6))
    ax.barh(item.item_id,item.units_sold)
    ax.set(title="Average synthetic sales by item",xlabel="Average units sold",ylabel="Item")
    fig.tight_layout()
    fig.savefig(out/"eda_item_demand.png",dpi=150)
    plt.close(fig)

    weekday=d.groupby("day_type",as_index=False).units_sold.mean()
    fig,ax=plt.subplots(figsize=(7,4))
    ax.bar(weekday.day_type,weekday.units_sold)
    ax.set(title="Synthetic sales by day type",xlabel="Day type",ylabel="Average units sold")
    fig.tight_layout()
    fig.savefig(out/"eda_day_type.png",dpi=150)
    plt.close(fig)
    return [out/"eda_daily_sales.png",out/"eda_item_demand.png",out/"eda_day_type.png"]
