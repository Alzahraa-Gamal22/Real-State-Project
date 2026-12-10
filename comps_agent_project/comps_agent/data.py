"""Loading + cleaning of the two corpora into one unified schema.

* synthetic -> data/listings_master.csv  (the table the team's `Dataset` joins on property_id, EGP-xxxxxx)
* real      -> data/comps_real_clean.csv (real asking prices, messy location text, REAL-xxxxxx)
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

SNAPSHOT_YEAR = 2026
UNIFIED_COLS = [
    "property_id", "city", "location", "property_type", "area_sqm", "bedrooms", "bathrooms",
    "floor_level", "property_age_years", "finishing_level", "view", "seller_type",
    "asking_price_egp", "asking_price_per_sqm_egp", "corpus",
]
# Fragments that are scraping artefacts, not real neighbourhoods (found while profiling comps_real_clean.csv)
JUNK_LOCATIONS = {"the heart of", "al", "a prime location", "other neighborhoods in", "unknown", "", "nan"}


def _finalize(df: pd.DataFrame, corpus: str) -> pd.DataFrame:
    df = df.copy()
    df["corpus"] = corpus
    for c in UNIFIED_COLS:
        if c not in df.columns:
            df[c] = np.nan
    df = df[UNIFIED_COLS]
    df = df[(df.area_sqm > 0) & (df.asking_price_egp > 0)]
    df["asking_price_per_sqm_egp"] = df.asking_price_egp / df.area_sqm  # recompute: single source of truth
    return df.reset_index(drop=True)


def load_synthetic(data_dir) -> pd.DataFrame:
    df = pd.read_csv(Path(data_dir) / "listings_master.csv")
    if df.property_id.duplicated().any():
        raise ValueError("Duplicate property_id in listings_master.csv")
    return _finalize(df, "synthetic")


def load_real(data_dir) -> pd.DataFrame:
    df = pd.read_csv(Path(data_dir) / "comps_real_clean.csv")
    n0 = len(df)
    # exact duplicate listings (same everything except id/row) would double-count a comp
    df = df.drop_duplicates(subset=[c for c in df.columns if c not in ("property_id", "source_row")])
    loc = df.location_clean.astype("string").str.strip().str.lower()
    ok = df.location_known.fillna(False) & loc.notna() & ~loc.isin(JUNK_LOCATIONS)
    df["location"] = loc.where(ok)
    df["city"] = np.nan  # real file has no city column
    age = SNAPSHOT_YEAR - df.year_built
    df["property_age_years"] = age.where(df.year_built_flag.eq("ok") & (age >= 0))
    out = _finalize(df, "real")
    out.attrs["dropped_duplicates"] = n0 - len(df)
    return out


def load_corpus(data_dir, corpus: str = "synthetic") -> pd.DataFrame:
    if corpus == "synthetic":
        return load_synthetic(data_dir)
    if corpus == "real":
        return load_real(data_dir)
    raise ValueError("corpus must be 'synthetic' or 'real'")
