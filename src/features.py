"""
Shared definitions used by several notebooks, so every part groups the data the same way.
"""

import pandas as pd

# Region labels in the export -> 4 region groups (Chapter 3, Section 3.6).
# Label variants (verified in EDA Part 3 by the provinces listed under each label):
#   Gitnang Luzon        = Central Luzon (Tagalog name)
#   La Cordillera        = Cordillera
#   Southwestern Tagalog = MIMAROPA (official name under RA 10879; same five provinces)
REGION_GROUP = {
    "Metro Manila": "Metro Manila",
    "Calabarzon": "Rest of Luzon",
    "Central Luzon": "Rest of Luzon",
    "Gitnang Luzon": "Rest of Luzon",
    "Ilocos": "Rest of Luzon",
    "Cagayan Valley": "Rest of Luzon",
    "Cordillera": "Rest of Luzon",
    "La Cordillera": "Rest of Luzon",
    "Bicol": "Rest of Luzon",
    "Mimaropa": "Rest of Luzon",
    "Southwestern Tagalog": "Rest of Luzon",
    "Central Visayas": "Visayas",
    "Western Visayas": "Visayas",
    "Eastern Visayas": "Visayas",
    "Davao": "Mindanao",
    "Northern Mindanao": "Mindanao",
    "Caraga": "Mindanao",
    "Soccsksargen": "Mindanao",
    "Zamboanga Peninsula": "Mindanao",
    "BARMM": "Mindanao",
}
REGION_GROUP_ORDER = ["Metro Manila", "Rest of Luzon", "Visayas", "Mindanao"]


def region_group(region: pd.Series) -> pd.Series:
    """Map region labels to the 4 groups; fail loudly if a new label appears."""
    unknown = set(region.dropna()) - set(REGION_GROUP)
    if unknown:
        raise ValueError(f"Region labels without a group (add them to REGION_GROUP): {unknown}")
    return region.map(REGION_GROUP)


def channel_pattern(channels: pd.Series) -> pd.Series:
    """'LIVE', 'Product cards', 'Videos', or 'Mixed' (order has lines from 2+ channels).
    Descriptive only; for the LIVE factor use is_live_order()."""
    return channels.where(~channels.str.contains("+", regex=False), "Mixed")


# ---- Decisions D1-D3 (see docs/decisions_log.md for the basis) -------------

def is_live_order(channels: pd.Series) -> pd.Series:
    """D1: an order is a LIVE order if at least one of its lines came from LIVE.
    `channels` is the ' + '-joined list of line channels built in EDA Part 1."""
    return channels.str.contains("LIVE", regex=False)


def net_amount(order_amount: pd.Series, refund_sum: pd.Series) -> pd.Series:
    """D2: net amount = Order Amount - (sum of line refunds), floored at 0.
    Refunds are per-line amounts, so they are summed per order (EDA Part 1, 1.3b).
    A refund can slightly exceed the order amount (platform-funded portions);
    the buyer's own spending cannot be negative, so the result is clipped at 0."""
    return (order_amount - refund_sum.fillna(0)).clip(lower=0)


def is_purchase(order_amount: pd.Series) -> pd.Series:
    """D3: a purchase is a completed order with Order Amount > 0.
    Zero-value orders (e.g., free items, replacements) are not purchases."""
    return order_amount > 0


def assign_trips(purchases: pd.DataFrame, t1_hours: float, key: str = "buyer_code") -> pd.Series:
    """Purchase occasion (trip): a customer's orders where each is within T1 hours of the previous one.
    `purchases` must hold only purchases linked to a customer, with a `created` timestamp.
    Returns a trip number per order (1, 2, ... within each customer), aligned to `purchases`' index."""
    p = purchases.sort_values([key, "created"])
    gap = p.groupby(key)["created"].diff()
    new_trip = ~(gap <= pd.Timedelta(hours=t1_hours))      # first order (gap = NaT) also starts a trip
    return new_trip.groupby(p[key]).cumsum().reindex(purchases.index)


def build_trips(purchases: pd.DataFrame, t1_hours: float, key: str = "buyer_code") -> pd.DataFrame:
    """One row per trip: customer, start time, number of orders, total net amount."""
    p = purchases.assign(trip_no=assign_trips(purchases, t1_hours, key))
    return (p.groupby([key, "trip_no"])
             .agg(start=("created", "min"), orders=("Order ID", "size"), net=("net_amount", "sum"))
             .reset_index())
