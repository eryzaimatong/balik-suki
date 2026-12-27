# Extension analyses: plan fixed before the extension results were produced

Date written: 10 December 2026. Status of the primary analysis: complete and unchanged (Chapters 3 and 4 of the paper).
These extensions do not replace the primary analysis. They test its weak points and are reported in their own section as a
labeled extension. Every rule below was written before the extension code was run.

## Ground rules

1. The primary results (pre-specified models, cut-offs, test window of 1 August 2026) stay as they are.
2. Every data-dependent choice in an extension is made on training data only. The 1 August test window is scored once per model.
3. Seed 42 everywhere. Nothing is dropped because it looks bad. Weak or negative results are reported as they come out.
4. Anything new is labeled "extension" and is never described as pre-specified.

## Weak points and the planned analysis for each

| Weak point | Analysis | Decision rule fixed in advance |
|---|---|---|
| Scores are not probabilities | E1. Platt scaling and isotonic regression fitted on out-of-fold training predictions. Brier score, log-loss, calibration slope and intercept, expected versus observed rate by decile. | Platt scaling is the adopted calibrator (few returners, so a two-parameter map is safer). Isotonic is reported as a comparison. |
| One split only | E2. Rolling-origin evaluation. Test cutoffs 1 May, 1 June, 1 July and 1 August 2026; each model is trained at the cutoff 90 days earlier (1 Feb, 1 Mar, 1 Apr, 1 May) and re-tuned on that training table only. Thresholds (T5) are recomputed at each training cutoff. | Report mean and range of PR-AUC and top-decile lift across the four windows. A model "wins" only if it is ahead in at least 3 of 4 windows. |
| Modest performance | E3. Candidate features known before the cutoff: gap features, counts in the last 30 and 60 days, first-order value, continuous discount, items per order, processing and delivery days. Feature sets Base, Base+Timing, Base+Experience, Base+All. | A set replaces Base only if its repeated cross-validated PR-AUC (5 folds, 3 repeats) is higher by at least 0.005 and the paired fold difference is more than 2 standard errors. The winner is then confirmed by forward validation (fit on the 1 Feb table, score the 1 May table). Test window scored once. The rule is applied to the Logistic Regression (the primary headline model); Gradient Boosting is a cross-check. The regularization strength C is chosen from {0.01, 0.1, 1} inside each set. |
| Modest performance | E4. BG/NBD (Fader, Hardie & Lee, 2005), the standard repeat-purchase benchmark, fitted by maximum likelihood on the training window; score = expected purchases in the next 90 days. | Reported as a benchmark, not as a replacement. |
| Small edge, none for new customers | E5. Test customers split into returning (in the training table) and new (first purchase since the training cutoff), with paired bootstrap intervals for each group. | Report all groups whatever the sign. |
| Small edge, none for new customers | E6. Separate one-time-buyer model: logistic regression on first-purchase experience (delivery, processing, pre-order, discount, region, LIVE, order value, recency). Trained on one-time buyers only. | Compared with recency alone and with the base rate on one-time buyers of the test window. |
| Thresholds without a published standard | E7. Lateness percentile from 50 to 95 for H01 and H02; high-discount cut-off at the 25th to 75th percentile for H06; continuous discount rate in the inferential logit; minimum sample size by Riley et al. (2020) criteria computed from this data. | Report which decisions change. No threshold is changed in the primary analysis. |
| Random-fold tuning | E8. Forward validation of the tuning grids: fit on the 1 Feb table, score the 1 May table. | Report whether the selected settings and the model ranking agree with the random-fold choice. |
| F1 cut-off ignores costs | E9. Decision-curve analysis (Vickers and Elkin, 2006) on calibrated scores, plus a top-k table (5, 10, 20 percent) with intervals and the break-even voucher cost as a share of margin per repeat order. | No cost figure is invented. The seller supplies the real voucher cost and margin. |

## Addition made after the first extension results (E1 to E9) were produced

Written on 10 December 2026, before the code for E10 was run. E1 to E9 showed that extra inputs add almost nothing, so the next
remedy for modest performance is more training events, not more inputs.

| Weak point | Analysis | Decision rule fixed in advance |
|---|---|---|
| Few returners to learn from | E10. Stacked snapshots: for a test cutoff, pool the customer tables of every training cutoff whose 90-day labels are fully observed before that test cutoff (1 Feb, 1 Mar, 1 Apr, 1 May for the 1 August test). A customer can appear in several snapshots, so cross-validation is grouped by customer. Logistic Regression and Gradient Boosting, tuned on the pooled table only. Windows with at least two snapshots (test cutoffs 1 June, 1 July, 1 August). | The stacked model replaces the single-snapshot model only if its mean PR-AUC over the three windows is higher by at least 0.005 and it is ahead in at least 2 of the 3 windows. |

## Second addition: refined models aimed at the recency-frequency ranking

Written on 10 December 2026, before the code for E11 was run. The rolling windows (E2) showed that Logistic Regression is ahead of the
no-model recency-frequency ranking in only 2 of 4 windows. Because this analysis was designed after that result was seen, it is reported as a
post-hoc extension, every candidate and every window is reported, and the primary analysis is not changed.

Reason for the candidates. The ranking orders customers by frequency and then by exact recency. The primary Logistic Regression enters recency
as one straight-line term, although the Box-Tidwell check rejected linearity of recency (p < 0.001), and it does not let the effect of recency
differ between one-time and repeat buyers (E6 showed that these groups behave differently). Each candidate addresses one of these points.

| Candidate | Definition | Tuning (training table only) |
|---|---|---|
| R1. Logistic Regression with flexible recency and frequency | The 18 inputs, with recency and log frequency each expanded into a cubic spline (5 knots at quantiles) | C from {0.01, 0.1, 1, 10} |
| R2. R1 plus a recency-by-repeat interaction | R1, with the recency spline also multiplied by an indicator of two or more occasions | C from {0.01, 0.1, 1, 10} |
| R3. Monotone Gradient Boosting | Gradient Boosting on the 18 inputs, constrained so that the score cannot rise with recency or fall with frequency | Primary GB grid |

Selection rule. For each of the four rolling windows, the refined model is the one of {primary Logistic Regression, R1, R2, R3} with the highest
5-fold cross-validated PR-AUC on that window's training table (the same folds as the primary tuning). The test windows are not used in selection.

Decision rule for the claim. The paper will say that the refined model is ahead of the recency-frequency ranking only if (a) it is ahead in at
least 3 of the 4 windows and (b) the 95% bootstrap interval of its mean PR-AUC difference over the four windows (customers resampled within each
window, 1,000 resamples, seed 42) lies above 0. Otherwise the paper will say the two are level. The four test windows were already seen in E2 and
overlap in time, so even a passing result is weaker evidence than a new hold-out window, and the paper will say so.

Correction after the first E11 run (same day). The first run let the splines continue in a straight line beyond the last knot. Because each
test table is built three months after its training table, 47% of test customers had a recency longer than any in the training table, and the
extended spline gave them extreme scores (test PR-AUC near the no-skill level for R1 and R2). The splines were changed to stay flat beyond the
outer knots, which is how the primary model's inputs behave at the edges: a customer silent for 270 days is treated like one silent for the longest
training recency. The candidates, the selection rule and the decision rule were not changed. Both runs are reported.

## What cannot be fixed by analysis

One shop and one year of data. The paper states this scope. It is repeated in the limitations section and not hidden.
