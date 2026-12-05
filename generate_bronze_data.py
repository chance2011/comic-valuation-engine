import duckdb
import pandas as pd
import numpy as np
import random

np.random.seed(42)
random.seed(42)

titles = [
    ("Action Comics #1", "Golden", True, 105, 85000),
    ("Detective Comics #27", "Golden", True, 85, 72000),
    ("Captain America Comics #1", "Golden", True, 210, 38000),
    ("All-Star Comics #8", "Golden", True, 190, 29000),
    ("X-Men #1", "Silver", True, 6800, 14500),
    ("Showcase #22", "Silver", True, 2100, 22000),
    ("Amazing Spider-Man #33", "Silver", False, 5400, 1100),
    ("Fantastic Four #48", "Silver", True, 7200, 2400),
    ("Incredible Hulk #181", "Bronze", True, 14200, 4800),
    ("Batman #251", "Bronze", False, 8900, 650),
    ("Green Lantern #76", "Bronze", False, 6500, 720),
    ("Amazing Spider-Man #300", "Copper", True, 18500, 650),
    ("Batman #423", "Copper", False, 11000, 220),
    ("New Mutants #98", "Copper", True, 29000, 450),
    ("Detective Comics #880", "Modern", False, 9500, 550),
    ("Saga #1", "Modern", True, 16000, 180)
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

rows = []
for i in range(1, 3001):
    title, era, is_first, census, base_price = random.choice(titles)
    raw_str, num_grade, signed, company, mult = random.choice(raw_grades)
    noise = np.random.normal(1.0, 0.12)
    sale_price = round(max(25.0, base_price * mult * noise), 2)
    rows.append({
        "sale_id": i,
        "issue_title": title,
        "era": era,
        "raw_grade_text": raw_str,
        "census_population": census,
        "is_first_appearance": is_first,
        "sale_price": sale_price
    })

df = pd.DataFrame(rows)

con = duckdb.connect("comic_models/dev.duckdb")
con.execute("CREATE SCHEMA IF NOT EXISTS bronze;")
con.execute("CREATE OR REPLACE TABLE bronze.raw_comic_sales AS SELECT * FROM df;")
print("Loaded", con.execute("SELECT COUNT(*) FROM bronze.raw_comic_sales").fetchone()[0], "sales across Golden, Silver, Bronze, Copper & Modern eras!")
con.close()
