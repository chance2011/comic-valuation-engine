import duckdb
import pandas as pd
import numpy as np
import statsmodels.formula.api as smf

con = duckdb.connect("comic_models/dev.duckdb")

sales_df = con.execute("SELECT * FROM bronze.raw_comic_sales").df()
catalysts_df = con.execute("SELECT * FROM bronze.media_catalysts").df()

sales_df["grade_numeric"] = sales_df["raw_grade_text"].str.extract(r"(\d+\.\d+)").astype(float).fillna(9.0)
sales_df["sale_dt"] = pd.to_datetime(sales_df["sale_date"])
sales_df["log_price"] = np.log(sales_df["sale_price"])

# Compare Treatment vs. Control keys within Silver & Bronze eras
study_df = sales_df[sales_df["era"].isin(["Silver", "Bronze"])].copy()

treated_titles = set(catalysts_df["issue_title"])
study_df["is_treated"] = study_df["issue_title"].isin(treated_titles).astype(int)

shock_date = pd.to_datetime("2024-02-14")
study_df["post_catalyst"] = (study_df["sale_dt"] >= shock_date).astype(int)

# Difference-in-Differences OLS Regression with robust standard errors
model = smf.ols(
    "log_price ~ is_treated * post_catalyst + grade_numeric + C(issue_title)",
    data=study_df
).fit(cov_type="HC1")

did_coef = model.params["is_treated:post_catalyst"]
did_pval = model.pvalues["is_treated:post_catalyst"]
causal_pct_lift = (np.exp(did_coef) - 1.0) * 100

summary_df = pd.DataFrame([{
    "treatment_group": "Silver/Bronze Media Catalyst Keys (FF #48, Hulk #181, X-Men #1)",
    "control_group": "Non-Catalyst Silver/Bronze Keys (ASM #33, Showcase #22, Batman #251)",
    "did_log_coefficient": round(did_coef, 4),
    "causal_price_lift_pct": round(causal_pct_lift, 2),
    "p_value": round(did_pval, 6),
    "statistically_significant": bool(did_pval < 0.05),
    "recommended_action": "SELL INTO PRE-RELEASE HYPE (T-45 to T-15 Days)" if causal_pct_lift > 15 else "HOLD"
}])

con.execute("CREATE OR REPLACE TABLE main_gold.catalyst_causal_summary AS SELECT * FROM summary_df;")
con.close()

print("\n=== DIFFERENCE-IN-DIFFERENCES CAUSAL INFERENCE RESULTS ===")
print(summary_df.T.to_string(header=False))
