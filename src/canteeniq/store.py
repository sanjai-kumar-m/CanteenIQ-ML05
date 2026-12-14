import sqlite3
from pathlib import Path
import pandas as pd

def db_path():
    return Path(__file__).resolve().parents[2] / "canteeniq.sqlite"

def init_db():
    with sqlite3.connect(db_path()) as con:
        con.execute("""CREATE TABLE IF NOT EXISTS manager_actions(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            item_id TEXT NOT NULL,
            forecast_date TEXT,
            recommended_quantity INTEGER NOT NULL,
            manager_quantity INTEGER NOT NULL,
            action TEXT NOT NULL CHECK(action IN ('confirmed','overridden','cancelled')),
            reason TEXT NOT NULL
        )""")

def save_action(item_id,forecast_date,recommended_quantity,manager_quantity,action,reason):
    init_db()
    with sqlite3.connect(db_path()) as con:
        con.execute("""INSERT INTO manager_actions(item_id,forecast_date,recommended_quantity,manager_quantity,action,reason)
        VALUES(?,?,?,?,?,?)""",(item_id,forecast_date,int(recommended_quantity),int(manager_quantity),action,reason))

def get_actions():
    init_db()
    with sqlite3.connect(db_path()) as con:
        return pd.read_sql_query("SELECT * FROM manager_actions ORDER BY id DESC",con)
