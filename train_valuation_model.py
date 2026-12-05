import duckdb
import pandas as pd
import numpy as np
import shap
from sklearn.model_selection import train_test_split
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, r2_score

# 1. Load clean Gold data from DuckDB
con = duckdb.connect("comic_models/dev.duckdb")
df = con.execute("SELECT * FROM main_gold.fact_comic_valuations").df()
con.close()

# 2. Prepare features for modeling
categorical_cols = ["era", "grading_company"]
df_encoded = pd.get_dummies(df, columns=categorical_cols, drop_first=False)

feature_cols = [
    c for c in df_encoded.columns
    if c not in ["sale_id", "issue_title", "sale_price"]
]

X = df_encoded[feature_cols].astype(float)
y = df_encoded["sale_price"].astype(float)

X_train, X_test, y_train, y_test, idx_train, idx_test = train_test_split(
    X, y, df.index, test_size=0.2, random_state=42
)

# 3. Train the Hedonic Valuation Model
model = HistGradientBoostingRegressor(max_depth=6, random_state=42)
model.fit(X_train, y_train)

preds = model.predict(X_test)
mae = mean_absolute_error(y_test, preds)
r2 = r2_score(y_test, preds)

print(f"\n=== Model Performance on Test Set ===")
print(f"R² Score: {r2:.3f} | Mean Absolute Error: ${mae:,.2f}\n")

# 4. Compute SHAP Explanations
explainer = shap.TreeExplainer(model)
shap_values = explainer(X_test)

# 5. Idetify Top Undervalued Comics & Print Plain-English Breakdowns
results = df.loc[idx_test].copy()
results["fair_value"] = preds
results["discount_pct"] = ((results["fair_value"] - results["sale_price"]) / results["fair_value"]) * 100
results["shap_idx"] = range(len(results))

undervalued = results.sort_values(by="discount_pct", ascending=False).head(3)

print("=== Top 3 Undervalued Comics & Plain-English Valuations ===")
for _, row in undervalued.iterrows():
    i = int(row["shap_idx"])
    base_val = shap_values.base_values[i]
    contribs = dict(zip(feature_cols, shap_values.values[i]))

    # Group one-hot features back into clean human labels
    era_impact = sum(v for k, v in contribs.items() if k.startswith("era_"))
    grader_impact = sum(v for k, v in contribs.items() if k.startswith("grading_company_"))
    grade_impact = contribs.get("grade_numeric", 0.0)
    signed_impact = contribs.get("is_signed", 0.0)
    scarcity_impact = contribs.get("census_population", 0.0) + contribs.get("scarcity_index", 0.0)
    first_app_impact = contribs.get("is_first_appearance", 0.0)

    print(f"\nComic: {row['issue_title']} ({row['grading_company']} {row['grade_numeric']}{' SS' if row['is_signed'] else ''})")
    print(f"Listed/Sale Price: ${row['sale_price']:,.2f} | Model Fair Value: ${row['fair_value']:,.2f} ({row['discount_pct']:.1f}% Undervalued)")
    print(
        f"Breakdown: Base Market Avg: ${base_val:,.0f} "
        f"| Era ({row['era']}): {era_impact:+,.0f} "
        f"| Grade ({row['grade_numeric']}): {grade_impact:+,.0f} "
        f"| Grader ({row['grading_company']}): {grader_impact:+,.0f} "
        f"| Signed: {signed_impact:+,.0f} "
        f"| Scarcity/Census: {scarcity_impact:+,.0f} "
        f"| 1st App: {first_app_impact:+,.0f}"
    )
