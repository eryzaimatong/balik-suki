# Measurable Success Criteria for the Specific Objectives

The course outline requires a measurable success criterion for every objective. Each criterion below has three parts:

- a **threshold**;
- the **published basis** for that threshold;
- the **result** from the modeling notebooks, with the location of the evidence.

## Principle for the inferential objectives

For an inferential objective, the criterion is that the analysis is valid and powerful enough to detect an effect of the stated size. It is not that a hypothesis gets rejected. Making rejection the criterion would reward a particular finding, and "fail to reject H₀" is a legitimate answer.

## Criteria by objective

### Objective 1: Describe the customers (Problem 1)

| Criterion | Basis | Result | Met |
|---|---|---|---|
| All eight profile dimensions (recency, frequency, monetary value, fulfillment, order type, channel, payment, region) are summarized for every eligible customer | Scope of Problem 1 (Chapter 1) | All eight summarized for 13,412 training customers (notebook 07, Section 7.2) | Yes |
| Records excluded for missing or invalid values are no more than 5% of orders | Schafer (1999): missing data below about 5% is unlikely to bias results materially | 136 of 29,944 orders excluded (0.45%) | Yes |

### Objective 2: Segment customers with RFM and K-Means (Problem 2)

| Criterion | Basis | Result | Met |
|---|---|---|---|
| Average silhouette is above 0.25, the level below which there is "no substantial structure" | Kaufman & Rousseeuw (1990) | 0.470 (weak structure) | Yes |
| Every cluster holds at least 5% of customers | Pre-specified in Section 3.10.2. A cluster under 5% is too small to act on | Smallest cluster: 18.4% | Yes |
| The segments are stable: median adjusted Rand index of at least 0.80 between the adopted solution and bootstrap refits | Steinley (2004): ARI of 0.80 or more indicates good recovery and 0.90 or more excellent. Schubert (2023) advises against choosing k from the elbow alone | Median 0.994 (minimum 0.970) over 20 resamples; 0.997 or more over 10 seeds | Yes |
| The segments differ in repeat-purchase rate with at least a small effect: Cramér's V of 0.10 or more | Cohen (1988) | V = 0.126 (training), 0.139 (test) | Yes |

### Objective 3: Test the eight factors (Problem 3, H₀₁ to H₀₈)

| Criterion | Basis | Result | Met |
|---|---|---|---|
| Every expected cell count is at least 5 | Cochran (1954) | Smallest expected count: 20.3 | Yes |
| Power of at least 0.80 to detect a small effect (w = 0.10) at the Bonferroni level α = 0.00625 | Cohen (1988): 0.80 is the conventional power | Power above 0.999 for every test. At least 1,278 customers are needed (1,673 for region), and 13,412 are available | Yes |
| Each decision follows the pre-specified rule: reject at α = 0.00625, and call a factor "meaningful" only if V is at least 0.10 | Bonferroni correction. Cohen (1988) | Applied to all eight tests: five rejected, none meaningful | Yes |

**Meaning of the Objective 3 result.** Because power is above 0.999, finding no factor with V of 0.10 or more is informative. A small effect of the size the study looked for would almost certainly have been detected, so its absence is a finding, not a failure of the test.

### Objective 4: Predict repeat purchase within 90 days (Problem 4, H₀₉ and H₀₁₀)

| Criterion | Basis | Result | Met |
|---|---|---|---|
| The 5th percentile of the paired-bootstrap difference in PR-AUC (model minus baseline) is above 0 | Pre-specified in Section 3.11. Saito & Rehmsmeier (2015) | Logistic Regression 0.063; Random Forest 0.049 | Yes (both) |
| Test-window F1 is above the baseline's F1 (0.188) | Pre-specified deployment rule, Section 3.11 | Logistic Regression 0.207; Random Forest 0.200 | Yes (both) |
| At least 10 returners per model parameter in the training window | Peduzzi et al. (1996) | EPV of 35.4 | Yes |
| Top-decile lift above 1, with its 95% bootstrap interval excluding 1. That is, the 10% of customers the model ranks highest return more often than average | Lemmens & Croux (2006) use top-decile lift as a standard churn-model metric | Logistic Regression lift 2.88 (95% interval 2.60 to 3.18) | Yes |
| PR-AUC is reported against each window's own base rate, and ROC-AUC is reported alongside it | Richardson et al. (2024): PR-AUC depends on prevalence | Lift of 2.8 in the test window; ROC-AUC 0.657 | Yes |

**Caution for the paper.** Random Forest meets the deployment rule on its point estimate, but the 95% interval of its F1 gain (−0.007 to 0.030) includes zero. Only Logistic Regression has an F1 gain whose interval excludes zero (0.002 to 0.035), so Logistic Regression is the model recommended for deployment.

### Objective 5: Identify the strongest predictors (Problem 5, H₀₁₁)

| Criterion | Basis | Result | Met |
|---|---|---|---|
| The model assumptions are checked and handled: VIF of 5 or less; linearity of the logit (Box-Tidwell) | James et al. (2013); Hosmer et al. (2013) | Three inputs removed for VIF; recency categorized after Box-Tidwell (p < 0.001) | Yes |
| A predictor is called "strong" only if both hold: (a) its odds-ratio 95% confidence interval excludes 1 at the Bonferroni level, and (b) shuffling it lowers the test PR-AUC by more than twice the standard deviation of that drop | Wald test. Strobl et al. (2007) on permutation importance | Frequency and recency meet both. Pre-order meets (a) only | Yes |

### Objective 6: Retention recommendations

| Criterion | Basis | Result | Met |
|---|---|---|---|
| Every recommendation is traced to a segment or predictor that met its criterion above, and states who acts on it and how it is monitored | Verbeke et al. (2012): retention models should be judged by their use in targeting actions. The course outline asks for a deployment and monitoring plan | To be written in Chapter 5 | Pending |

## Evidence for Objective 5, part (b)

In the Logistic Regression model, the following inputs lower test PR-AUC by more than twice the standard deviation of the drop:

| Input | Mean drop in PR-AUC |
|---|---|
| Frequency | 0.071 |
| Recency | 0.053 |
| Average order value | 0.004 |
| Share of late deliveries | 0.003 |
| Cash on delivery | 0.0015 |

Of these, only frequency and recency also have adjusted odds ratios that are significant at the Bonferroni level, so only they meet both conditions. The lift interval and this check are computed in notebook 08, Section 8.9.
