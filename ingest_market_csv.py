import os
import duckdb
import pandas as pd
from datetime import datetime

def ingest_market_snapshot(csv_path="live_market_comps.csv"):
    if not os.path.exists(csv_path):
        # Create a sample real-world market snapshot template if none dropped yet
        sample = pd.DataFrame([
            {"issue_title": "X-Men #1", "era": "Silver", "raw_grade_text": "CGC 8.5", "census_population": 6800, "is_first_appearance": True, "avg_days_to_sell": 18, "sale_price": 18500.00},
            {"issue_title": "Incredible Hulk #181", "era": "Bronze", "raw_grade_text": "CGC 9.4", "census_population": 14200, "is_first_appearance": True, "avg_days_to_sell": 10, "sale_price": 7850.00},
            {"issue_title": "Fantastic Four #48", "era": "Silver", "raw_grade_text": "CGC 9.0", "census_population": 7200, "is_first_appearance": True, "avg_days_to_sell": 15, "sale_price": 6200.00},
            {"issue_title": "Amazing Spider-Man #300", "era": "Copper", "raw_grade_text": "CGC 9.8", "census_population": 18500, "is_first_appearance": True, "avg_days_to_sell": 7, "sale_price": 1650.00}
        ])
        sample.to_csv(csv_path, index=False)

    df = pd.read_csv(csv_path)
    con = duckdb.connect("comic_models/dev.duckdb")
    next_id = con.execute("SELECT COALESCE(MAX(sale_id), 0) + 1 FROM bronze.raw_comic_sales").fetchone()[0]

    df["sale_id"] = range(next_id, next_id + len(df))
    df["sale_date"] = datetime.now().strftime("%Y-%m-%d")

    cols = ["sale_id", "issue_title", "era", "sale_date", "raw_grade_text", "census_population", "is_first_appearance", "avg_days_to_sell", "sale_price"]
    con.execute("INSERT INTO bronze.raw_comic_sales SELECT * FROM df[cols];")
    print(f"Ingested {len(df)} market comps into bronze.raw_comic_sales!")
    print(df[["sale_date", "issue_title", "raw_grade_text", "sale_price"]].to_string(index=False))
    con.close()

if __name__ == "__main__":
    ingest_market_snapshot()
