import duckdb
import pandas as pd
import numpy as np

con = duckdb.connect("comic_models/dev.duckdb")

# 1. Define major media catalyst announcements (Treatment Group) vs. Control Group
catalysts = pd.DataFrame([
    {"issue_title": "Fantastic Four #48", "catalyst_event": "MCU Silver Surfer Casting & Teaser", "announcement_date": "2024-02-14", "release_date": "2025-07-25"},
    {"issue_title": "Incredible Hulk #181", "catalyst_event": "Deadpool & Wolverine Trailer Drop", "announcement_date": "2024-02-11", "release_date": "2024-07-26"},
    {"issue_title": "X-Men #1", "catalyst_event": "MCU X-Men Reboot Writer & Slate News", "announcement_date": "2024-05-20", "release_date": "2026-05-01"}
])

con.execute("CREATE OR REPLACE TABLE bronze.media_catalysts AS SELECT * FROM catalysts;")

# 2. Apply realistic pre-release hype surge and post-release decay to Treatment titles
sales_df = con.execute("SELECT * FROM bronze.raw_comic_sales").df()
sales_df["sale_dt"] = pd.to_datetime(sales_df["sale_date"])

np.random.seed(101)

def apply_catalyst_effect(row):
    match = catalysts[catalysts["issue_title"] == row["issue_title"]]
    if match.empty:
        return row["sale_price"]
    
    ann_dt = pd.to_datetime(match.iloc[0]["announcement_date"])
    rel_dt = pd.to_datetime(match.iloc[0]["release_date"])
    sale_dt = row["sale_dt"]
    
    if sale_dt < ann_dt:
        return row["sale_price"]
    elif ann_dt <= sale_dt <= rel_dt:
        total_window = max(1, (rel_dt - ann_dt).days)
        progress = (sale_dt - ann_dt).days / total_window
        hype_lift = 1.0 + (0.38 * np.sin(progress * np.pi * 0.85))
        return round(row["sale_price"] * hype_lift, 2)
    else:
        days_post = (sale_dt - rel_dt).days
        decay = 0.08 + 0.22 * np.exp(-days_post / 120.0)
        return round(row["sale_price"] * (1.0 + decay), 2)

sales_df["sale_price"] = sales_df.apply(apply_catalyst_effect, axis=1)
sales_df = sales_df.drop(columns=["sale_dt"])

con.execute("CREATE OR REPLACE TABLE bronze.raw_comic_sales AS SELECT * FROM sales_df;")
print("Applied media catalyst treatment effects and saved bronze.media_catalysts!")
con.close()
