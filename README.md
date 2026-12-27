<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/readme/banner-dark.svg">
  <img src="assets/readme/banner-light.svg" alt="BALIK-SUKI. Python · scikit-learn · K-Means · Logistic Regression. who comes back, and why" width="100%">
</picture>

<div align="center">

# BALIK-SUKI

**Who comes back to buy again?**

Customer segmentation and repeat-purchase prediction for a TikTok Shop women's clothing seller, with an offline dashboard the owner can run on their own computer.

![Python](https://img.shields.io/badge/Python-3.14-3776ab?logo=python&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-1.9-f7931e?logo=scikitlearn&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-3.1-150458?logo=pandas&logoColor=white)
![Jupyter](https://img.shields.io/badge/Jupyter-11_notebooks-f37626?logo=jupyter&logoColor=white)
![Dashboard](https://img.shields.io/badge/Dashboard-single_HTML_file-0fa3b1)
![Data](https://img.shields.io/badge/Data-not_included-fe2c55)
![Seed](https://img.shields.io/badge/Random_seed-42-555)

<sub>COMP 034 Introduction to Data Science · BSIT 3-3 · Polytechnic University of the Philippines, Manila</sub><br />
<sub>Camposano, Wendel Ivan · Gochuan, Hilbert Benedict · Imatong, Eryza Mae</sub>

<br />

<img src="assets/readme/screenshots/dashboard-check.png" alt="The dashboard's prediction check: PR-AUC by method, the top 10 percent of the ranking, and the same check repeated on four months" width="900" />

</div>

---

## Contents

- [The idea](#the-idea)
- [What we found](#what-we-found)
- [Figures](#figures)
- [The dashboard](#the-dashboard)
- [How the study works](#how-the-study-works)
- [Getting started](#getting-started)
- [Run order](#run-order)
- [Project structure](#project-structure)
- [Documentation](#documentation)
- [Privacy](#privacy)
- [Limitations](#limitations)

## The idea

Most customers of a small online shop buy once and never return. In this shop, 81.4% of customers had bought on only one occasion, and about one in twenty bought again within 90 days. The seller sees shop totals in the Seller Center, but not which customers are likely to come back, so the same voucher goes to everyone.

BALIK-SUKI (*balik*: to return, *suki*: a regular customer) uses the shop's own completed-order history to answer three questions:

1. **Who are the customers?** RFM analysis (recency, frequency, monetary value) with K-Means groups them into three segments.
2. **What is linked to coming back?** Eight factors, such as late delivery and pre-order status, are tested with chi-square tests and Cramér's V.
3. **Who is most likely to return?** A logistic regression and a random forest are trained on an earlier window and tested on a later one, against a simple rule and a no-model ranking.

Every result is an association in observational data. Nothing here shows that a factor *causes* customers to return.

## What we found

| | |
|---|---|
| **Data** | One year of completed orders (3 Nov 2025 to 30 Oct 2026): 21,883 customers, 29,808 purchases |
| **Return rate** | 4.76% in the training window, 5.70% in the test window (90-day horizon) |
| **Segments** | Repeat buyers (18% of customers) return at 10.2% / 12.9%; recent one-time buyers (35%) at 4.5% / 6.6%; lapsed one-time buyers (47%) at 2.8% / 3.9% (training / test) |
| **Factors** | Five of eight are statistically significant, but all are weak (Cramér's V from 0.003 to 0.070, below the 0.10 small-effect level). Pre-order is the largest: 4.3% versus 9.5% |
| **Strongest predictors** | How often (odds ratio 9.41 per log unit of purchases) and how recently a customer bought (0.37 for 121 to 180 days versus the last 30) |
| **Models** | PR-AUC on the later window: Logistic Regression **0.160**, Random Forest 0.145, simple rule 0.084, random guess 0.057 |
| **Using the ranking** | Contacting the top 10% by score reaches customers who return at 16.4%, 2.88 times the average, and covers 28.8% of all returners |
| **Honest limit** | Against a no-model ranking by recency and frequency, the model is about level (mean gain 0.003 over four windows). It also misses most returners (706 of 910), mostly one-time buyers. It ranks customers; it does not predict each one |

Test window: 15,971 customers, of whom 910 returned. Training window: 13,412 customers, 638 returners.

## Figures

<table>
  <tr>
    <td width="50%"><img src="outputs/figures_slides/m01_test_pr_auc.png" alt="PR-AUC of each method on the test window" /><br /><sub><b>Ranking quality.</b> Logistic Regression leads; every model beats the rule and random guessing.</sub></td>
    <td width="50%"><img src="outputs/figures_slides/m02_cumulative_gains.png" alt="Cumulative gains curve" /><br /><sub><b>Cumulative gains.</b> Contacting the top 10% reaches 29% of the returners.</sub></td>
  </tr>
  <tr>
    <td><img src="outputs/figures_slides/m07_segment_return_rates.png" alt="Return rate by segment in the training and test windows" /><br /><sub><b>Three kinds of customers.</b> The pattern holds in both windows.</sub></td>
    <td><img src="outputs/figures_slides/m05_odds_ratios.png" alt="Adjusted odds ratios" /><br /><sub><b>Odds ratios.</b> Purchase history and pre-order status stand out; the other factors do not.</sub></td>
  </tr>
  <tr>
    <td><img src="outputs/figures_slides/m03_bootstrap_tests.png" alt="Paired bootstrap gains over the rule-based baseline" /><br /><sub><b>Paired bootstrap.</b> Both models beat the simple rule (1,000 resamples).</sub></td>
    <td><img src="outputs/figures_slides/m06_permutation_importance.png" alt="Permutation importance" /><br /><sub><b>What the model relies on.</b> Shuffling frequency or recency hurts most.</sub></td>
  </tr>
</table>

<details>
<summary><b>Confusion matrices on the test window</b></summary>
<br />

<img src="outputs/figures/model_confusion_matrices.png" alt="Confusion matrices for the rule-based baseline, Logistic Regression, Random Forest and Gradient Boosting" width="640" />

<sub>Counts of test-window customers at cut-offs fixed on the training window. Logistic Regression flagged 1,065 customers, of whom 204 returned.</sub>
</details>

## The dashboard

`dashboard/BALIK-SUKI_Dashboard.html` is a single file for the shop owner. Open it in Chrome or Edge and drop in the **Completed Orders** export from the TikTok Shop Seller Center. It repeats the study on the owner's own file and ends with contact lists for the month. No installation or internet connection is needed.

- **Private by design.** Personal columns are dropped as soon as the file is read, usernames become codes, and a Content Security Policy blocks every network request, so nothing leaves the computer.
- **Same procedure as the study.** Purchase occasions, customer records at each cutoff, segments, factor tests, the model check, and the repeat-over-four-months comparison.
- **Chances, not just ranks.** Platt scaling turns the score into a chance of buying again, and a voucher planner lists customers whose chance exceeds cost ÷ profit.
- **Four lists with a hold-out.** Invitations to LIVE, second-order prompts, pre-order updates and lapsed buyers, each with a random 10% hold-out so the effect of contacting customers can be measured later.

<table>
  <tr>
    <td width="50%"><img src="assets/readme/screenshots/dashboard-glance.png" alt="Dashboard: the customers at a glance" /><br /><sub><b>The customers at a glance.</b></sub></td>
    <td width="50%"><img src="assets/readme/screenshots/dashboard-segments.png" alt="Dashboard: three kinds of customers" /><br /><sub><b>Three kinds of customers.</b></sub></td>
  </tr>
  <tr>
    <td colspan="2"><img src="assets/readme/screenshots/dashboard-factors.png" alt="Dashboard: what is linked to coming back" /><br /><sub><b>What is linked to coming back.</b> Eight factors, Bonferroni-corrected, with effect sizes.</sub></td>
  </tr>
</table>

<sub>The screenshots show aggregate results from the study's own export; no customer-level data appears in them. On that export the dashboard reproduces the study's numbers (see [dashboard/README.md](dashboard/README.md)).</sub>

## How the study works

```text
Completed Orders export  ->  privacy cleaning  ->  orders  ->  purchase occasions (orders within 3 hours)
                                                                      |
                     customer features at a cutoff date (only what was known by then)
                                                                      |
         training: cutoff 1 May 2026  ->  target 1 May to 29 Jul          |
         test:     cutoff 1 Aug 2026  ->  target 1 Aug to 29 Oct          v
                                              rule  |  Logistic Regression  |  Random Forest  (+ Gradient Boosting)
```

- **Outcome.** A customer is coded 1 if they start a new purchase occasion in the 90 days after the cutoff.
- **Features.** 16 features (7 numeric, 8 yes/no, region group) become 18 model inputs after one-hot encoding. Frequency and monetary value are log-transformed, numeric inputs are standardized, and both steps are fitted inside each cross-validation fold.
- **No leakage.** Only orders before the cutoff are used. Delivery, lateness and return events are counted only if they were visible at the cutoff.
- **Imbalance.** About 5% of customers return, so models use balanced class weights instead of synthetic oversampling, and the main score is PR-AUC rather than accuracy.
- **Tuning.** Stratified five-fold cross-validation on the training window only; cut-offs maximize F1 on out-of-fold predictions. The test window is not used for any choice.
- **Beyond the primary analysis.** Rolling windows, calibration, cost-benefit and threshold analyses (notebook 11) are labelled as extension analyses, planned in writing beforehand and not pre-specified.

## Getting started

The shop's export is private and is **not included**, so the notebooks need your own Completed Orders export placed at `data/raw/Completed_order.csv`. The dashboard needs no setup.

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

In VS Code, select the `.venv` interpreter and kernel. All random processes use seed 42.

To use the dashboard, open `dashboard/BALIK-SUKI_Dashboard.html` and drop in the export. To rebuild it from source and check it against the study:

```powershell
node dashboard/build.js
node dashboard/test/check_engine.js data/raw/Completed_order.csv
```

## Run order

| Step | File | Output |
|---|---|---|
| 0 | `src/00_privacy_clean.py` | `data/processed/orders_step0.csv` (de-identified line items) |
| 1 | `notebooks/01_eda_part1_overview.ipynb` | `data/processed/orders_level.csv` (one row per order, decisions D1 to D3) |
| 2 | `notebooks/02_eda_part2_data_quality.ipynb` | Data-quality checks |
| 3 | `notebooks/03_eda_part3_distributions.ipynb` | Distributions, region groups |
| 4 | `notebooks/04_eda_part4_trend.ipynb` | Change over time |
| 5 | `notebooks/05_eda_part5_customer_behavior.ipynb` | T1 to T4, study windows, `part5_thresholds.json` |
| 6 | `notebooks/06_eda_part6_fulfillment_signals.ipynb` | T5, discount cut-off, T6, `part6_*.json` |
| 7 | `src/eda_summary.py` | Modeling-decisions table (CSV and Markdown) |
| 8 | `notebooks/07_model_part1_tests_and_segments.ipynb` | Factor tests, K-Means segments |
| 9 | `notebooks/08_model_part2_prediction.ipynb` | Baseline, Logistic Regression, Random Forest, Gradient Boosting (primary analysis) |
| 10 | `notebooks/09_model_part3_inference_and_sensitivity.ipynb` | Inferential logistic regression, sensitivity |
| 11 | `notebooks/11_model_part4_extensions.ipynb` | Extension analyses: rolling windows, calibration, costs, thresholds (about 25 minutes to run) |

Figures for the paper are written to `outputs/figures/`. For the presentation versions (TikTok palette) in `outputs/figures_slides/`, run the notebooks with the environment variable `EDA_THEME=slides`.

## Project structure

```text
BALIK-SUKI/
├── notebooks/        EDA parts 1 to 6, modeling parts 1 to 4 (11 notebooks)
├── src/              Privacy cleaning, feature rules, modeling tables, extension analyses, chart style
├── dashboard/        The offline dashboard: finished HTML, source (engine.js, app.html), build and check scripts
├── outputs/
│   ├── tables/       Aggregate result tables and saved thresholds (CSV, JSON)
│   ├── figures/      Charts for the paper
│   └── figures_slides/   Charts for the presentation
├── docs/             Data dictionary, decisions log, extension plan, references
├── v2_story/         Story-style EDA notebook and slide outline
├── assets/           README banner and screenshots, TikTok Sans (SIL Open Font License)
└── requirements.txt  Pinned dependencies
```

## Documentation

| File | Contents |
|---|---|
| [`docs/data_dictionary.md`](docs/data_dictionary.md) | Fields of the de-identified order tables |
| [`docs/decisions_log.md`](docs/decisions_log.md) | The basis of decisions D1 to D3 |
| [`docs/eda_modeling_decisions.md`](docs/eda_modeling_decisions.md) | Every threshold and rule carried from the EDA into modeling, with evidence |
| [`docs/extension_plan.md`](docs/extension_plan.md) | The extension analyses, with decision rules fixed before their results were produced |
| [`docs/threshold_basis_and_references.md`](docs/threshold_basis_and_references.md) | The basis of each threshold, with references |
| [`docs/literature_2022_2026.md`](docs/literature_2022_2026.md) | Recent literature |
| [`docs/modeling_review.md`](docs/modeling_review.md), [`docs/success_criteria.md`](docs/success_criteria.md) | Results for team review, and measurable success criteria |
| [`dashboard/README.md`](dashboard/README.md) | How the dashboard works and how it was verified |

## Privacy

The study follows the Data Privacy Act of 2012 (Republic Act No. 10173). The shop owner gave written consent, and the shop is not named.

- Direct identifiers (recipient name, telephone number, address, tax information) and indirect ones (tracking number, buyer messages, seller notes, warehouse name) are removed before any analysis.
- Buyer usernames are replaced with codes, and the lookup is not saved.
- **The raw export and every customer-level file are excluded from this repository.** Only code and aggregate results are published.
- The dashboard processes the file on the owner's computer and cannot make network requests.

## Limitations

- One shop, one year and one time split: seasonality cannot be separated from trend, and results do not automatically transfer to other sellers. The method does.
- Only completed orders were available, so returns and cancellations are under-observed.
- The model explains little of who returns (McFadden pseudo-R² 0.072). Customers with a single earlier purchase look alike whether they return or not.
- Late-October labels are partly censored, which lowers measured precision for every method alike.
- Every result is an association, not a cause.
