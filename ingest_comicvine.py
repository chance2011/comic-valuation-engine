import os
import requests
import duckdb
import pandas as pd
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

WATCHLIST_QUERIES = [
    ("X-Men #1", "X-Men 1"),
    ("Incredible Hulk #181", "Incredible Hulk 181"),
    ("Fantastic Four #48", "Fantastic Four 48"),
    ("Amazing Spider-Man #300", "Amazing Spider-Man 300"),
    ("Storm #1 (2024)", "Storm 2024"),
    ("Ultimate Black Panther #1", "Ultimate Black Panther 1")
]

def sync_comicvine_to_bronze():
    api_key = os.getenv("COMICVINE_API_KEY")
    if not api_key or "paste_your" in api_key:
        print("Set COMICVINE_API_KEY in .env to pull live Comic Vine JSON metadata.")
        return

    headers = {
        "User-Agent": "ComicAlternativeAssetEngine/1.0 (Python)",
        "Accept": "application/json"
    }
    base_url = "https:" + "//" + "https://gamespot.com"

    records = []
    for label, query in WATCHLIST_QUERIES:
        params = {
            "api_key": api_key,
            "format": "json",
            "resources": "issue",
            "query": query,
            "limit": 1,
            "field_list": "id,name,issue_number,cover_date,volume,image,site_detail_url"
        }
        resp = requests.get(base_url, headers=headers, params=params, timeout=15)
        resp.raise_for_status()
        payload = resp.json()

        if payload.get("status_code") == 1 and payload.get("results"):
            top = payload["results"][0]
            vol_name = top.get("volume", {}).get("name", "")
            img_url = top.get("image", {}).get("medium_url", "")
            records.append({
                "watchlist_label": label,
                "cv_issue_id": top.get("id"),
                "volume_name": vol_name,
                "issue_number": top.get("issue_number"),
                "issue_title": top.get("name") or label,
                "cover_date": top.get("cover_date") or "Unknown",
                "cover_image_url": img_url,
                "cv_url": top.get("site_detail_url"),
                "fetched_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })

    if records:
        cv_df = pd.DataFrame(records)
        con = duckdb.connect("comic_models/dev.duckdb")
        con.execute("CREATE OR REPLACE TABLE bronze.comicvine_metadata AS SELECT * FROM cv_df;")
        con.close()
        print(f"[Comic Vine] Stored {len(cv_df)} enriched issue records in `bronze.comicvine_metadata`:")
        print(cv_df[["watchlist_label", "volume_name", "issue_number", "cover_date"]].to_string(index=False))
    else:
        print("Comic Vine API responded, but returned 0 matching issues.")

if __name__ == "__main__":
    sync_comicvine_to_bronze()
