"""
Builds the "Modeling decisions from EDA" table (one source for the paper, the guide and the slides).

Run from the project folder after notebooks 01-06:
    .venv\\Scripts\\python.exe src\\eda_summary.py
Writes outputs/tables/eda_modeling_decisions.csv and docs/eda_modeling_decisions.md
"""

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "outputs" / "tables"

p5 = json.loads((TABLES / "part5_thresholds.json").read_text())
p6 = json.loads((TABLES / "part6_thresholds.json").read_text())
t6 = json.loads((TABLES / "part6_t6_baseline.json").read_text())
win = pd.read_csv(TABLES / "part5_windows.csv", index_col="window")
t4 = pd.read_csv(TABLES / "part5_t4_data_check.csv", index_col="window")
sens = pd.read_csv(TABLES / "part5_sensitivity.csv")


def days(d):
    return ", ".join(f"{k} {v:.2f}" for k, v in d.items())


rows = [
    # (EDA part, decision, value adopted, evidence, sensitivity / note)
    ("1", "Unit of analysis",
     "Item rows collapsed to orders; orders summarized per customer",
     "37,596 item rows; 29,944 orders; 21,883 customers with purchases",
     "-"),
    ("1", "Customer key",
     "Masked username code",
     "Username + municipality adds 352 keys (+1.6%)",
     f"Repeat key results with username + municipality (returners {int(win.loc['Training', 'returners (username + municipality key)'])} / "
     f"{int(win.loc['Test', 'returners (username + municipality key)'])})"),
    ("1", "D1 LIVE order",
     "Order is LIVE if at least one line came from LIVE; H07 uses the most recent purchase occasion",
     "625 orders (2.1%) mix channels; 464 of them contain a LIVE line",
     "Re-test H07 with mixed orders as non-LIVE"),
    ("1", "D2 Refund and net amount",
     "Refunds summed per order; net amount = Order Amount - refunds, floored at 0",
     "Refund recorded per line (57 of 93 multi-line refunds sum exactly to the order amount)",
     "66 orders floored at 0"),
    ("2", "D3 Purchase",
     "Completed order with Order Amount > 0",
     "One PHP 0.00 order with no payment method or order type",
     "-"),
    ("2", "Orders without username",
     "Excluded from customer-level analysis",
     "135 orders (0.45%); share falls from 1.00% to under 0.15% over the year",
     "Reported as a limitation"),
    ("2", "Fulfillment timestamps",
     "Processing = Shipped - Created; delivery = Delivered - Shipped; Paid Time not used",
     "100% of cash-on-delivery orders have Paid Time within 1 hour of delivery",
     "-"),
    ("2", "Return variable",
     "Partial returns only (lower bound); stated as a limitation of H04",
     "Completed orders only; 3.0% of orders carry a partial return or refund",
     "-"),
    ("3", "Region groups",
     "Metro Manila, Rest of Luzon, Visayas, Mindanao; label variants merged",
     "Southwestern Tagalog lists exactly the five MIMAROPA provinces",
     "-"),
    ("3", "Transformations",
     "Medians for money; log1p(frequency) and log1p(monetary) before K-Means",
     "Skewness 3.69 (order amount) and 7.11 (orders per customer)",
     "-"),
    ("3", "Small categories",
     "COD vs. non-COD; region groups (Cochran's expected-count rule)",
     "BARMM 15 orders; combined payment methods 109 orders",
     "Check expected counts >= 5 in each test"),
    ("4", "Change over time",
     "Base rate and factor shares reported per window; pre-order and LIVE trends stated as a limitation of H03 and H07",
     "Orders per day 30.8 to 131.4 (4.3-fold); pre-order share 12.1% to 99.1%",
     "-"),
    ("5", "T1 Trip window",
     f"{p5['T1_hours']} hours",
     "Early-spike rule: 1,215 follow-up orders in the first hour, background about 4 per hour",
     "1.5 h and 6 h give identical returner counts"),
    ("5", "T2 Prediction window",
     f"N = {p5['N_days']} days",
     "80.1% of repeat trips within 90 days (74.1% with full follow-up); longest feasible round N",
     "N = 60: 599 / 717 returners; N = 120 infeasible (4 months history)"),
    ("5", "T3 Cutoff dates",
     "Training 1 May 2026; test 1 Aug 2026",
     "Test = last date - (N - 1) rounded to the 1st; training = test - N rounded to the 1st",
     "Literal training cutoff 3 May changes returners by one"),
    ("5", "T4 Data Check",
     f"PASS: {p5['train_returners']} / {p5['test_returners']} returners",
     f"EPV {t4.loc['Training', 'EPV (returners / parameters)']} / {t4.loc['Test', 'EPV (returners / parameters)']} "
     f"with {int(t4.loc['Training', 'parameters'])} parameters; bar of 500 met",
     "-"),
    ("5", "Class imbalance",
     "Class weighting; PR-AUC as main metric; accuracy not used",
     f"Base rate {win.loc['Training', 'base rate %']:.2f}% (training) and {win.loc['Test', 'base rate %']:.2f}% (test)",
     "PR-AUC compared with each window's own floor"),
    ("6", "T5 Late delivery",
     "Above the 75th percentile of the region group (days): " + days(p6["T5_delivery_p75_days"]),
     "Median delivery 1.05 days (Metro Manila) vs. 5.95 days (Mindanao)",
     "90th percentile: " + days(p6["T5_delivery_p90_days"])),
    ("6", "T5 Late processing",
     "Above the 75th percentile of the order type (days): " + days(p6["T5_processing_p75_days"]),
     "Pre-orders slower by design (median 1.02 vs. 0.69 days)",
     "90th percentile: " + days(p6["T5_processing_p90_days"])),
    ("6", "High seller discount",
     f"Discount rate above {p6['high_discount_rate_above'] * 100:.1f}% (training-period median)",
     "90.5% of orders discounted; 33% of training orders sit exactly at the median",
     "-"),
    ("6", "R and F as predictors",
     "Keep recency and frequency as model features",
     "Return rate 10.5% (0-30 days) vs. 3.0% (121-180); 28.5% (4+ trips) vs. 3.5% (1 trip)",
     "-"),
    ("6", "T6 Baseline rule",
     f"{t6['min_trips']}+ trips and last trip within {t6['max_recency_days']} days",
     f"Best F1 of 15 rules on the training window: F1 {t6['F1']:.3f}, precision {t6['precision']:.1%}, recall {t6['recall']:.1%}",
     f"Top three rules within {t6['F1_gap_to_third_best']:.3f} F1 (near-tie)"),
]

table = pd.DataFrame(rows, columns=["EDA part", "Decision", "Value adopted", "Evidence", "Sensitivity / note"])
table.to_csv(TABLES / "eda_modeling_decisions.csv", index=False)

md = ["# Modeling Decisions from EDA", "", "| Part | Decision | Value adopted | Evidence | Sensitivity / note |", "|---|---|---|---|---|"]
md += [f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]} |" for r in rows]
(ROOT / "docs" / "eda_modeling_decisions.md").write_text("\n".join(md) + "\n", encoding="utf-8")
print(f"{len(table)} decisions written")
