import streamlit as st
import duckdb
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from sklearn.ensemble import RandomForestRegressor

st.set_page_config(page_title="Comic Alternative Asset Engine", layout="wide")

DB_PATH = "comic_models/dev.duckdb"

# Each query gets its own connection. A shared DuckDB connection is not safe
# across Streamlit reruns and raises "connection is busy with another call".
@st.cache_data
def load_query(query: str):
    con = duckdb.connect(DB_PATH, read_only=True)
    try:
        return con.execute(query).df()
    finally:
        con.close()

sales_df = load_query("SELECT * FROM bronze.raw_comic_sales")
risk_df = load_query("SELECT * FROM main_gold.asset_risk_metrics")
alloc_df = load_query("SELECT * FROM main_gold.optimal_portfolio_allocation")
my_col_df = pd.read_csv("my_collection.csv")

# Parse grade features for live Hedonic Pricer
def parse_grade_features(df):
    out = df.copy()
    out["grade_numeric"] = out["raw_grade_text"].str.extract(r"(\d+\.\d+)").astype(float).fillna(9.0)
    out["is_signed"] = out["raw_grade_text"].str.contains("SS", na=False).astype(int)
    out["is_graded"] = out["raw_grade_text"].str.contains("CGC|CBCS", na=False).astype(int)
    return out

model_df = parse_grade_features(sales_df)
features = ["era", "grade_numeric", "is_signed", "is_graded", "census_population", "is_first_appearance"]
X = pd.get_dummies(model_df[features], drop_first=False)
y = model_df["sale_price"]

@st.cache_resource
def train_pricer(X_data, y_data):
    rf = RandomForestRegressor(n_estimators=100, random_state=42)
    rf.fit(X_data, y_data)
    return rf

pricer_model = train_pricer(X, y)

# Header
st.title("Comic Book Alternative Asset Valuation & Risk Engine")
st.markdown("Institutional pricing, liquidity friction modeling, and Modern Portfolio Theory applied to collectible assets.")

tab1, tab2, tab3 = st.tabs([
    "1. Hedonic Valuation Pricer",
    "2. Portfolio Risk & Efficient Frontier",
    "3. My Collection & Breakeven Tracker"
])

# --- TAB 1: HEDONIC VALUATION PRICER ---
with tab1:
    st.subheader("Attribute-Driven Fair Market Value Estimator")
    col1, col2, col3 = st.columns(3)
    with col1:
        sel_era = st.selectbox("Comic Era", ["Golden", "Silver", "Bronze", "Copper", "Modern"], index=1)
        sel_grade = st.slider("Numeric Grade (CGC/CBCS Scale)", 1.0, 9.8, 9.4, 0.2)
    with col2:
        sel_signed = st.checkbox("Signature Series (SS)", value=False)
        sel_graded = st.checkbox("Third-Party Graded Slab (CGC/CBCS)", value=True)
    with col3:
        sel_first = st.checkbox("Major 1st Appearance Key Issue", value=True)
        sel_census = st.number_input("CGC Census Population (Scarcity)", min_value=50, max_value=50000, value=6800, step=250)

    input_row = pd.DataFrame([{
        "era": sel_era,
        "grade_numeric": sel_grade,
        "is_signed": int(sel_signed),
        "is_graded": int(sel_graded),
        "census_population": sel_census,
        "is_first_appearance": int(sel_first)
    }])
    input_encoded = pd.get_dummies(input_row).reindex(columns=X.columns, fill_value=0)
    pred_price = pricer_model.predict(input_encoded)[0]

    # Fee drag calculation on predicted value
    comm = 0.10 if pred_price >= 10000 else (0.15 if pred_price >= 1000 else 0.20)
    net_proceeds = pred_price * (1 - comm) - 45.0

    m1, m2, m3 = st.columns(3)
    m1.metric("Model Fair Market Value", f"${pred_price:,.2f}")
    m2.metric("Estimated Auction Fee + Grading", f"-${(pred_price - net_proceeds):,.2f} ({comm:.0%} + $45)")
    m3.metric("Net Realizable Liquidation Value", f"${max(0, net_proceeds):,.2f}")

    st.markdown("#### Historical Price Trajectory by Era (2020–2026)")
    sales_df["year_quarter"] = pd.to_datetime(sales_df["sale_date"]).dt.to_period("Q").astype(str)
    trend = sales_df.groupby(["year_quarter", "era"])["sale_price"].median().reset_index()
    fig_trend = px.line(trend, x="year_quarter", y="sale_price", color="era", log_y=True,
                        labels={"sale_price": "Median Sale Price (Log Scale $)", "year_quarter": "Quarter"})
    st.plotly_chart(fig_trend, width="stretch")

# --- TAB 2: PORTFOLIO RISK & EFFICIENT FRONTIER ---
with tab2:
    st.subheader("Maximum Sharpe Ratio Portfolio Allocation ($25,000 Benchmark)")
    c1, c2 = st.columns([1.2, 1])
    with c1:
        st.dataframe(alloc_df.style.format({
            "gross_ann_return": "{:.1%}",
            "fee_drag_3yr_total": "{:.1%}",
            "net_ann_return": "{:.1%}",
            "optimal_weight": "{:.1%}",
            "optimal_dollars_25k": "${:,.2f}"
        }), width="stretch")
    with c2:
        fig_pie = px.pie(alloc_df, names="era", values="optimal_dollars_25k", hole=0.45,
                         title="Optimal Capital Allocation by Era ($25k)")
        st.plotly_chart(fig_pie, width="stretch")

    st.subheader("Asset-Level Risk, Drawdown & Liquidity Matrix")
    fig_risk = px.scatter(
        risk_df, x="annualized_volatility", y="annualized_return",
        size="latest_median_price", color="era", hover_name="issue_title",
        text="issue_title",
        labels={"annualized_volatility": "Annualized Volatility (Risk)", "annualized_return": "Annualized Return (CAGR)"}
    )
    fig_risk.update_traces(textposition="top center")
    st.plotly_chart(fig_risk, width="stretch")
    st.dataframe(risk_df, width="stretch")

# --- TAB 3: MY COLLECTION TRACKER ---
with tab3:
    st.subheader("Personal Collection Fee Drag & Breakeven Analyzer")
    st.caption("Edit `my_collection.csv` in your project folder to evaluate your real holdings.")

    def calc_fee(price):
        c = 0.10 if price >= 10000 else (0.15 if price >= 1000 else 0.20)
        return c + (45.0 / price)

    my_col_df["fee_drag_pct"] = my_col_df["purchase_price"].apply(calc_fee)
    my_col_df["net_breakeven_price"] = my_col_df["purchase_price"] / (1 - my_col_df["fee_drag_pct"])
    my_col_df["required_gain_pct"] = (my_col_df["net_breakeven_price"] / my_col_df["purchase_price"]) - 1

    total_cost = my_col_df["purchase_price"].sum()
    total_breakeven = my_col_df["net_breakeven_price"].sum()

    k1, k2, k3 = st.columns(3)
    k1.metric("Total Cost Basis", f"${total_cost:,.2f}")
    k2.metric("Net Liquidation Breakeven", f"${total_breakeven:,.2f}")
    k3.metric("Portfolio Fee Hurdle Rate", f"+{((total_breakeven / total_cost) - 1):.1%}")

    st.dataframe(my_col_df.style.format({
        "purchase_price": "${:,.2f}",
        "fee_drag_pct": "{:.1%}",
        "net_breakeven_price": "${:,.2f}",
        "required_gain_pct": "+{:.1%}"
    }), width="stretch")
