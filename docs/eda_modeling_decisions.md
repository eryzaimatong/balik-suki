# Modeling Decisions from EDA

| Part | Decision | Value adopted | Evidence | Sensitivity / note |
|---|---|---|---|---|
| 1 | Unit of analysis | Item rows collapsed to orders; orders summarized per customer | 37,596 item rows; 29,944 orders; 21,883 customers with purchases | - |
| 1 | Customer key | Masked username code | Username + municipality adds 352 keys (+1.6%) | Repeat key results with username + municipality (returners 599 / 827) |
| 1 | D1 LIVE order | Order is LIVE if at least one line came from LIVE; H07 uses the most recent purchase occasion | 625 orders (2.1%) mix channels; 464 of them contain a LIVE line | Re-test H07 with mixed orders as non-LIVE |
| 1 | D2 Refund and net amount | Refunds summed per order; net amount = Order Amount - refunds, floored at 0 | Refund recorded per line (57 of 93 multi-line refunds sum exactly to the order amount) | 66 orders floored at 0 |
| 2 | D3 Purchase | Completed order with Order Amount > 0 | One PHP 0.00 order with no payment method or order type | - |
| 2 | Orders without username | Excluded from customer-level analysis | 135 orders (0.45%); share falls from 1.00% to under 0.15% over the year | Reported as a limitation |
| 2 | Fulfillment timestamps | Processing = Shipped - Created; delivery = Delivered - Shipped; Paid Time not used | 100% of cash-on-delivery orders have Paid Time within 1 hour of delivery | - |
| 2 | Return variable | Partial returns only (lower bound); stated as a limitation of H04 | Completed orders only; 3.0% of orders carry a partial return or refund | - |
| 3 | Region groups | Metro Manila, Rest of Luzon, Visayas, Mindanao; label variants merged | Southwestern Tagalog lists exactly the five MIMAROPA provinces | - |
| 3 | Transformations | Medians for money; log1p(frequency) and log1p(monetary) before K-Means | Skewness 3.69 (order amount) and 7.11 (orders per customer) | - |
| 3 | Small categories | COD vs. non-COD; region groups (Cochran's expected-count rule) | BARMM 15 orders; combined payment methods 109 orders | Check expected counts >= 5 in each test |
| 4 | Change over time | Base rate and factor shares reported per window; pre-order and LIVE trends stated as a limitation of H03 and H07 | Orders per day 30.8 to 131.4 (4.3-fold); pre-order share 12.1% to 99.1% | - |
| 5 | T1 Trip window | 3 hours | Early-spike rule: 1,215 follow-up orders in the first hour, background about 4 per hour | 1.5 h and 6 h give identical returner counts |
| 5 | T2 Prediction window | N = 90 days | 80.1% of repeat trips within 90 days (74.1% with full follow-up); longest feasible round N | N = 60: 599 / 717 returners; N = 120 infeasible (4 months history) |
| 5 | T3 Cutoff dates | Training 1 May 2026; test 1 Aug 2026 | Test = last date - (N - 1) rounded to the 1st; training = test - N rounded to the 1st | Literal training cutoff 3 May changes returners by one |
| 5 | T4 Data Check | PASS: 638 / 910 returners | EPV 35.4 / 50.6 with 18 parameters; bar of 500 met | - |
| 5 | Class imbalance | Class weighting; PR-AUC as main metric; accuracy not used | Base rate 4.76% (training) and 5.70% (test) | PR-AUC compared with each window's own floor |
| 6 | T5 Late delivery | Above the 75th percentile of the region group (days): Metro Manila 1.14, Rest of Luzon 1.27, Visayas 5.84, Mindanao 7.08 | Median delivery 1.05 days (Metro Manila) vs. 5.95 days (Mindanao) | 90th percentile: Metro Manila 1.37, Rest of Luzon 2.09, Visayas 7.21, Mindanao 8.86 |
| 6 | T5 Late processing | Above the 75th percentile of the order type (days): Normal 0.91, Pre-order 2.02 | Pre-orders slower by design (median 1.02 vs. 0.69 days) | 90th percentile: Normal 1.10, Pre-order 3.53 |
| 6 | High seller discount | Discount rate above 26.1% (training-period median) | 90.5% of orders discounted; 33% of training orders sit exactly at the median | - |
| 6 | R and F as predictors | Keep recency and frequency as model features | Return rate 10.5% (0-30 days) vs. 3.0% (121-180); 28.5% (4+ trips) vs. 3.5% (1 trip) | - |
| 6 | T6 Baseline rule | 2+ trips and last trip within 60 days | Best F1 of 15 rules on the training window: F1 0.188, precision 15.9%, recall 23.2% | Top three rules within 0.002 F1 (near-tie) |
