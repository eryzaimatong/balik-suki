# BALIK-SUKI Modeling Phase: Results for Team Review

Status: modeling complete, **not yet written into the paper or slides**. Every number below comes from the three notebooks listed in Section 3 and the tables they save in `outputs/tables/model_*.csv`. Observed results, interpretations and assumptions are labeled separately.

---

## 1. Research objective alignment

| Objective (Chapter 1) | Method used | Answered? | Main result |
|---|---|---|---|
| 1. Describe customers (RFM, fulfillment, order type, channel, payment, region) | Descriptive statistics, training window | Fully | Median customer: 1 occasion, PHP 199.75, last purchase 102 days before the cutoff; 91.0% pre-order and 77.8% LIVE on the last occasion |
| 2. Segments via RFM + K-Means and their repeat rates | K-Means, k = 2 to 8, silhouette, 5% size rule | Fully, with weak structure | k = 3; repeat buyers return at 10.2%, recent one-time buyers 4.5%, lapsed one-time buyers 2.8% (same order in the test window) |
| 3. Association of 8 factors with repeat purchase (H₀₁–H₀₈) | Chi-square, Bonferroni α = 0.00625, Cramér's V | Fully | 5 of 8 null hypotheses rejected, but **no factor reaches V ≥ 0.10**; none is "meaningfully associated" by the study's own rule |
| 4. LR and RF vs. baseline (H₀₉, H₀₁₀) | Time-based validation, paired bootstrap | Fully | Both reject H₀. LR test PR-AUC 0.160 vs. baseline 0.084 (no-skill 0.057) |
| 5. Strongest predictors (H₀₁₁) | Unregularized logistic regression (Wald), permutation importance | Fully | Frequency and recency dominate; pre-order is the only factor that stays significant after Bonferroni |
| 6. Retention recommendations | Not modeled; prescriptive | Pending | To be written from objectives 2 to 5 after review |

## 2. Dataset assessment

**Observed.**
- **Units.** Training window: 13,412 customers, 638 returners (4.76%). Test window: 15,971 customers, 910 returners (5.70%). Both match Chapter 4 exactly, and so does the baseline's training precision and recall (15.9% and 23.2%).
- **Imbalance.** About 1 in 20 customers returns, so accuracy is not reported. PR-AUC is the main metric, and the models use balanced class weights.
- **Leakage guards added in this phase.** Some orders created before a cutoff were shipped, delivered or returned after it. In the training window this is 13 shipments, 94 deliveries and 5 return flags; in the test window it is 175, 199 and 12. That information did not exist at the cutoff, so the code treats it as unknown:
  - an order is "late" only if its lateness was already visible at the cutoff;
  - a return counts only if the order was delivered before the cutoff.

  Chapter 3 does not state these rules yet.
- **Dataset shift between the windows.**
  - Pre-order on the last occasion fell from 91.0% to 77.1%.
  - The base rate rose from 4.76% to 5.70%.
  - Median recency rose from 102 to 171 days.
- **Censoring at the end of the data.**
  - From 27 to 30 October there are only 5 orders in total, against a median of 128 a day earlier in October. These orders had not yet been completed when the data were exported.
  - Of the test returners, about 6% made their first return on or after 20 October.
  - As a result, some test returners are recorded as non-returners. This lowers the measured precision of every method; it does not favor one method.
- **Redundant inputs.** Because 77% of customers have only one purchase occasion, several inputs nearly duplicate each other:

  | Input | Duplicates | Correlation (r) |
  |---|---|---|
  | Share of late deliveries | Late delivery on the last occasion | 0.96 |
  | Share of LIVE orders | LIVE on the last occasion | 0.96 |
  | Tenure | Recency | 0.90 |

**Data that cannot support part of an objective (unchanged from Chapter 4).**
- Only completed orders are available, so the return factor (H₀₄) is a lower bound.
- Pre-order and LIVE are partly markers of *when* a customer bought.
- Masked usernames may merge some buyers. The username + municipality key is used as a sensitivity check.

## 3. Model development

| Notebook | Contents |
|---|---|
| `notebooks/07_model_part1_tests_and_segments.ipynb` | Customer tables, dataset checks, profile, chi-square tests, K-Means |
| `notebooks/08_model_part2_prediction.ipynb` | Baseline, tuning, cut-offs, test evaluation, bootstrap tests, error analysis, permutation importance |
| `notebooks/09_model_part3_inference_and_sensitivity.ipynb` | VIF, Box-Tidwell, inferential logistic regression, grid-edge check, sensitivity analysis |
| `src/modeling.py` | Customer-level features and target with leakage guards (shared by all three notebooks) |

**Validation design.**
- Every model is tuned, and its probability cut-off fixed, on the training window using stratified 5-fold cross-validation (seed 42).
- Each model is then evaluated **once** on the later test window.
- Preprocessing sits inside the model pipeline, so it is re-estimated on each fold:
  - log(1 + x) for frequency and monetary value;
  - standardization of numeric inputs;
  - region coded as three indicators, with Metro Manila as the reference.

| Model | Grid | Selected | CV PR-AUC (mean ± sd over 5 folds) |
|---|---|---|---|
| Logistic Regression (L2, balanced) | C ∈ {0.01, 0.1, 1, 10} | C = 0.01 | 0.156 ± 0.016 |
| Random Forest (500 trees, √p, balanced per bootstrap) | depth ∈ {none, 10, 20} × leaf ∈ {1, 5, 10, 20} | depth 10, leaf 20 | 0.150 ± 0.020 (train-fold 0.320: overfits) |
| Gradient Boosting (added, not pre-specified) | rate ∈ {0.03, 0.1} × leaves ∈ {7, 15, 31} × leaf ∈ {20, 100} | 0.03, 7, 100 | 0.143 ± 0.019 |

- **Grid-edge check.** Both selected values were at the edge of their grids. Extending the grids, using the training window only, gave:
  - Logistic Regression, C = 0.003: 0.159
  - Random Forest, leaf 100: 0.152

  Both are within one fold standard deviation of the adopted values, so the adopted settings were kept.
- **Probability cut-offs (T7).** Fixed from out-of-fold F1 on the training window: Logistic Regression 0.688, Random Forest 0.583.

## 4. Model evaluation (test window, one pass)

| Method | PR-AUC | ROC-AUC | F1 | Precision | Recall | Flagged | Top-10% precision | Top-10% share of returners |
|---|---|---|---|---|---|---|---|---|
| No-skill reference | 0.057 | 0.500 | | | | | 5.7% | 10% |
| Rule-based baseline (T6) | 0.084 | 0.565 | 0.188 | 21.9% | 16.5% | 684 | | |
| Recency-frequency ranking (no model) | 0.146 | 0.651 | | | | | 15.5% | 27.3% |
| **Logistic Regression** | **0.160** | **0.657** | **0.207** | 19.2% | 22.4% | 1,065 | **16.4%** | **28.8%** |
| Random Forest | 0.145 | 0.619 | 0.200 | 21.3% | 18.8% | 801 | 14.9% | 26.2% |
| Gradient Boosting | 0.139 | 0.624 | 0.193 | 15.4% | 25.8% | 1,525 | 14.9% | 26.2% |

**Paired bootstrap tests** (1,000 resamples of the test customers):

| Test | PR-AUC difference | 5th percentile | Decision | F1 difference (95% interval) |
|---|---|---|---|---|
| H₀₉: LR vs. baseline | +0.076 | 0.063 | Reject H₀ | +0.018 (0.002 to 0.035) |
| H₀₁₀: RF vs. baseline | +0.061 | 0.049 | Reject H₀ | +0.012 (−0.007 to 0.030) |

**Additional comparisons** (descriptive):

| Comparison | PR-AUC difference | 95% interval |
|---|---|---|
| LR vs. recency-frequency ranking | +0.014 | 0.005 to 0.022 |
| RF vs. recency-frequency ranking | −0.002 | −0.015 to 0.011 |
| RF vs. LR | −0.015 | −0.026 to −0.005 |

**Robustness of the result.**
- Random Forest test PR-AUC varies only from 0.1435 to 0.1442 over five random seeds.
- Under every sensitivity setting, Logistic Regression stays at 2.8 to 3.0 times its own base rate.

**Error analysis (Logistic Regression).**
- **Repeat buyers:** recall 61%.
- **Lapsed one-time buyers:** recall 0%. These buyers are 69% of test customers and include 431 of the 910 returners.
- **Missed returners:** 76.9% of them had only one earlier occasion, and their median recency was 158 days, against 32 days for the returners the model found.
- **By region:** recall is 19% to 24%, and PR-AUC is 0.137 to 0.176 against base rates of 5.1% to 6.0%. There is no evidence that the model serves the Visayas or Mindanao worse than Luzon.
- **Calibration:** the mean predicted probability is 0.385, against an actual return rate of 0.057. Balanced class weights inflate the probabilities, so the scores are valid only for ranking customers.

## 5. Key findings (observed)

1. **Return rate by factor** (training window, Problem 3). Effect sizes are Cramér's V; "p" is the chi-square p-value.

   | Factor | Return rate if Yes | Return rate if No | Effect size and decision | Test window |
   |---|---|---|---|---|
   | (a) Late delivery, last occasion | 3.6% | 5.1% | V = 0.031; reject H₀ | Replicates |
   | (b) Late processing, last occasion | — | — | V = 0.017; fail to reject H₀ (p = 0.046 > 0.00625) | — |
   | (c) Pre-order, last occasion | 4.3% | 9.5% | V = 0.070; reject H₀ | Replicates |
   | (d) Prior return or refund | 7.7% | 4.7% | V = 0.025; reject H₀ | Does not replicate |
   | (e) Cash on delivery, last occasion | 4.4% | 5.6% | V = 0.027; reject H₀ | Replicates |
   | (f) High seller discount, last occasion | 6.4% | 4.3% | V = 0.042; reject H₀ | Does not replicate |
   | (g) LIVE, last occasion | 4.7% | 4.9% | V = 0.003; fail to reject H₀ | — |
   | (h) Region group | — | — | Fail to reject H₀ (p = 0.845) | — |

   - The largest V under any sensitivity setting is 0.07.
2. **Adjusted associations** (Problem 5). This is an unregularized logistic regression with 18 parameters and an events-per-variable (EPV) of 35.4. Likelihood-ratio χ² = 369.3, df = 18, p < 0.001; McFadden pseudo-R² = 0.072.

   | Predictor | Adjusted odds ratio (95% CI) | Notes |
   |---|---|---|
   | Frequency | 9.41 per unit of log(1 + frequency) | Equal to about 2.5 times the odds for a second occasion compared with one |
   | Recency 31–60 days (reference 0–30) | 0.60 | |
   | Recency 121–180 days (reference 0–30) | 0.37 | |
   | Pre-order, last occasion | 0.64 (0.50 to 0.81) | Significant after Bonferroni |
   | Cash on delivery, last occasion | 0.84 (0.71 to 1.00) | p = 0.049; not significant after Bonferroni |

   - Late delivery, prior return, high discount, LIVE, creator and region are **not significant** once recency and frequency are held constant.
3. **Bivariate and adjusted results disagree for three factors.** Late delivery, prior return and high discount are associated with repeat purchase in the chi-square tests, but not in the adjusted model. These factors are correlated with recency and frequency; for example, high discount and recency have r = −0.54.
4. **Permutation importance.** Frequency and recency carry almost all the predictive signal:

   | Input | Drop in test PR-AUC when shuffled |
   |---|---|
   | Frequency | 0.071 |
   | Recency | 0.053 |
   | Every other input | 0.004 or less |

5. **Segments.** K-Means with k = 3 has a silhouette of 0.470, which is weak structure. The segments are very stable: the adjusted Rand index (ARI) is at least 0.997 across seeds, with a bootstrap median of 0.994.

   | Segment | Share of training customers | Return rate, training | Return rate, test |
   |---|---|---|---|
   | Repeat buyers | 18.4% | 10.2% | 12.9% |
   | Recent one-time buyers | 34.8% | 4.5% | 6.6% |
   | Lapsed one-time buyers | 46.8% | 2.8% | 3.9% |

   - Segment and return are associated: Cramér's V = 0.126 in the training window and 0.139 in the test window.

## 6. Interpretation (our reading, for the team to confirm)

- **Problem 4 is answered "yes, but modestly".** Both models beat the pre-registered baseline. However, the baseline outputs only yes or no, which makes the PR-AUC comparison lenient.
  - Against a no-model recency-frequency ranking, Logistic Regression is still better (+0.014), but Random Forest is not.
  - The simplest model is the best one, which is consistent with weak, mostly monotone signals.
- **Who returns is mostly explained by how often and how recently a customer bought.**
  - The fulfillment, payment, discount, channel and region factors add almost nothing to prediction.
  - None of these factors meets the study's own threshold for a meaningful association.
  - This is a substantive finding, not a failure: on this data, the experience factors that the seller can observe do not separate returners from non-returners.
- **Pre-order is the one factor that survives adjustment.** It must be read with the Chapter 4 caution: pre-order share collapsed over the year, so the factor partly marks *when* a customer bought. It is an association, not evidence that pre-orders discourage return.
- **What it means for the seller.** Contacting the top 10% of customers by score (about 1,600 people) reaches 29% of the customers who will return, at 2.9 times the hit rate of contacting customers at random. A simple ranking by frequency and recency reaches 27%. Most of the practical value can be obtained without a model.

## 7. Limitations

- **Censoring.** The test labels are partly censored at the end of October.
- **One shop and one year.** Seasonality cannot be separated from trend.
- **Dataset shift** between the windows, especially the decline in pre-orders.
- **Completed orders only.** Returns and cancellations are under-observed.
- **Masked usernames.** About 1.6% of keys may merge two buyers. The results hold with the username + municipality key.
- **Uncalibrated probabilities.** The scores can be used only to rank customers.
- **Partly shared selection.** The k for K-Means, the elbow candidates, and the VIF removal order (which protects the RFM core) involve stated judgments. They are documented in the notebooks and should be confirmed by the team.
- **Reused test window.** The sensitivity analyses reuse the test window. They are robustness checks, not new tests.
- **Weak model fit.** McFadden pseudo-R² is 0.072. Most of the variation in who returns is not explained by the available data.

## 8. Recommendations before writing

1. **Decisions confirmed by the team (4 December 2026).**
   - k = 3, with elbow candidates k = 3 and k = 4.
   - The VIF rule that protects recency, frequency and monetary value.
   - Gradient Boosting and the recency-frequency ranking are reported as additional comparisons, labeled as not pre-specified.
2. **Update Chapter 3 to match what was done.**
   - The leakage guards for late delivery and return.
   - The categorized recency, because recency failed the Box-Tidwell check (p < 0.001).
   - The removal of the two share variables and tenure because of VIF.
3. **Add measurable success criteria to the objectives.** The course outline requires them. One option:
   - Objective 2: silhouette ≥ 0.26, every cluster ≥ 5%, and non-overlapping return-rate confidence intervals (met).
   - Objective 3: V ≥ 0.10 (not met by any factor).
   - Objective 4: the bootstrap lower bound > 0 and F1 above the baseline (met by Logistic Regression; Random Forest's F1 gain has an interval that includes 0).
4. **Close the gap in the course requirements.**
   - The paper needs **at least 15 peer-reviewed studies from 2022 to 2026**. The current reference list has none from that period apart from news articles.
   - The final deck must have **16 to 20 slides**.
5. **Future work.**
   - Obtain the cancelled and returned order exports.
   - Use a longer history so that seasonality can be separated from trend.
   - A probabilistic repeat-purchase model (BG/NBD) was tried on 10 December 2026 (see the update below); it did not beat Logistic Regression.

## Update, 10 December 2026: extension analyses

Ten extension analyses probed the weak points above (notebook 11, `docs/extension_plan.md`). Findings:

1. **Rolling windows.** Logistic Regression is the best classifier in 4 of 4 windows, but it is ahead of the recency-frequency ranking in only 2 of 4 (mean gain 0.003). The 0.014 gain in the 1 August window is not stable. A second attempt with refined models (splines, interaction, monotone boosting) did worse on every later window; over four windows LR is level with the ranking (+0.003, 95% interval -0.001 to 0.008).
2. **Performance ceiling.** Extra inputs, stacked snapshots, a one-time-buyer model and BG/NBD did not raise PR-AUC above about 0.15 to 0.16.
3. **Calibration.** Platt scaling gives usable probabilities (Brier 0.052, slope 0.69) that drift when the base rate drifts.
4. **Thresholds.** No conclusion depends on the lateness or discount threshold except the training-window rejection of H01, which the test window rejects at every percentile.
5. **Costs.** A voucher to the top 10% pays if it costs less than 16.4% of the margin on a repeat purchase.

Still on the team: confirm which success criteria were fixed before the results; confirm the seller's voucher cost and margin; one shop and one year remain a scope limit.
