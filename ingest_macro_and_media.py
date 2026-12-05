import os
import requests
import duckdb
import pandas as pd
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

def fetch_fred_treasury_rate(con):
    today_str = datetime.now().strftime("%Y-%m-%d")
    rf_rate = 0.0425
    obs_date = today_str
    source_status = "Fallback Baseline"

    try:
        # Public FRED CSV endpoint — 100% free, zero API key or signup required
        url = "https://stlouisfed.org"
        df_fred = pd.read_csv(url)
        df_fred.columns = ["observation_date", "value"]
        df_fred = df_fred[df_fred["value"] != "."].dropna()
        if not df_fred.empty:
            latest = df_fred.iloc[-1]
            rf_rate = float(latest["value"]) / 100.0
            obs_date = str(latest["observation_date"])
            source_status = "Live FRED Public Feed (DTB3)"
    except Exception as e:
        print(f"[FRED] Network note ({e}), using fallback baseline.")

    macro_df = pd.DataFrame([{
        "series_id":DTB3",
        "observation_date": obs_date,
        "risk_free_rate": round(rf_rate, 6),
        "source": source_status,
        "fetched_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }])
    con.execute("CREATE OR REPLACE TABLE bronze.macro_risk_free_rate AS SELECT * FROM macro_df;")
    print(f"[FRED] Risk-Free Rate (3M T-Bill): {rf_rate:.2%} (Date: {obs_date} | {source_status})")

def fetch_tmdb_catalysts(con):
    tmdb_token = os.getenv("TMDB_BEARER_TOKEN")
    watchlist_movies = [
        ("The Fantastic Four: First Steps", "Fantastic Four #48"),
        ("Deadpool & Wolverine", "Incredible Hulk #181"),
        ("Avengers: Doomsday", "X-Men #1"),
        ("Spider-Man: Brand New Day", "Amazing Spider-Man #300")
    ]

    records = []
    if tmdb_token and "paste_your" not in tmdb_token:
        headers = {"Authorization": f"Bearer {tmdb_token}", "accept": "application/json"}
        url = "https://themoviedb.org"
        for movie_query, key_issue in watchlist_movies:
            resp = requests.get(url, headers=headers, params={"query": movie_query, "language": "en-US"}, timeout=15)
            resp.raise_for_status()
            results = resp.json().get("results", [])
            if results:
                top = results[0]
                records.append({
                    "tmdb_id": top.get("id"),
                    "movie_title": top.get("title"),
                    "linked_key_issue": key_issue,
                    "release_date": top.get("release_date") or "TBD",
                    "popularity_score": round(float(top.get("popularity", 0)), 2),
                    "source": "Live TMDB Free Developer API"
                })
    else:
        records = [
            {"tmdb_id": 617126, "movie_title": "The Fantastic Four: First Steps", "linked_key_issue": "Fantastic Four #48", "release_date": "2025-07-25", "popularity_score": 145.0, "source": "Curated Baseline"},
            {"tmdb_id": 533535, "movie_title": "Deadpool & Wolverine", "linked_key_issue": "Incredible Hulk #181", "release_date": "2024-07-26", "popularity_score": 210.5, "source": "Curated Baseline"},
            {"tmdb_id": 1003596, "movie_title": "Avengers: Doomsday", "linked_key_issue": "X-Men #1", "release_date": "2026-12-18", "popularity_score": 180.2, "source": "Curated Baseline"}
        ]

    tmdb_df = pd.DataFrame(records)
    con.execute("CREATE OR REPLACE TABLE bronze.tmdb_upcoming_catalysts AS SELECT * FROM tmdb_df;")
    print(f"[TMDB] Loaded {len(tmdb_df)} media catalyst titles into `bronze.tmdb_upcoming_catalysts`:")
    print(tmdb_df[["movie_title", "linked_key_issue", "release_date", "source"]].to_string(index=False))

if __name__ == "__main__":
    con = duckdb.connect("comic_models/dev.duckdb")
    fetch_fred_treasury_rate(con)
    fetch_tmdb_catalysts(con)
    con.close()
