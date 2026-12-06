import os
import re
import requests
import duckdb
import pandas as pd
from datetime import datetime
from PIL import Image
import numpy as np
from dotenv import load_dotenv

load_dotenv()

def classify_era(cover_date: str) -> str:
    try:
        year = int(str(cover_date)[:4])
        if year <= 1955:
            return "Golden"
        elif year <= 1969:
            return "Silver"
        elif year <= 1984:
            return "Bronze"
        elif year <= 1991:
            return "Copper"
    except Exception:
        pass
    return "Modern"

def extract_cover_text(image_file) -> list:
    from rapidocr_onnxruntime import RapidOCR
    img = Image.open(image_file).convert("RGB")
    img_np = np.array(img)
    engine = RapidOCR()
    result, _ = engine(img_np)
    if not result:
        return []
    return [item[1].strip() for item in result if len(item[1].strip()) >= 1]

def lookup_metron_issue(series_query: str, issue_num: str = "") -> list:
    user = os.getenv("METRON_USER")
    pw = os.getenv("METRON_PASS")
    if not user or not pw or not series_query.strip():
        return []

    url = "https://metron.cloud"
    params = {"series_name": series_query.strip()}
    if issue_num.strip():
        params["number"] = issue_num.strip()
    headers = {"User-Agent": "ComicValuationEngine/1.0", "Accept": "application/json"}

    try:
        resp = requests.get(url, auth=(user, pw), params=params, headers=headers, timeout=12)
        resp.raise_for_status()
        return resp.json().get("results", [])[:5]
    except Exception:
        return []

def append_comic_to_collection(
    issue_title: str,
    era: str,
    purchase_price: float,
    estimated_value: float,
    quantity: int = 1,
    grade_est: str = "Near Mint/Mint"
):
    csv_path = "my_collection.csv"
    df = pd.read_csv(csv_path)
    next_id = int(df["collection_id"].max()) + 1 if "collection_id" in df.columns and not df.empty else len(df) + 1

    new_rows = []
    for i in range(quantity):
        row = {col: None for col in df.columns}
        if "collection_id" in row:
            row["collection_id"] = next_id + i
        if "issue_title" in row:
            row["issue_title"] = issue_title
        if "era" in row:
            row["era"] = era
        if "grade_estimate" in row:
            row["grade_estimate"] = grade_est
        if "purchase_price" in row:
            row["purchase_price"] = round(float(purchase_price), 2)
        if "estimated_value" in row:
            row["estimated_value"] = round(float(estimated_value), 2)
        new_rows.append(row)

    updated_df = pd.concat([df, pd.DataFrame(new_rows)], ignore_index=True)
    updated_df.to_csv(csv_path, index=False)

    con = duckdb.connect("comic_models/dev.duckdb")
    con.execute("CREATE OR REPLACE TABLE bronze.my_personal_collection AS SELECT * FROM updated_df;")
    con.close()
    return len(updated_df)

def append_batch_to_collection(items: list):
    csv_path = "my_collection.csv"
    df = pd.read_csv(csv_path)
    next_id = int(df["collection_id"].max()) + 1 if "collection_id" in df.columns and not df.empty else len(df) + 1

    new_rows = []
    for item in items:
        qty = max(1, int(item.get("Copies", 1)))
        for _ in range(qty):
            row = {col: None for col in df.columns}
            if "collection_id" in row:
                row["collection_id"] = next_id
            if "issue_title" in row:
                row["issue_title"] = str(item.get("Comic Title & Issue", "")).strip()
            if "era" in row:
                row["era"] = item.get("Era", "Modern")
            if "grade_estimate" in row:
                row["grade_estimate"] = item.get("Grade", "Near Mint/Mint")
            if "purchase_price" in row:
                row["purchase_price"] = round(float(item.get("Cost ($)", 0.0)), 2)
            if "estimated_value" in row:
                row["estimated_value"] = round(float(item.get("Value ($)", 0.0)), 2)
            new_rows.append(row)
            next_id += 1

    updated_df = pd.concat([df, pd.DataFrame(new_rows)], ignore_index=True)
    updated_df.to_csv(csv_path, index=False)

    con = duckdb.connect("comic_models/dev.duckdb")
    con.execute("CREATE OR REPLACE TABLE bronze.my_personal_collection AS SELECT * FROM updated_df;")
    con.close()
    return len(updated_df), len(new_rows)
