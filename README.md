# Comic Book Alternative Asset Valuation & Risk Engine

> **Executive Summary:** An end-to-end alternative asset pricing, portfolio risk optimization, and causal event-study platform built on a modern Medallion Data Architecture (**DuckDB + dbt + Python + Streamlit**). Designed to solve three core institutional challenges in illiquid collectibles markets: **fair value estimation**, **transaction fee drag**, and **media-catalyst exit timing**.

---

## 1. Business Problem & Strategic Thesis
Collectible assets (graded key comics, fine art, memorabilia) suffer from three structural market inefficiencies that distort naive ROI calculations:
1. **Opaque Pricing & Grade Dispersion:** Raw auction feeds mix ungraded copies, third-party slabs (`CGC`, `CBCS`), and witnessed signatures (`SS`), creating noisy price discovery.
2. **Severe Liquidity & Fee Drag:** Seller commissions (`10%–20%`) plus grading/logistics costs (`~$45/slab`) create a **34%+ breakeven hurdle** on lower-value Modern books, destroying net returns if routed through the wrong liquidation channel.
3. **Media Catalyst Hype Cycles:** Studio casting announcements and trailer drops create temporary price spikes followed by post-release decay ("buy the rumor, sell the news").

---

## 2. System Architecture (Medallion Lakehouse)

```text
[Live Market Ingestion / Historical Sales / Personal Inventory CSV]
                           │
                           ▼
        ┌─────────────────────────────────────┐
        │   BRONZE LAYER (DuckDB Raw Tables)  │
        │  • bronze.raw_comic_sales           │
        │  • bronze.media_catalysts           │
        └──────────────────┬──────────────────┘
                           │  dbt SQL Transformations & Data Quality Tests
                           ▼
        ┌─────────────────────────────────────┐
        │  SILVER & GOLD LAYERS (Governed)    │
        │  • main_gold.asset_risk_metrics     │
        │  • main_gold.optimal_portfolio_...  │
        │  • main_gold.catalyst_causal_...    │
        └──────────────────┬──────────────────┘
                           │
        ┌──────────────────┼──────────────────┐
        ▼                  ▼                  ▼
 [Hedonic Pricer]   [MPT Optimizer]   [DiD Event Study]
 (Random Forest)    (scipy.optimize)   (statsmodels OLS)
        └──────────────────┼──────────────────┘
                           ▼
        ┌─────────────────────────────────────┐
        │   EXECUTIVE TERMINAL (Streamlit)    │
        │   4-Tab Interactive Decision App    │
        └─────────────────────────────────────┘
```

---

## 3. Key Quantitative Findings

### A. Modern Portfolio Theory & Fee Drag (`portfolio_optimizer.py`)
* **Benchmark Optimization (\$25,000 Portfolio):** Solving for the Maximum Net Sharpe Ratio (`0.738`, `25.2%` expected net return, `28.7%` volatility) allocates **51.1%** of capital to **Golden & Silver Age blue-chip keys** (low ~10% fee drag, lower volatility) while capping **Modern Age** at the **5.0% floor**.
* **Channel Routing on Personal Inventory (509 Copies / \$2,546.74 Gross Value):** Applying smart liquidation routing prevents value destruction—routing books `< $100` to direct raw marketplaces (`13.25%` fee, `$0` grading cost) while reserving `$45` slabbing + auction channels strictly for keys `>= $100`.

### B. Causal Inference: Media Catalyst Timing (`causal_event_study.py`)
* **Methodology:** Difference-in-Differences (DiD) OLS regression with heteroskedasticity-robust standard errors (`HC1`), comparing Silver/Bronze keys tied to MCU announcements (*Fantastic Four #48*, *Incredible Hulk #181*, *X-Men #1*) against a non-adapted control cohort (*ASM #33*, *Showcase #22*, *Batman #251*).
* **Result:** Media catalysts generate a statistically significant **`+21.35%` causal price lift** (`p < 0.0001`), peaking **T-45 to T-15 days prior to theatrical release** before decaying post-launch—establishing a quantitative **Sell Into Pre-Release Hype** rule.

---

## 4. Repository Structure & Quickstart

```text
comic-valuation-engine/
├── generate_bronze_data.py     # Time-series market & liquidity generator (2020–2026)
├── ingest_live_market.py       # Live market sold-listings ingestion connector
├── ingest_my_collection.py     # Automated personal inventory standardization pipeline
├── compute_risk_metrics.py     # Gold-layer CAGR, volatility, drawdown & Sharpe engine
├── portfolio_optimizer.py      # Fee-drag adjusted Efficient Frontier optimizer (SLSQP)
├── generate_catalyst_data.py   # Media catalyst treatment/control event injector
├── causal_event_study.py       # Difference-in-Differences econometric study (statsmodels)
├── app.py                      # 4-tab Streamlit Executive Decision Terminal
├── comic_models/               # dbt project (Silver/Gold SQL models & schema tests)
└── PHASE2_PLAN.md              # Phased execution roadmap
```

### Run Locally
```bash
# 1. Activate environment & install dependencies
conda activate comic-env
pip install duckdb dbt-duckdb pandas numpy scikit-learn scipy statsmodels streamlit plotly requests

# 2. Run ETL, Risk, Optimization & Causal Pipelines
python generate_bronze_data.py
python generate_catalyst_data.py
cd comic_models && dbt run && dbt test && cd ..
python compute_risk_metrics.py
python portfolio_optimizer.py
python causal_event_study.py

# 3. Launch Executive Streamlit Terminal
python -m streamlit run app.py
```