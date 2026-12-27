# BALIK-SUKI — Data Dictionary

Both files are de-identified (Step 0, `src/00_privacy_clean.py`) and must not leave the project folder.
Timestamps are local clock time as recorded in the TikTok Shop export. Money is in Philippine pesos (PHP).

## 1. `data/processed/orders_level.csv` — one row per order (29,944 rows)

Built in EDA Part 1 (`notebooks/01_eda_part1_overview.ipynb`). Order-level fields are taken once per order; item-level fields are summed.

| Column | Type | Definition | Source field(s) |
|---|---|---|---|
| `Order ID` | text (18 digits) | Order identifier | Order ID |
| `buyer_code` | text | Customer code (B00001, …) assigned in order of first purchase; missing for 135 orders without a username | Buyer Username |
| `buyer_muni_code` | text | Code for the pair username + municipality; sensitivity key for masked-username collisions | Buyer Username, Municipality |
| `creator_code` | text | Code (C001, …) of the creator on the order's first line; missing = no creator | Creator Handle |
| `created` | datetime | Order creation time | Created Time |
| `paid` | datetime | Payment time; **not used** for durations (equals delivery time for cash on delivery) | Paid Time |
| `shipped` | datetime | Shipping time | Shipped Time |
| `delivered` | datetime | Delivery time; missing for one order | Delivered Time |
| `order_type` | category | Normal or Pre-order; missing for one order | Normal or Pre-order |
| `payment` | category | Payment method as exported | Payment Method |
| `region` | category | Region label as exported (grouped by `src/features.py: region_group`) | Region |
| `province` | category | Province | Province |
| `municipality` | category | Municipality or city | Municipality |
| `order_amount` | number | Amount paid for the order, after discounts and before refunds | Order Amount |
| `refund_sum` | number | Sum of line refunds (decision D2); missing = no refund | Order Refund Amount |
| `n_lines` | integer | Number of item lines in the order | rows per Order ID |
| `n_items` | integer | Total quantity of items | Quantity (summed) |
| `seller_discount` | number | Seller discount for the order | SKU Seller Discount (summed) |
| `subtotal_before_discount` | number | Item subtotal before discounts | SKU Subtotal Before Discount (summed) |
| `has_return_type` | boolean | True if any line has a return/refund or cancellation flag | Cancelation/Return Type |
| `channels` | text | Channels of the order's lines joined with " + " (e.g., "LIVE + Product cards") | Order Channel |
| `n_channels` | integer | Number of distinct channels in the order | Order Channel |
| `n_creators` | integer | Number of distinct creators in the order | Creator Handle |
| `is_live` | boolean | **D1:** True if at least one line came from LIVE | Order Channel |
| `net_amount` | number | **D2:** `order_amount − refund_sum`, floored at 0 | Order Amount, Order Refund Amount |
| `is_purchase` | boolean | **D3:** True if `order_amount > 0` | Order Amount |

Derived in later notebooks (not stored in the file):
`region_group` (4 groups), `discount_rate` = `seller_discount ÷ subtotal_before_discount`,
processing time = `shipped − created`, delivery time = `delivered − shipped`,
trips (purchase occasions, T1 = 3 hours) from `src/features.py: build_trips`.

## 2. `data/processed/orders_step0.csv` — one row per order line (37,596 rows)

The export after Step 0: 48 columns. The 45 original columns kept are the export's own fields (see `outputs/tables/step0_column_log.csv`
for the full kept / dropped / replaced list). Three columns are added: `buyer_code`, `buyer_muni_code`, `creator_code` (as above).

Removed in Step 0 (never stored): Recipient, Phone #, Detail Address, Additional address information, Barangay, all seven Tax Info fields,
Tracking ID, Buyer Message, Request Tax Invoice, Seller Note, Checked Marked by, Warehouse Name, Buyer Username, Creator Handle.

## 3. Customer-level variables (built per study window)

| Variable | Definition |
|---|---|
| Recency | Days from the customer's last trip before the cutoff to the cutoff |
| Frequency | Number of trips before the cutoff |
| Monetary | Total `net_amount` of purchases before the cutoff |
| Target y | 1 if the customer has at least one trip in [cutoff, cutoff + 90 days); else 0 |

Cutoffs: training 1 May 2026, test 1 August 2026 (`outputs/tables/part5_thresholds.json`).
Lateness and discount thresholds: `outputs/tables/part6_thresholds.json`. Baseline rule: `outputs/tables/part6_t6_baseline.json`.
