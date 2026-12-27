"""
STEP 0 — Privacy cleaning (RA 10173, Data Privacy Act of 2012)

Input : data/raw/Completed_order.csv   (raw TikTok Shop export; NEVER share)
Output: data/processed/orders_step0.csv (de-identified; safe to use for EDA)
        outputs/tables/step0_column_log.csv (which columns were kept / dropped / coded)

What this script does, in order:
  1. Reads every column as text (dtype=str) so nothing is silently converted.
  2. Strips stray tabs/spaces from every cell (the export contains them).
  3. Drops columns that directly identify a person (name, phone, address, tax info)
     and columns that can be used to trace a person (tracking number, free-text notes).
  4. Replaces buyer usernames with codes (B00001, ...) and creator handles with codes
     (C001, ...). The username -> code lookup table is NOT saved anywhere.
  5. Checks that no personal data survived, and prints only counts (never values).

Run from the project folder:
    .venv\\Scripts\\python.exe src\\00_privacy_clean.py
"""

from pathlib import Path

import numpy as np
import pandas as pd

RAW_PATH = Path("data/raw/Completed_order.csv")
OUT_PATH = Path("data/processed/orders_step0.csv")
LOG_PATH = Path("outputs/tables/step0_column_log.csv")
TIME_FORMAT = "%m/%d/%Y %I:%M:%S %p"

# --- Columns to drop -------------------------------------------------------
# (a) Required by our privacy rule (RA 10173): direct identifiers.
DIRECT_IDENTIFIERS = [
    "Recipient",
    "Phone #",
    "Detail Address",
    "Additional address information",
    "Barangay",
]
# (b) Extra columns we also drop, and why:
#     Tracking ID          -> can be typed into the courier's website to see the
#                             recipient's name and address.
#     Buyer Message        -> free text; buyers sometimes type names, numbers, addresses.
#     Request Tax Invoice  -> belongs with the Tax Info block.
#     Seller Note,
#     Checked Marked by    -> free text / staff names (both are empty, but dropped to be safe).
#     Warehouse Name       -> may contain the shop's name or address (shop must stay anonymous).
INDIRECT_IDENTIFIERS = [
    "Tracking ID",
    "Buyer Message",
    "Request Tax Invoice",
    "Seller Note",
    "Checked Marked by",
    "Warehouse Name",
]


def clean_text(series: pd.Series) -> pd.Series:
    """Remove tabs/extra spaces; turn empty strings into missing (NaN)."""
    s = series.str.replace("\t", " ", regex=False).str.strip()
    return s.replace("", np.nan)


def make_codes(keys: pd.Series, order: pd.Series, prefix: str, width: int) -> pd.Series:
    """
    Give each distinct key a code like B00001, numbered in order of FIRST appearance
    in time (not alphabetically, so the code reveals nothing about the username).
    Missing keys stay missing.
    """
    first_seen = (
        pd.DataFrame({"key": keys, "order": order})
        .dropna(subset=["key"])
        .sort_values(["order", "key"], kind="mergesort")  # stable -> reproducible
        .drop_duplicates("key")["key"]
    )
    mapping = {k: f"{prefix}{i:0{width}d}" for i, k in enumerate(first_seen, start=1)}
    return keys.map(mapping)


def main() -> None:
    # 1. Read everything as text. utf-8-sig removes the hidden BOM character
    #    that Excel/TikTok sometimes puts before the first column name.
    df = pd.read_csv(RAW_PATH, dtype=str, encoding="utf-8-sig")
    df.columns = df.columns.str.strip()
    n_rows, n_cols = df.shape

    # 2. Strip every cell.
    df = df.apply(clean_text)

    # 3. Decide which columns to drop.
    tax_cols = [c for c in df.columns if c.startswith("Tax Info")]
    drop_cols = DIRECT_IDENTIFIERS + tax_cols + INDIRECT_IDENTIFIERS
    missing = [c for c in drop_cols if c not in df.columns]
    if missing:
        raise KeyError(f"Expected columns not found (check the export): {missing}")

    # Keep the raw usernames in memory ONLY for the leak check at the end.
    raw_usernames = set(df["Buyer Username"].dropna())
    raw_creators = set(df["Creator Handle"].dropna())

    # 4. Pseudonymize. Codes are ordered by when the buyer/creator first appears.
    created = pd.to_datetime(df["Created Time"], format=TIME_FORMAT, errors="coerce")

    df["buyer_code"] = make_codes(df["Buyer Username"], created, "B", 5)

    # Sensitivity-check key: username + municipality. TikTok masks usernames
    # (first letter + *** + rest), so two different buyers can share one masked
    # name; adding the municipality separates most of those collisions.
    pair = df["Buyer Username"] + " | " + df["Municipality"].fillna("?")
    df["buyer_muni_code"] = make_codes(pair, created, "K", 5)

    # Creator handles can be the shop's own account or real people -> code them too.
    df["creator_code"] = make_codes(df["Creator Handle"], created, "C", 3)

    code_sources = ["Buyer Username", "Creator Handle"]
    df = df.drop(columns=drop_cols + code_sources)

    # 5. Leak checks: no dropped column remains, and no cell anywhere still
    #    contains a raw username or creator handle.
    assert not set(drop_cols + code_sources) & set(df.columns), "A sensitive column survived!"
    all_values = set(pd.unique(df.astype(str).to_numpy().ravel()))
    assert not (raw_usernames | raw_creators) & all_values, "A raw username/handle leaked!"
    del raw_usernames, raw_creators

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT_PATH, index=False, encoding="utf-8")

    # Column log for EDA Part 1 ("columns kept / dropped").
    log = (
        [(c, "dropped", "direct identifier") for c in DIRECT_IDENTIFIERS + tax_cols]
        + [(c, "dropped", "indirect identifier / free text") for c in INDIRECT_IDENTIFIERS]
        + [("Buyer Username", "replaced", "buyer_code, buyer_muni_code"),
           ("Creator Handle", "replaced", "creator_code")]
        + [(c, "kept", "") for c in df.columns if not c.endswith("_code")]
    )
    pd.DataFrame(log, columns=["column", "action", "note"]).to_csv(LOG_PATH, index=False)

    # Summary: counts only, never values.
    print(f"Raw file           : {n_rows:,} rows x {n_cols} columns")
    print(f"Dropped            : {len(drop_cols)} columns "
          f"({len(DIRECT_IDENTIFIERS) + len(tax_cols)} direct, {len(INDIRECT_IDENTIFIERS)} indirect)")
    print(f"Replaced with codes: Buyer Username, Creator Handle")
    print(f"Clean file         : {df.shape[0]:,} rows x {df.shape[1]} columns -> {OUT_PATH}")
    print(f"Distinct buyer codes            : {df['buyer_code'].nunique():,}")
    print(f"Distinct username+municipality  : {df['buyer_muni_code'].nunique():,}")
    print(f"Distinct creator codes          : {df['creator_code'].nunique():,}")
    print(f"Rows without username           : {df['buyer_code'].isna().sum():,}")
    print(f"Orders without username         : {df.loc[df['buyer_code'].isna(), 'Order ID'].nunique():,}")
    print(f"Unparseable Created Time        : {created.isna().sum():,}")
    print("Leak checks passed.")


if __name__ == "__main__":
    main()
