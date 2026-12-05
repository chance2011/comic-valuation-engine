# Comic Book Hedonic Valuation Engine (Phase 1)

An end-to-end data engineering and explainable machine learning pipeline that prices collectible comics based on objective attributes and flags undervalued assets.

## Architecture (Zero-Cost Modern Stack)
* **Bronze Layer (`generate_bronze_data.py`):** Ingests raw comic sales with unstructured grading strings (`"CGC 9.8 SS"`, `"Near Mint/Mint"`, `"9.8"`) into **DuckDB**.
* **Silver & Gold Layers (`dbt-duckdb`):** Standardizes grading companies, Signature Series flags, numeric grades, and scarcity metrics into `main_gold.fact_comic_valuations`.
* **Hedonic Valuation & Explainability (`train_valuation_model.py`):** Trains a Gradient Boosted Regressor (`scikit-learn`) achieving **$R^2 = 0.983$** and uses **SHAP** values to generate plain-English dollar breakdowns for every valuation.

## Quickstart
```bash
conda create -n comic-env python=3.12 -y
conda activate comic-env
pip install duckdb dbt-duckdb pandas scikit-learn shap

python generate_bronze_data.py
cd comic_models && dbt run && cd ..
python train_valuation_model.py
```
