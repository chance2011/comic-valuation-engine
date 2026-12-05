import os
import requests
import duckdb
import pandas as pd
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

def sync_metron_to_bronze():
    user = os.getenv("METRON_USER")
    pw = os.getenv("METRON_PASS")
    if not user or not pw:
        print("Missing METRON_USER or METRON_PASS in .env")
        return

    url = "https://metron.cloud/api/issue/"
    params = {"series_name": "uncanny x-men", "number": "1"}
    headers = {"User-Agent": "ComicValuationEngine/1.0", "Accept": "application/json"}

    resp = requests.get(url, auth=(user, pw), params=params, headers=headers, timeout=15)
    resp.raise_for_status()
    results = resp.json().get("results", [])

    if results:
        records = [{
            "metron_id": r.get("id"),
            "issue_name": r.get("issue"),
            "cover_date": r.get("cover_date"),
            "fetched_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        } for r in results]

        df = pd.DataFrame(records)
        con = duckdb.connect("comic_models/dev.duckdb")
        con.execute("CREATE OR REPLACE TABLE bronze.metron_issue_metadata AS SELECT * FROM df;")
        count = con.execute("SELECT COUNT(*) FROM bronze.metron_issue_metadata").fetchone()[0]
        con.close()
        print(f"Verified! Stored {count} live Metron records in DuckDB table `bronze.metron_issue_metadata`.")

if __name__ == "__main__":
    sync_metron_to_bronze()