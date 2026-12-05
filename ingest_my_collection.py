import pandas as pd
import re

# Load your real spreadsheet (drop Comics_Records_May2026.csv into the project folder)
raw = pd.read_csv("Comics_Records_May2026.csv")

# Filter out summary/blank rows where Comic title is missing
raw = raw[raw["Comic"].notna() & raw["Count"].notna()].copy()

def clean_currency(val):
    if pd.isna(val):
        return 0.0
    s = re.sub(r"[^\d.]", "", str(val))
    return float(s) if s else 0.0

def infer_era(row):
    text = f"{row.get('Code/Date', '')} {row.get('Remarks', '')} {row.get('Comic', '')}".upper()
    # Check explicit 4-digit years (1980-2026)
    yr_match = re.search(r"\b(19[3-9]\d|20[0-2]\d)\b", text)
    if yr_match:
        yr = int(yr_match.group(1))
        if yr <= 1955: return "Golden"
        elif yr <= 1969: return "Silver"
        elif yr <= 1983: return "Bronze"
        elif yr <= 1991: return "Copper"
        else: return "Modern"
    # Check 2-digit 90s cover dates like JUN91, MAY94, SEP97
    yr90_match = re.search(r"(JAN|FEB|MAR|APR|MAY|JUN|JUNE|JUL|JULY|AUG|SEP|SEPT|OCT|NOV|DEC)[-\s]?(8[4-9]|9[0-9])\b", text)
    if yr90_match:
        yr2 = int(yr90_match.group(2))
        return "Copper" if yr2 <= 91 else "Modern"
    return "Modern"

def extract_paid_price(row):
    remarks = str(row.get("Remarks", ""))
    paid_match = re.search(r"(?:Paid|Price)\s*\$?(\d+\.?\d*)", remarks, re.IGNORECASE)
    if paid_match:
        return float(paid_match.group(1))
    cover = clean_currency(row.get("Cover Price", 0))
    return cover if cover > 0 else 1.00

rows = []
for _, r in raw.iterrows():
    title = str(r["Comic"]).strip()
    issue = str(r["Volume/Issue"]).strip() if pd.notna(r["Volume/Issue"]) else ""
    full_title = f"{title} #{issue}" if issue and issue != "nan" else title
    qty = int(float(r["Count"])) if pd.notna(r["Quantity"]) is False else int(float(r["Quantity"]))
    
    # Expand multi-copy rows or keep unit economics clean
    unit_cost = extract_paid_price(r)
    unit_val = clean_currency(r.get("Value", 0)) / max(1, qty)
    remarks = str(r.get("Remarks", ""))
    
    for _ in range(max(1, qty)):
        rows.append({
            "issue_title": full_title,
            "era": infer_era(r),
            "grading_company": "CGC" if "CGC" in remarks.upper() else ("CBCS" if "CBCS" in remarks.upper() else "Raw"),
            "grade_numeric": 9.4,  # Default raw NM/VF+ baseline
            "is_signed": "SIGNED" in remarks.upper() or "SS" in remarks.upper(),
            "purchase_price": round(unit_cost, 2),
            "estimated_value": round(unit_val, 2),
            "purchase_date": "2024-01-01"
        })

clean_df = pd.DataFrame(rows)
clean_df.to_csv("my_collection.csv", index=False)

print(f"Successfully standardized {len(clean_df)} physical comic copies into my_collection.csv!")
print("\n=== ERA BREAKDOWN OF YOUR REAL COLLECTION ===")
print(clean_df.groupby("era").agg(
    copies=("issue_title", "count"),
    total_cost=("purchase_price", "sum"),
    total_est_value=("estimated_value", "sum")
).round(2))
