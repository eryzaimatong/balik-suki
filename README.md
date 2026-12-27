# BALIK-SUKI

Customer segmentation and repeat-purchase prediction for a TikTok Shop clothing seller.
COMP 034 – Introduction to Data Science, BSIT 3-3, Polytechnic University of the Philippines.
Camposano, Wendel Ivan · Gochuan, Hilbert Benedict · Imatong, Eryza Mae.

**Status:** EDA and modeling complete; extension analyses (notebook 11) added after the primary results.

## Privacy (Republic Act No. 10173)

`data/raw/` holds the original export and must never be shared or uploaded. All analysis uses the de-identified files in
`data/processed/`. No file in this folder contains names, phone numbers, addresses or usernames. The shop is not named.

## Setup

```
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

In VS Code, select the `.venv` interpreter and kernel.

## Run order

| Step | File | Output |
|---|---|---|
| 0 | `src/00_privacy_clean.py` | `data/processed/orders_step0.csv` (de-identified line items) |
| 1 | `notebooks/01_eda_part1_overview.ipynb` | `data/processed/orders_level.csv` (one row per order, decisions D1–D3) |
| 2 | `notebooks/02_eda_part2_data_quality.ipynb` | Data-quality checks |
| 3 | `notebooks/03_eda_part3_distributions.ipynb` | Distributions, region groups |
| 4 | `notebooks/04_eda_part4_trend.ipynb` | Change over time |
| 5 | `notebooks/05_eda_part5_customer_behavior.ipynb` | T1–T4, study windows → `part5_thresholds.json` |
| 6 | `notebooks/06_eda_part6_fulfillment_signals.ipynb` | T5, discount cut-off, T6 → `part6_*.json` |
| 7 | `src/eda_summary.py` | Modeling-decisions table (CSV and Markdown) |
| 8 | `notebooks/07_model_part1_tests_and_segments.ipynb` | Factor tests, K-Means segments |
| 9 | `notebooks/08_model_part2_prediction.ipynb` | Baseline, Logistic Regression, Random Forest, Gradient Boosting (primary analysis) |
| 10 | `notebooks/09_model_part3_inference_and_sensitivity.ipynb` | Inferential logistic regression, sensitivity |
| 11 | `notebooks/11_model_part4_extensions.ipynb` | Extension analyses: rolling windows, calibration, costs, thresholds (`outputs/tables/ext_*.csv`; plan in `docs/extension_plan.md`; about 25 minutes to run) |

Figures for the paper are written to `outputs/figures/`. To produce the presentation versions (TikTok palette) in
`outputs/figures_slides/`, run the notebooks with the environment variable `EDA_THEME=slides`.
All random processes use seed 42.

## Folder guide

| Folder | Contents |
|---|---|
| `src/` | Shared code: privacy cleaning, feature rules (`features.py`), modeling tables (`modeling.py`), extension analyses (`extension.py`), chart style (`eda_style.py`), summary table |
| `notebooks/` | EDA Parts 1–6 and modeling Parts 1–4 |
| `outputs/tables/` | Aggregate tables and saved thresholds (JSON) |
| `outputs/figures/`, `outputs/figures_slides/` | Charts for the paper and for the slides |
| `docs/` | Research paper, guides, decisions log, data dictionary, modeling-decisions table |
| `assets/fonts/` | TikTok Sans (SIL Open Font License) for the presentation charts |

## Key results of the EDA

Trip window T1 = 3 hours · prediction window N = 90 days · cutoffs 1 May 2026 (training) and 1 August 2026 (test) ·
638 and 910 returners (Data Check passed) · lateness = above the 75th percentile of the region group or order type ·
high discount = above 26.1% · baseline = 2+ trips and a last trip within 60 days.
Full list with evidence: `docs/eda_modeling_decisions.md`; basis of decisions D1–D3: `docs/decisions_log.md`.
