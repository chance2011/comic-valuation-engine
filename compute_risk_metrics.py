import duckdb
import pandas as pd
import numpy as np

con = duckdb.connect("comic_models/dev.duckdb")

# Pull time-series sales from Bronze
df = con.execute("""
    SELECT 
        issue_title,
        era,
        CAST(sale_date AS DATE) AS sale_date,
        avg_days_to_sell,
        sale_price
    FROM bronze.raw_comic_sales
    ORDER BY issue_title, sale_date
""").df()

df["sale_date"] = pd.to_datetime(df["sale_date"])
df["year_quarter"] = df["sale_date"].dt.to_period("Q")

risk_records = []

# Aggregate quarterly median prices per title to smooth auction outliers
for (title, era), group in df.groupby(["issue_title", "era"]):
    q_prices = (
        group.groupby("year_quarter")["sale_price"]
        .median()
        .sort_index()
    )
    
    if len(q_prices) < 4:
        continue

    # Quarterly returns
    q_returns = q_prices.pct_change().dropna()
    
    # Annualized Return (CAGR across quarters)
    n_years = len(q_prices) / 4.0
    cagr = (q_prices.iloc[-1] / q_prices.iloc[0]) ** (1.0 / n_years) - 1.0
    
    # Annualized Volatility (quarterly std * sqrt(4))
    ann_vol = q_returns.std() * np.sqrt(4)
    
    # Peak-to-Trough Maximum Drawdown
    rolling_peak = q_prices.cummax()
    drawdowns = (q_prices - rolling_peak) / rolling_peak
    max_drawdown = drawdowns.min()
    
    # Sharpe Ratio (assuming 4.0% risk-free Treasury rate)
    rf = 0.04
    sharpe = (cagr - rf) / ann_vol if ann_vol > 0 else 0.0

    risk_records.append({
        "issue_title": title,
        "era": era,
        "latest_median_price": round(q_prices.iloc[-1], 2),
        "annualized_return": round(cagr, 4),
        "annualized_volatility": round(ann_vol, 4),
        "max_drawdown": round(max_drawdown, 4),
        "sharpe_ratio": round(sharpe, 3),
        "avg_days_to_sell": int(group["avg_days_to_sell"].mean()),
        "sample_sales_count": len(group)
    })

risk_df = pd.DataFrame(risk_records).sort_values("sharpe_ratio", ascending=False)

# Persist to Gold layer in DuckDB
con.execute("CREATE SCHEMA IF NOT EXISTS main_gold;")
con.execute("CREATE OR REPLACE TABLE main_gold.asset_risk_metrics AS SELECT * FROM risk_df;")

print("\n=== GOLD LAYER: ASSET RISK & LIQUIDITY METRICS ===")
print(risk_df.to_string(index=False))
con.close()