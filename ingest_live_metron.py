import os
import requests
from dotenv import load_dotenv

load_dotenv()

def fetch_live_comic_metadata():
    user = os.getenv("METRON_USER")
    pw = os.getenv("METRON_PASS")
    if not user or "your_metron" in user:
        print("Set METRON_USER and METRON_PASS in .env to pull live Metron API JSON.")
        return

    url = "https://metron.cloud/api/issue/"
    params = {"series_name": "uncanny x-men", "number": "1"}
    headers = {
        "User-Agent": "ComicValuationEngine/1.0 (Python Requests)",
        "Accept": "application/json"
    }

    resp = requests.get(url, auth=(user, pw), params=params, headers=headers, timeout=15)
    print(f"HTTP Status: {resp.status_code}")

    if resp.status_code == 200 and resp.text.strip():
        data = resp.json()
        print(f"Live Metron API Connected! Found {data.get('count', 0)} matching issues:")
        for item in data.get("results", [])[:5]:
            print(f" - {item.get('issue')} | Cover Date: {item.get('cover_date')}")
    elif resp.status_code in (401, 403):
        print("Authentication rejected (401/403): Check your Metron email inbox to verify your account, or verify METRON_USER/METRON_PASS in .env.")
    else:
        print(f"Unexpected response ({resp.status_code}): {resp.text[:200]}")

if __name__ == "__main__":
    fetch_live_comic_metadata()