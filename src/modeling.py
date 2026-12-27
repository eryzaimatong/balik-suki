"""
Customer-level dataset for the modeling phase (Chapter 3, Sections 3.6 to 3.8, Table 3).

One row per customer per cutoff date:
  * features use only information that was KNOWN before the cutoff (no leakage), and
  * the target is whether the customer starts a new purchase occasion in the N days from the cutoff.

Leakage rules applied here (stricter than a plain "order created before the cutoff" filter):
  * an order counts only if it was created before the cutoff;
  * shipping, delivery and return events that happened ON OR AFTER the cutoff are treated as not yet known;
  * an order is "late" only if its lateness was already visible at the cutoff
    (finished late before the cutoff, or still unfinished and already past the threshold at the cutoff);
  * a return/refund flag counts only for orders delivered before the cutoff (the export has no return date,
    and a return cannot be requested before delivery).
"""

from pathlib import Path
import json

import numpy as np
import pandas as pd

from features import region_group, assign_trips, REGION_GROUP_ORDER

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "outputs" / "tables"

# Model features in the order of Chapter 3, Table 3 (region enters as 3 indicator columns).
NUMERIC = ["recency", "frequency", "monetary", "avg_order_value", "tenure",
           "share_late_delivery", "share_live"]
BINARY = ["late_delivery_last", "late_processing_last", "preorder_last", "prior_return",
          "cod_last", "high_discount_last", "live_last", "creator_order"]
REGION = "region_group"
FACTORS_8 = {  # Problem 3, H01 to H08: factor column -> label
    "late_delivery_last": "(a) Late delivery, last occasion",
    "late_processing_last": "(b) Late processing, last occasion",
    "preorder_last": "(c) Pre-order, last occasion",
    "prior_return": "(d) Prior return or refund",
    "cod_last": "(e) Cash on delivery, last occasion",
    "high_discount_last": "(f) High seller discount, last occasion",
    "live_last": "(g) LIVE, last occasion",
    "region_group": "(h) Region group",
}
LABELS = {
    "recency": "Recency (days)", "frequency": "Frequency (occasions)", "monetary": "Monetary value (PHP)",
    "avg_order_value": "Average order value (PHP)", "tenure": "Tenure (days)",
    "share_late_delivery": "Share of late deliveries", "share_live": "Share of LIVE orders",
    "late_delivery_last": "Late delivery (last occasion)", "late_processing_last": "Late processing (last occasion)",
    "preorder_last": "Pre-order (last occasion)", "prior_return": "Prior return or refund",
    "cod_last": "Cash on delivery (last occasion)", "high_discount_last": "High seller discount (last occasion)",
    "live_last": "LIVE (last occasion)", "creator_order": "Creator order", "region_group": "Region group",
}


def load_thresholds() -> dict:
    """Thresholds fixed in the EDA (Chapter 4). T5 and the discount median are recomputed at full precision
    (the JSON files store rounded values) and checked against the stored values."""
    t5 = json.loads((TABLES / "part5_thresholds.json").read_text())
    t6 = json.loads((TABLES / "part6_thresholds.json").read_text())
    base = json.loads((TABLES / "part6_t6_baseline.json").read_text())
    exact = compute_t5(pd.Timestamp(t5["train_cutoff"]))
    for k in ["T5_delivery_p75_days", "T5_delivery_p90_days", "T5_processing_p75_days", "T5_processing_p90_days"]:
        for g, v in exact[k].items():
            assert abs(v - t6[k][g]) < 1e-3, (k, g)
    assert abs(exact["high_discount_rate_above"] - t6["high_discount_rate_above"]) < 1e-5
    return {**t5, **t6, **exact, "baseline": base}


def compute_t5(train_cutoff: pd.Timestamp, path: Path | None = None) -> dict:
    """T5 and the high-discount cut-off from ALL purchases created before the training cutoff (as in EDA Part 6)."""
    path = path or ROOT / "data/processed/orders_level.csv"
    o = pd.read_csv(path, dtype={"Order ID": str}, parse_dates=["created", "shipped", "delivered"])
    o = o[o["is_purchase"] & (o["created"] < train_cutoff)].copy()
    o["region_group"] = region_group(o["region"])
    proc = (o["shipped"] - o["created"]).dt.total_seconds() / 86400
    deliv = (o["delivered"] - o["shipped"]).dt.total_seconds() / 86400
    rate = o["seller_discount"] / o["subtotal_before_discount"]
    out = {}
    for q in (75, 90):
        out[f"T5_delivery_p{q}_days"] = deliv.groupby(o["region_group"]).quantile(q / 100).to_dict()
        out[f"T5_processing_p{q}_days"] = proc.groupby(o["order_type"]).quantile(q / 100).to_dict()
    out["high_discount_rate_above"] = float(rate.dropna().median())
    return out


def load_purchases(path: Path | None = None) -> pd.DataFrame:
    """De-identified orders -> purchases by identified customers (D3), with region group and durations."""
    path = path or ROOT / "data/processed/orders_level.csv"
    o = pd.read_csv(path, dtype={"Order ID": str}, parse_dates=["created", "shipped", "delivered"])
    p = o[o["is_purchase"] & o["buyer_code"].notna()].copy()
    p["region_group"] = region_group(p["region"])
    p["is_preorder"] = p["order_type"].eq("Pre-order")
    p["is_cod"] = p["payment"].eq("Cash on delivery")
    p["is_creator"] = p["creator_code"].notna()
    p["live"] = p["is_live"].astype(bool)
    p["live_only"] = p["channels"].eq("LIVE")          # sensitivity for D1: mixed orders count as non-LIVE
    return p.sort_values(["buyer_code", "created"]).reset_index(drop=True)


def _late_flags(p: pd.DataFrame, cutoff: pd.Timestamp, thr: dict, pct: str) -> tuple[pd.Series, pd.Series]:
    """Late processing / late delivery, using only what was observable at the cutoff."""
    proc_thr = p["order_type"].map(thr[f"T5_processing_{pct}_days"]).astype(float)       # days
    deliv_thr = p["region_group"].map(thr[f"T5_delivery_{pct}_days"]).astype(float)      # days
    day = pd.Timedelta(days=1)

    shipped_known = p["shipped"].notna() & (p["shipped"] < cutoff)
    proc_done = (p["shipped"] - p["created"]) / day
    proc_open = (cutoff - p["created"]) / day
    late_proc = np.where(shipped_known, proc_done > proc_thr, proc_open > proc_thr)

    deliv_known = p["delivered"].notna() & (p["delivered"] < cutoff)
    deliv_done = (p["delivered"] - p["shipped"]) / day
    deliv_open = (cutoff - p["shipped"]) / day
    late_deliv = np.where(deliv_known, deliv_done > deliv_thr,
                          np.where(shipped_known, deliv_open > deliv_thr, False))
    return pd.Series(late_proc, index=p.index), pd.Series(late_deliv, index=p.index)


def customer_table(purchases: pd.DataFrame, cutoff, thr: dict, n_days: int = 90, t1_hours: float = 3,
                   key: str = "buyer_code", pct: str = "p75", live_col: str = "live") -> pd.DataFrame:
    """One row per customer with >= 1 purchase occasion before `cutoff`; features (Table 3) + target `y`."""
    cutoff = pd.Timestamp(cutoff)
    p = purchases.copy()
    p["trip_no"] = assign_trips(p, t1_hours, key)
    trip_start = p.groupby([key, "trip_no"])["created"].transform("min")

    # ---- Target: a new purchase occasion that STARTS in [cutoff, cutoff + N days)
    in_target = (trip_start >= cutoff) & (trip_start < cutoff + pd.Timedelta(days=n_days))
    returners = set(p.loc[in_target, key])

    # ---- Features: orders created before the cutoff only
    b = p[p["created"] < cutoff].copy()
    b["late_proc"], b["late_deliv"] = _late_flags(b, cutoff, thr, pct)
    b["return_known"] = b["has_return_type"] & b["delivered"].notna() & (b["delivered"] < cutoff)

    g = b.groupby(key)
    trips = b.groupby([key, "trip_no"])["created"].agg(["min", "max"])
    first_trip = trips["min"].groupby(level=0).min()
    last_trip_no = trips["min"].groupby(level=0).idxmax().map(lambda t: t[1])

    cust = pd.DataFrame({            # recency and tenure in whole days, as in the EDA (Section 4.6)
        "recency": (cutoff - trips["min"].groupby(level=0).max()).dt.days,
        "frequency": trips.groupby(level=0).size(),
        "monetary": g["net_amount"].sum(),
        "n_orders": g.size(),
        "tenure": (cutoff - first_trip).dt.days,
        "share_late_delivery": g["late_deliv"].mean(),
        "share_live": g[live_col].mean(),
        "prior_return": g["return_known"].any(),
        "creator_order": g["is_creator"].any(),
    })
    cust["avg_order_value"] = cust["monetary"] / cust["n_orders"]

    # ---- Last purchase occasion (orders before the cutoff only)
    last = b[b["trip_no"].values == b[key].map(last_trip_no).values]
    lg = last.groupby(key)
    rate = lg["seller_discount"].sum() / lg["subtotal_before_discount"].sum().replace(0, np.nan)
    cust["late_delivery_last"] = lg["late_deliv"].any()
    cust["late_processing_last"] = lg["late_proc"].any()
    cust["preorder_last"] = lg["is_preorder"].any()
    cust["cod_last"] = lg["is_cod"].any()
    # 33% of orders sit exactly at the median, so compare with a small tolerance (ratio-of-sums rounding)
    cust["high_discount_last"] = rate.fillna(0) > thr["high_discount_rate_above"] + 1e-9
    cust["live_last"] = lg[live_col].any()
    cust["region_group"] = lg["region_group"].last()          # most recent order's region

    for c in BINARY:
        cust[c] = cust[c].astype(int)
    cust["region_group"] = pd.Categorical(cust["region_group"], categories=REGION_GROUP_ORDER)
    cust["y"] = cust.index.isin(returners).astype(int)
    cust.index.name = "customer"
    return cust


def cutoffs_for(n_days: int, last_date: pd.Timestamp) -> tuple[pd.Timestamp, pd.Timestamp]:
    """T3: test = last date - (N - 1) rounded down to the 1st; training = test - N rounded down to the 1st."""
    test = (last_date - pd.Timedelta(days=n_days - 1)).to_period("M").to_timestamp()
    train = (test - pd.Timedelta(days=n_days)).to_period("M").to_timestamp()
    return train, test


def baseline_rule(df: pd.DataFrame, min_trips: int, max_recency: int) -> np.ndarray:
    """T6: predict a return if the customer has >= min_trips occasions and the last one within max_recency days."""
    return ((df["frequency"] >= min_trips) & (df["recency"] <= max_recency)).astype(int).to_numpy()
