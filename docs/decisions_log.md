# BALIK-SUKI — Data Decisions Log

Each decision records the problem, the evidence, the rule adopted, its basis, and a sensitivity check.
Decisions are applied in code through `src/features.py`, so every notebook uses the same rules.

| ID | Decision | Date | Evidence |
|---|---|---|---|
| D1 | An order is a LIVE order if **at least one** of its lines came from LIVE | 5 Nov 2026 | EDA Part 1, 1.3a |
| D2 | Refunds are **summed** per order; net amount = Order Amount − refunds, **floored at 0** | 5 Nov 2026 | EDA Part 1, 1.3b |
| D3 | A purchase is a completed order with **Order Amount > 0** | 5 Nov 2026 | EDA Part 2, 2.7 |

---

## D1 — Channel of orders with lines from several channels

**Problem.** `Order Channel` is recorded per order line. 625 of 29,944 orders (2.1%) contain lines from two or more channels
(e.g., 400 orders combine LIVE and Product cards). SOP 3(g) treats LIVE channel as a yes/no factor, so each order needs one value.

**Rule.** An order is a **LIVE order** if at least one of its lines was added through LIVE. At the customer level, H₀₇ and Table 3 of
Chapter 3 use the customer's **most recent purchase occasion**: the factor is 1 if that occasion contains at least one LIVE order
(the same "at least one" logic, applied within the occasion). The share of LIVE orders before the cutoff is a separate model feature.

**Basis.**
1. *Construct validity* (Shadish, Cook & Campbell, 2002): the factor under study is **exposure to LIVE selling**. An order containing a
   LIVE-added item shows that the buyer was reached by a LIVE session, regardless of what else was added to the cart.
2. *Consistency with the hypothesis.* H₀₇ is a binary comparison; a third "Mixed" level would still have to be assigned to yes or no.
3. *Simplicity and reproducibility.* The rule needs no tie-breaking (unlike "channel of the largest line").

**Effect.** 20,701 orders (69.1%) are LIVE orders; 464 of them (1.5% of all orders) are mixed orders classified as LIVE by this rule.

**Sensitivity check.** Re-run the H₀₇ chi-square test with the 464 mixed LIVE orders treated as non-LIVE (a "LIVE-only" definition).
If the decision about H₀₇ does not change, the conclusion does not depend on this rule.

**Proposed text for Chapter 3.**
> Because the export records the sales channel for each order line, an order was classified as a LIVE order if at least one of its
> lines was added through a LIVE session (2.1% of orders contained lines from more than one channel). This definition reflects exposure
> to LIVE selling, the construct examined in SOP 3(g). As a sensitivity check, the test of H₀₇ was repeated with mixed-channel orders
> classified as non-LIVE.

---

## D2 — Aggregating `Order Refund Amount` and handling negative net amounts

**Problem.** Chapter 3 states that `Order Refund Amount` is taken once per order. The EDA showed that it behaves as a **per-line** amount:
it appears only on returned lines; no single line's refund exceeds the order amount; and in 57 of 93 orders with refunds on several lines,
the **sum** of line refunds equals the order amount exactly. Taking the first value would understate refunds in multi-line returns.
Separately, 66 orders have total refunds slightly above the order amount (median excess PHP 1.09, maximum PHP 50), most likely because
platform-funded amounts were refunded together with the buyer's payment.

**Rule.** Refund per order = **sum** of line refunds (missing = 0). Net amount = Order Amount − refund, **floored at 0**, in all analyses
(descriptive tables and K-Means alike).

**Basis.**
1. *Empirical evidence about what the field measures* (EDA Part 1, 1.3b): the aggregation must match the level at which the platform records the value.
2. *Meaning of the construct.* Net amount represents the buyer's own spending, which cannot be negative; the small excess is money the buyer did not pay.
3. *Consistency.* Using one definition everywhere avoids monetary value differing between the descriptive results and the clustering.

**Effect.** Changes total net sales by about PHP 23,600 compared with taking the first value; 66 orders are floored at 0;
444 orders have a net amount of 0 (fully refunded).

**Sensitivity check.** Not needed for the hypothesis tests (the return factor, SOP 3(d), uses `Cancelation/Return Type`, not the amount).
For K-Means, report the cluster sizes; the floor affects 66 of 29,944 orders.

**Proposed text for Chapter 3 (replaces "taken once per order").**
> Exploratory analysis showed that the export records refunds per order line; refunds were therefore summed within each order.
> Net amount was computed as Order Amount minus total refunds and floored at zero, since a buyer's own spending cannot be negative
> (66 orders had refunds marginally above the order amount, a median of PHP 1.09).

---

## D3 — Zero-value orders

**Problem.** One completed order has an Order Amount of PHP 0.00, with no payment method and no order type (likely a free item or replacement).

**Rule.** A **purchase** is a completed order with Order Amount > 0. Zero-value orders are excluded from trips, recency, frequency, monetary value,
and the target.

**Basis.** *Construct validity*: the target measures whether a customer **buys** again. A transaction the customer did not pay for is not a purchase,
so counting it could label a customer a returner without a repeat purchase. The rule is general and applies to any future data.

**Effect.** One order excluded (29,943 purchases remain).

**Proposed text for Chapter 3.**
> A purchase was defined as a completed order with a positive order amount; one zero-value order was excluded.

---

### Reference to add
Shadish, W. R., Cook, T. D., & Campbell, D. T. (2002). *Experimental and quasi-experimental designs for generalized causal inference*. Houghton Mifflin.

---

# Extension analyses (10 December 2026)

Plan and decision rules: `docs/extension_plan.md`, written before the extension results existed. Notebook: `notebooks/11_model_part4_extensions.ipynb`.
The primary analysis (D1 to D3 and the modeling decisions) is unchanged.

## X1 — Rolling-origin evaluation

**Problem.** One training window and one test window cannot show whether the results depend on the split.

**Rule.** Four test cutoffs (1 May, 1 June, 1 July, 1 August 2026), each model trained at the cutoff 90 days earlier, re-tuned on that training table only,
T5 thresholds recomputed from it. A model "wins" a comparison only if it is ahead in at least 3 of 4 windows.

**Basis.** *Temporal validity*: every window has a full 90-day follow-up and at least 638 returners (the study minimum is 500).

**Effect.** Logistic Regression is ahead of Random Forest, Gradient Boosting and BG/NBD in 4 of 4 windows (mean PR-AUC 0.152). It is ahead of the
recency-frequency ranking in 2 of 4 (mean gain 0.003), so the paper no longer claims a stable edge over the ranking.

## X2 — Candidate inputs and stacked snapshots

**Rule.** A feature set replaces the base set only if cross-validated PR-AUC rises by at least 0.005 and by more than two corrected standard errors
(Nadeau and Bengio, 2003). Stacked snapshots replace the single snapshot only if the mean gain over three windows is at least 0.005 and the model is ahead in 2 of 3.

**Effect.** No feature set passed (best +0.0045, t = 0.66). Stacking did not help Logistic Regression (mean -0.002) and helped Gradient Boosting (+0.007, still
below Logistic Regression). The primary inputs and models are kept.

## X3 — Calibration

**Rule.** Platt scaling fitted on out-of-fold training scores is the adopted calibrator; isotonic regression is a comparison.

**Effect.** Expected calibration error 0.328 to 0.016; Brier score 0.177 to 0.052 (constant rate 0.0538); slope 0.69; calibration-in-the-large 0.34 because the
return rate rose from 4.76% to 5.70%. Isotonic fitted worse (slope 0.18). The calibrator must be refit on the latest window.

## X4 — Benchmark, one-time buyers, thresholds, costs

- BG/NBD (Fader, Hardie and Lee, 2005a) averages PR-AUC 0.131 and is behind Logistic Regression in every window.
- A separate one-time-buyer model equals the primary model and recency alone (PR-AUC 0.063, 0.063, 0.066 on the 1 August window).
- H01 is rejected at every lateness percentile from 50 to 95 in the test window (V of 0.051 or less), in training only at 60 to 80. A continuous discount rate gives OR 0.97 per
  10 points (p = 0.58); the Riley et al. (2020) minimum of 5,874 customers is met (13,412).
- Forward validation selects the same tuning settings for all three models.
- Decision curve: the calibrated model beats contacting everyone for voucher costs above about 4% of the margin on a repeat purchase; contacting the top 10% pays if the
  cost is below 16.4%. No cost figure is invented; the seller supplies it.

## X5 — Refined models aimed at the recency-frequency ranking (post-hoc)

**Problem.** X1 showed Logistic Regression ahead of the recency-frequency ranking in only 2 of 4 windows.

**Rule (written before the run, `docs/extension_plan.md`).** Candidates: R1 splines for recency and log frequency; R2 R1 plus a recency-by-repeat
interaction; R3 Gradient Boosting monotone in recency and frequency. In each window the model with the best training cross-validated PR-AUC among
{primary LR, R1, R2, R3} is selected. Claim allowed only if it is ahead of the ranking in at least 3 of 4 windows and the pooled 95% bootstrap interval is above 0.

**Effect.** The refined models won cross-validation in three windows but scored lower than the primary LR on every test window. The selected model was
ahead of the ranking in 1 of 4 (mean -0.004). Rule not met. Primary LR against the ranking over four windows: +0.003 (95% interval -0.001 to 0.008),
level. A first run had a spline extrapolation defect (47% of test customers beyond the training recency range); it was corrected and both runs are recorded.

### References added for the extensions
Fader, P. S., Hardie, B. G. S., & Lee, K. L. (2005a). "Counting your customers" the easy way: An alternative to the Pareto/NBD model. *Marketing Science, 24*(2), 275-284. https://doi.org/10.1287/mksc.1040.0098
Nadeau, C., & Bengio, Y. (2003). Inference for the generalization error. *Machine Learning, 52*(3), 239-281. https://doi.org/10.1023/A:1024068626366
Niculescu-Mizil, A., & Caruana, R. (2005). Predicting good probabilities with supervised learning. *Proceedings of the 22nd International Conference on Machine Learning*, 625-632. https://doi.org/10.1145/1102351.1102430
Vickers, A. J., & Elkin, E. B. (2006). Decision curve analysis: A novel method for evaluating prediction models. *Medical Decision Making, 26*(6), 565-574. https://doi.org/10.1177/0272989X06295361
(The existing Fader et al. entry on RFM and customer lifetime value is now cited as 2005b.)
