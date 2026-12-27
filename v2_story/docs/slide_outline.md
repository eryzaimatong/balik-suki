# BALIK-SUKI EDA Presentation, Story Version: Slide Outline

Source: Chapter 4 of the research paper (`docs/BALIK-SUKI_Research_Paper_Final.docx`). Every number below is recomputed in `notebooks/story_eda.ipynb` and checked against Chapter 4 (`outputs/tables/story_checks_vs_chapter4.csv`, 31 values, all agree).

Rules followed: findings only (no model thresholds or modeling decisions); every title states the takeaway of its chart; no "Decision" boxes.

| # | Slide title (takeaway) | Chart | Key bullets |
|---|---|---|---|
| 1 | Balik-Suki: what brings a TikTok Shop customer back? | None (three headline numbers) | 29,944 orders, 21,883 customers, 12 months; team and course |
| 2 | TikTok Shop seller numbers jumped 117% in six months, so keeping a suki matters | None (three stat cards) | A suki is a regular customer; seller growth (Newsbytes.PH, 2026; BusinessWorld, 2026); one seller's completed orders, Nov 2025 to Oct 2026; the question: who comes back within 90 days? |
| 3 | Fewer than 0.5% of orders were set aside: 37,596 export rows became 21,883 customers | `s03_data_funnel.png` | 18 identifying fields removed first (RA 10173); no duplicates, no negative delivery times; cash-on-delivery "paid" time records delivery, so it is not used |
| 4 | The typical order is one item worth about PHP 200 | `s04_order_amount.png` | Median PHP 199.75; middle half PHP 179 to 246; 80.2% hold one item; 1.7% exceed PHP 600 |
| 5 | Most orders are pre-ordered, sold through LIVE and paid in cash on delivery | `s05_order_profile.png` | 90.5% discounted (rates cluster near 26% and 22%); 66.0% pre-orders; 86.4% delivered within Luzon |
| 6 | Daily orders swung 4.3-fold in one year, from 131 in December to 31 in May | `s06_daily_volume.png` | Recovery from August (98 a day); nine of twelve double-day sales beat the median day; one year cannot show seasonality |
| 7 | Pre-orders fell from 99% to 12% of orders, and LIVE selling to a low of 41% | `s07_order_mix.png` | LIVE 85.5% (Nov) to 40.6% (May); pre-orders rose again to 53% in August; COD 72% to 51%; a February buyer and a July buyer met a different shop |
| 8 | Delivery to Mindanao takes 5.7 times longer than to Metro Manila | `s08_delivery_by_region.png` | Median 1.05 vs 5.95 days; 86.4% of orders go within Luzon; pre-orders ship in 24.5 h vs 16.7 h |
| 9 | Four in five customers shop only once; only 20.1% make a second purchase | `s09_occasions_per_customer.png` | 28,564 purchase occasions, 6,681 repeats; an occasion groups orders within 3 hours; 1 to 5% of a month's new customers buy again in any later month |
| 10 | 28.5% of customers with 4+ purchases came back, versus 3.5% of those with one | `s10_return_by_recency_frequency.png` | Bought in last 30 days 10.5% vs 3.0% at 121 to 180 days; average 4.8%; recency and frequency overlap, so these are patterns, not causes |
| 11 | Most repeat purchases come quickly: median 19 days, and 80% within 90 days | `s11_days_to_return.png` | 58.9% within 30 days; 80.1% within 90 (74.1% with full follow-up); the first three months are the window to win a suki back |
| 12 | Suki are rare, quick to decide, and shaped by a shop that kept changing | None (four finding cards) | PHP 200 typical order; 4.3x volume swing and 99% to 12% pre-orders; 5.7x delivery gap; 28.5% of frequent buyers return. Limits: completed orders only, one year, factor shares partly mark time |

## What was removed from the earlier deck

Decision boxes, EPV, K-Means transforms, class weights, the 75th-percentile lateness thresholds (T5), the high-discount cut-off, the T6 baseline rule, study-window and cutoff slides, and the cutoff-date charts. They remain in the original notebooks and deck.
