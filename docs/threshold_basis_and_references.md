# Basis and References for EDA Thresholds

Purpose: for each threshold or rule used in the EDA, state what published work supports it, how strong that support is, and what remains unsupported.
Only sources whose bibliographic details were confirmed by a search are listed as verified. Items marked "verify" need the full text checked before they are cited in the paper.

Support levels: **Strong** (peer-reviewed source for the rule itself) · **Partial** (source supports the idea, not the exact value) · **None found** (value is data-driven or conventional; no source located).

## Summary

| Rule | Value | Support | Source status |
|---|---|---|---|
| Chi-square validity | Expected count >= 5 | Partial | Cochran (1954); Kroonenberg & Verbeek (2018) |
| Events per variable (T4) | EPV 35.4 / 50.6 | Partial | Peduzzi et al. (1996) |
| Class imbalance metric | PR-AUC, not accuracy | Strong | Saito & Rehmsmeier (2015) |
| Choosing k for K-Means (T8) | Silhouette (plus elbow) | Strong (silhouette) | Rousseeuw (1987) |
| Box plot construction | Median, quartiles | Strong | Tukey (1977); whiskers differ, see note |
| Lateness depends on delivery expectation | Late delivery delays the next purchase | Partial | Stich et al. (2024), verify |
| Discount depth matters differently by customer type | High discount flag | Partial | Anderson & Simester (2004) |
| Prediction window N = 90 days | 90 days | None found | Practitioner advice: tie to buying cycle; test several horizons |
| Trip window T1 = 3 hours | 3 hours | None found | 30-minute web-session rule is a convention (Catledge & Pitkow, 1995; secondhand, verify) |
| Late = above 75th percentile | 75th percentile | None found | Convention; sensitivity at 90th percentile |
| High discount = above training median | 26.1% | None found | Convention |
| Temporal train/test split (T3) | 1 May / 1 Aug 2026 | None found (peer-reviewed) | Only practitioner guides found |
| T6 baseline rule | 2+ trips, within 60 days | None found | Not yet searched |

## Details

**Chi-square expected counts.** The common rule (at least 80% of cells with expected count >= 5, none below 1) is attributed to Cochran (1954). Secondary sources report that Cochran himself called such thresholds arbitrary and described cases where smaller counts are acceptable. Our rule (every cell >= 5) is stricter than the common version. The first-page content of the 1954 paper was not read; verify the page cited (p. 420 is quoted by a secondary source).
- Cochran, W. G. (1954). Some methods for strengthening the common chi-square tests. *Biometrics, 10*(4), 417–451. https://doi.org/10.2307/3001616
- Kroonenberg, P. M., & Verbeek, A. (2018). The tale of Cochran's rule. *The American Statistician* (volume and pages to verify).

**Events per variable.** Peduzzi et al. (1996) examined EPV of 2 to 25 and found problems below 10. The study did not establish one universal cutoff, and later work (Ogundimu, Altman & Collins, 2016; details to verify) argues the rule is study dependent. Our EPV (35 to 51) exceeds 10 and 20, so the claim "EPV is adequate" is defensible, but "EPV >= 10 is the rule" should not be stated as settled. The "bar of 500 returners" in T4 comes from Chapter 3; its source is not documented here.
- Peduzzi, P., Concato, J., Kemper, E., Holford, T. R., & Feinstein, A. R. (1996). A simulation study of the number of events per variable in logistic regression analysis. *Journal of Clinical Epidemiology, 49*(12), 1373–1379.

**Imbalance and PR-AUC.** Saito and Rehmsmeier show that ROC plots can be misleading on imbalanced data and that precision-recall plots are more informative.
- Saito, T., & Rehmsmeier, M. (2015). The precision-recall plot is more informative than the ROC plot when evaluating binary classifiers on imbalanced datasets. *PLoS ONE, 10*(3), e0118432. https://doi.org/10.1371/journal.pone.0118432

**Choosing k.** The silhouette method compares cluster tightness and separation across values of k.
- Rousseeuw, P. J. (1987). Silhouettes: A graphical aid to the interpretation and validation of cluster analysis. *Journal of Computational and Applied Mathematics, 20*, 53–65. https://doi.org/10.1016/0377-0427(87)90125-7

**Box plots.** Box plots and quartiles follow Tukey (1977), *Exploratory Data Analysis* (Addison-Wesley). Note: Tukey's whiskers reach the furthest point within 1.5 x IQR of the box. Our figures draw whiskers at the 5th and 95th percentiles (stated in the caption). This is an accepted variant but not Tukey's rule, and the caption must keep saying so.

**Late delivery.** Stich et al. (2024, *Journal of Service Research*; details to verify) report that deliveries later than the communicated time lengthen the time until a customer's next purchase. This supports testing lateness as a factor (H08) but defines lateness against a promised delivery time. Our export has no promised date, so T5 uses a relative rule (slower than the 75th percentile of the region group). The 75th percentile has no published support; the 90th percentile sensitivity check is the only protection.

**High discount.** Anderson and Simester (2004) report, in three field studies, that deeper promotions raised future purchases by first-time customers but lowered them for established customers. This supports treating discount depth as a factor with possibly different effects, not the specific median cutoff.
- Anderson, E. T., & Simester, D. I. (2004). Long-run effects of promotion depth on new versus established customers: Three field studies. *Marketing Science*. https://doi.org/10.1287/mksc.1030.0040 (volume and pages to verify).

**Prediction window and cutoffs.** No authoritative study was found that fixes the window length for RFM-based repurchase prediction. Practitioner guidance says to tie the window to the buying cycle and to test several horizons. Our N = 90 is supported by the share of repeat trips it covers (80.1%) and by an N = 60 sensitivity check, not by a published standard. The temporal split follows common practice, but only vendor guides were found; a peer-reviewed source is still needed.

**Trip window.** Grouping orders by time gap resembles web-session timeouts, whose 30-minute convention appears to trace to one 1995 measurement and is not a validated optimum. No academic source was found for grouping e-commerce orders into purchase occasions. T1 = 3 hours is therefore a data-driven choice with a sensitivity check (1.5 h and 6 h give identical returner counts), and should be described that way.

## Gaps to close before the defense

1. Peer-reviewed source for the temporal (time-based) train/test split.
2. Source for the length of the prediction window in repurchase or churn studies.
3. Source for percentile-based lateness (or reword T5 as a data-driven relative rule).
4. Source for the median split on discount depth, or reword it as a data-driven rule.
5. Source for the "bar of 500" returners in T4.
6. Check full text of every item marked "verify".
