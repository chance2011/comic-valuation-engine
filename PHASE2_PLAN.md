# Phase 2: Collection Risk & Liquidity Optimization

## Execution Roadmap
- **Step 0: Time-Series & Personal Collection Setup**
  - Add `sale_date` history (2020–2026 boom & correction) and `avg_days_to_sell` to `bronze.raw_comic_sales`.
  - Create `my_collection.csv` template for personal holdings.
- **Step 0.5: dbt Refresh**
  - Update Silver/Gold dbt SQL models to pass through `sale_date` and `avg_days_to_sell`, then run `dbt run` and `dbt test`.
- **Step 1: Asset-Level Risk Metrics**
  - Compute Annualized Return (CAGR), Annualized Volatility (σ), Peak-to-Trough Maximum Drawdown, and Sharpe Ratio into `main_gold.asset_risk_metrics`.
- **Step 2: Fee Drag & Efficient Frontier (`scipy.optimize`)**
  - Model Net Realizable Value after auction seller fees (10–20%), grading costs, and days-to-sell liquidity friction.
  - Optimize for Maximum Sharpe Ratio across eras for both the $25,000 benchmark portfolio and `my_collection.csv`.
- **S: Interactive Streamlit App (`app.py`)**
  - Build multi-tab dashboard: Hedonic Pricer (SHAP), Portfolio Risk & Efficient Frontier, and My Collection Tracker.
