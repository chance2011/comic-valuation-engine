import duckdb
import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta

np.random.seed(42)
random.seed(42)

# (Title, Era, Is_1st_App, Census, Base_2020_Price, Annual_Drift, Volatility, Days_To_Sell)
titles = [
    ("Action Comics #1", "Golden", True, 105, 85000, 0.11, 0.14, 45),
    ("Detective Comics #27", "Golden", True, 85, 72000, 0.10, 0.15, 42),
    ("X-Men #1", "Silver", True, 6800, 14500, 0.09, 0.22, 18),
    ("Showcase #22", "Silver", True, 2100, 22000, 0.095, 0.20, 24),
    ("Amazing Spider-Man #33", "Silver", False, 5400, 1100, 0.075, 0.19, 14),
    ("Fantastic Four #48", "Silver", True, 7200, 2400, 0.085, 0.24, 15),
    ("Incredible Hulk #181", "Bronze", True, 14200, 4800, 0.08, 0.28, 10),
    ("Batman #251", "Bronze", False, 8900, 650, 0.07, 0.21, 12),
    ("Amazing Spider-Man #300", "Copper", True, 18500, 650, 0.065, 0.34, 7),
    ("New Mutants #98", "Copper", True, 29000, 450, 0.055, 0.38, 6),
    ("Batman #423", "Copper", False, 11000, 220, 0.06, 0.30, 8),
    ("Detective Comics #880", "Modern", False, 9500, 550, 0.05, 0.36, 9),
    ("Saga #1", "Modern", True, 16000, 180, 0.04, 0.45, 5)
]

raw_grades = [
    ("CGC 9.8 SS", 9.8, True, "CGC", 2.6),
    ("CGC 9.8", 9.8, False, "CGC", 2.1),
    ("CBCS 9.6 SS", 9.6, True, "CBCS", 1.7),
    ("CGC 9.4", 9.4, False, "CGC", 1.3),
    ("9.8", 9.8, False, None, 1.5),
    ("Near Mint/Mint", 9.8, False, None, 1.4),
    ("CGC 8.5", 8.5, False, "CGC", 0.95),
    ("VF/NM 9.0", 9.0, False, None, 0.9),
    ("CGC 6.0", 6.0, False, "CGC", 0.55),
    ("Fine 6.0", 6.0, False, None, 0.45)
]

start_date = datetime(2020, 1, 1)
total_days = (datetime(2026, 11, 30) - start_date).days

rows = []
for i in range(1, 5001):
    title, era, is_first, census, base_price, drift, vol, days_to_sell = random.choice(titles)
    raw_str, num_grade, signed, company, mult = random.choice(raw_grades)

    day_offset = random.randint(0, total_days)
    sale_date = start_date + timedelta(days=day_offset)
    years_elapsed = day_offset / 365.25

    # Simulate 2021-2022 collectibles boom and 2023-2024 pullback
    boom_factor = 1.0 + 0.35 * np.exp(-((years_elapsed - 1.8) ** 2) / 0.45)
    trend_factor = (1 + drift) ** years_elapsed
    noise = np.random.normal(1.0, vol * 0.35)

    sale_price = round(max(25.0, base_price * mult * trend_factor * boom_factor * noise), 2)
    rows.append({
        "sale_id": i,
        "issue_title": title,
        "era": era,
        "sale_date": sale_date.strftime("%Y-%m-%d"),
        "raw_grade_text": raw_str,
        "census_population": census,
        "is_first_appearance": is_first,
        "avg_days_to_sell": days_to_sell,
        "sale_price": sale_price
    })

df = pd.DataFrame(rows)

con = duckdb.connect("comic_models/dev.duckdb")
con.execute("CREATE SCHEMA IF NOT EXISTS bronze;")
con.execute("CREATE OR REPLACE TABLE bronze.raw_comic_sales AS SELECT * FROM df;")
print("Loaded", con.execute("SELECT COUNT(*) FROM bronze.raw_comic_sales").fetchone()[0], "time-series sales (2020-2026) into bronze.raw_comic_sales!")
con.close()