import duckdb
import pandas as pd
import numpy as np
from scipy.optimize import minimize

con = duckdb.connect("comic_models/dev.duckdb")

# 1. Load risk metrics and quarterly return series by Era
sales_df = con.execute("""
    SELECT 
        era,
        CAST(sale_date AS DATE) AS sale_date,
        avg_days_to_sell,
        sale_price
    FROM bronze.raw_comic_sales
""").df()

sales_df["sale_date"] = pd.to_datetime(sales_df["sale_date"])
sales_df["year_quarter"] = sales_df["sale_date"].dt.to_period("Q")

# Build quarterly return matrix across the 5 comic eras
era_q_prices = (
    sales_df.groupby(["year_quarter", "era"])["sale_price"]
    .median()
    .unstack("era")
    .sort_index()
)

era_q_returns = era_q_prices.pct_change().dropna()
eras = list(era_q_returns.columns)

# Annualized expected returns and covariance matrix
ann_returns = era_q_returns.mean() * 4
cov_matrix = era_q_returns.cov() * 4

# Average liquidity & fee drag assumptions by Era
era_summary = sales_df.groupby("era").agg(
    median_price=("sale_price", "median"),
    avg_days_to_sell=("avg_days_to_sell", "mean")
).loc[eras]

def estimate_fee_drag(median_price):
    # Tiered auction seller fee + $45 grading/shipping cost
    if median_price >= 10000:
        commission = 0.10
    elif median_price >= 1000:
        commission = 0.15
    else:
        commission = 0.20
    fixed_cost_pct = 45.0 / median_price
    return commission + fixed_cost_pct

era_summary["roundtrip_fee_drag"] = era_summary["median_price"].apply(estimate_fee_drag)

# Net annualized return after amortizing round-trip transaction fees over a 3-year holding horizon
holding_years = 3.0
net_ann_returns = ann_returns - (era_summary["roundtrip_fee_drag"] / holding_years)

# 2. Modern Portfolio Theory: Maximize Net Sharpe Ratio via scipy.optimize
rf = 0.04
num_assets = len(eras)

def neg_sharpe(weights):
    port_ret = np.dot(weights, net_ann_returns)
    port_vol = np.sqrt(np.dot(weights.T, np.dot(cov_matrix, weights)))
    return -(port_ret - rf) / port_vol

constraints = ({"type": "eq", "fun": lambda w: np.sum(w) - 1.0})
# Cap max single-era allocation at 50% and min at 5% for realistic diversification
bounds = tuple((0.05, 0.50) for _ in range(num_assets))
init_weights = np.array([1.0 / num_assets] * num_assets)

opt_result = minimize(neg_sharpe, init_weights, method="SLSQP", bounds=bounds, constraints=constraints)
opt_weights = opt_result.x

opt_ret = np.dot(opt_weights, net_ann_returns)
opt_vol = np.sqrt(np.dot(opt_weights.T, np.dot(cov_matrix, opt_weights)))
opt_sharpe = (opt_ret - rf) / opt_vol

# 3. Compare Optimal $25,000 Model Portfolio vs. Personal Collection (my_collection.csv)
benchmark_capital = 25000.0
allocation_df = pd.DataFrame({
    "era": eras,
    "gross_ann_return": ann_returns.values.round(4),
    "fee_drag_3yr_total": era_summary["roundtrip_fee_drag"].values.round(4),
    "net_ann_return": net_ann_returns.values.round(4),
    "avg_days_to_sell": era_summary["avg_days_to_sell"].values.round(1),
    "optimal_weight": opt_weights.round(4),
    "optimal_dollars_25k": (opt_weights * benchmark_capital).round(2)
})

# Evaluate personal collection
my_col = pd.read_csv("my_collection.csv")
my_col["fee_drag_pct"] = my_col["purchase_price"].apply(estimate_fee_drag)
my_col["net_breakeven_price"] = (my_col["purchase_price"] / (1 - my_col["fee_drag_pct"])).round(2)

# Save optimal portfolio weights to Gold layer
con.execute("CREATE OR REPLACE TABLE main_gold.optimal_portfolio_allocation AS SELECT * FROM allocation_df;")
con.close()

print("\n=== EFFICIENT FRONTIER: OPTIMAL $25,000 COMIC PORTFOLIO (NET OF FEES) ===")
print(allocation_df.to_string(index=False))
print(f"\nPortfolio Expected Net Return: {opt_ret:.2%} | Volatility: {opt_vol:.2%} | Net Sharpe Ratio: {opt_sharpe:.3f}")

print("\n=== MY PERSONAL COLLECTION: FEE DRAG & BREAKEVEN ANALYSIS ===")
print(my_col[["issue_title", "era", "grade_numeric", "purchase_price", "fee_drag_pct", "net_breakeven_price"]].to_string(index=False))
