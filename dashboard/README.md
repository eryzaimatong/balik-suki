# BALIK-SUKI Customer Return Dashboard

`BALIK-SUKI_Dashboard.html` is a single file for the shop owner. Open it in Chrome or Edge, then drop in the
Completed Orders export (CSV or Excel) from the TikTok Shop Seller Center. No installation or internet connection is
needed.

## What it does

The page repeats the study's procedure (Chapters 3 to 5) on the uploaded file:

1. **Privacy cleaning.** It drops names, phone numbers, addresses, tax information, tracking numbers and free-text
   notes as soon as the file is read, and replaces usernames with codes (B00001, ...).
2. **Orders and purchase occasions.** It combines order lines into orders and treats orders within 3 hours as one
   shopping trip.
3. **Customer records.** It builds one record per customer at each cutoff, using only what was known at that date.
4. **Repeat value and timing.** It shows how much of the net sales comes from customers who bought more than once, and
   how many days new customers take to buy a second time (descriptive; no hypothesis test).
5. **Segments.** RFM analysis with K-Means (k = 3) groups customers into repeat, recent one-time and lapsed one-time
   buyers.
6. **Factor tests.** It runs chi-square tests of the eight factors, with the Bonferroni correction and Cramér's V.
7. **Model check.** A logistic regression learns from the earlier window and is tested on the later window against
   the no-model recency-frequency ranking, the simple rule and random choice. The same check is repeated on every
   earlier month the file allows (up to four windows, as in Section 4.10), with the mean gain over the ranking and a
   paired bootstrap interval. The verdict uses the study's bar for a meaningful PR-AUC gain (0.005).
8. **Chance of buying again.** Platt scaling turns the score into a chance. It is fitted on out-of-fold scores and
   checked on the later window (top 10 percent and overall), then refitted on the latest complete 90 days for the lists.
9. **Has the shop changed?** Shares of customers at the two cutoffs (return rate, segments, pre-order, LIVE, cash on
   delivery, lateness, discount, returns). A change of 10 points or more is marked.
10. **Lists for this month.** These are the invite list (top 10 percent by score), the second-order prompt, the
    pre-order updates and the lapsed buyers. Each list keeps its own random 10 percent hold-out group, so the effect of
    contacting customers can be measured. A voucher planner takes the cost of a voucher and the profit on a repeat
    purchase and lists the customers whose chance is above cost ÷ profit.
11. **Did the earlier contacts work?** After a newer export is uploaded, earlier downloaded lists can be added. For
    each list, the page compares how often the Contact and Hold-out groups started a new shopping trip within 90 days of
    the list date, with a 95% interval for the difference. Customers are matched by their latest order ID.

## Privacy

- The page carries a Content Security Policy that blocks every network request, so the file cannot leave the
  computer.
- The downloaded lists contain customer codes and order IDs only. They contain no names, usernames, phone numbers or
  addresses.

## Files

| File | Purpose |
|---|---|
| `BALIK-SUKI_Dashboard.html` | The finished page (built; send this file) |
| `src/engine.js` | The analysis, the same steps as `src/modeling.py` and the notebooks |
| `src/app.html` | Page layout and charts |
| `build.js` | Combines the two into the finished page: `node dashboard/build.js` |
| `test/check_engine.js` | Runs the engine on an export and compares it with the study: `node dashboard/test/check_engine.js data/raw/Completed_order.csv` |

## Verification

On the study's export, the engine reproduces the study's results:

- 13,412 training and 15,971 test customers (638 and 910 returners);
- the three segments (18.4, 34.8 and 46.8 percent; return rates 10.2/12.9, 4.5/6.6 and 2.8/3.9 percent);
- all eight chi-square statistics;
- Logistic Regression PR-AUC 0.160 and ROC-AUC 0.657, with top-decile lift 2.88;
- the rule-based baseline (2 or more trips within 60 days; F1 0.188);
- the rolling windows of Table 9 for 1 May, 1 June and 1 August (Logistic Regression 0.156, 0.144 and 0.160; ranking
  0.146, 0.150 and 0.146; rule 0.063, 0.079 and 0.084). For 1 July the dashboard gives 0.152 against 0.148 in Table 9,
  because the dashboard keeps the study's setting C = 0.01 in every window (the deployment setting), while Table 9
  re-tuned C in each window. With C fixed, the mean gain over the ranking is 0.004, below the 0.005 bar, so the
  dashboard also reads the two as about level;
- the calibration check: top 10 percent predicted 16.8 percent against 16.4 percent observed (16.9 percent in the
  study, whose folds were drawn by scikit-learn).

Downloaded lists carry the customer code, the latest order ID, the chance, the score and the list date only.
