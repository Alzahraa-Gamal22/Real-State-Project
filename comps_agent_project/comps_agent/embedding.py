"""Property -> vector. Weighted structured-feature embedding (numeric z-scores + one-hot categoricals).

Weighted so that squared L2 distance is a weighted "how different are these two properties" score.
Unknown categoricals become all-zeros (no match credit, no mismatch penalty); unknown numerics become 0
(= corpus mean after z-scoring).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

# (column, weight, transform)
NUMERIC = [
    ("area_sqm", 1.6, "log"),
    ("bedrooms", 1.2, None),
    ("bathrooms", 0.5, None),
    ("floor_level", 0.3, None),
    ("property_age_years", 0.6, None),
]
CATEGORICAL = [
    ("location", 2.2),
    ("city", 1.0),
    ("property_type", 1.4),
    ("finishing_level", 0.8),
    ("view", 0.3),
    ("seller_type", 0.1),
]


class FeatureEmbedder:
    def fit(self, df: pd.DataFrame) -> "FeatureEmbedder":
        self.num_ = []
        for col, w, tf in NUMERIC:
            s = self._num(df[col], tf)
            if s.notna().sum() < 2:
                continue
            sd = float(s.std()) or 1.0
            self.num_.append((col, w, tf, float(s.mean()), sd))
        self.cat_ = []
        for col, w in CATEGORICAL:
            s = df[col].astype("string").str.strip().str.lower()
            cats = sorted(s.dropna().unique().tolist())
            if len(cats) >= 1:
                self.cat_.append((col, w, cats))
        self.dim_ = len(self.num_) + sum(len(c) for _, _, c in self.cat_)
        return self

    @staticmethod
    def _num(s: pd.Series, tf):
        s = pd.to_numeric(s, errors="coerce")
        return np.log(s.where(s > 0)) if tf == "log" else s

    def transform(self, df: pd.DataFrame) -> np.ndarray:
        n = len(df)
        parts = []
        for col, w, tf, mu, sd in self.num_:
            z = ((self._num(df[col], tf) - mu) / sd).fillna(0.0).to_numpy(dtype=np.float32)
            parts.append((w * z)[:, None])
        for col, w, cats in self.cat_:
            s = df[col].astype("string").str.strip().str.lower()
            m = np.zeros((n, len(cats)), dtype=np.float32)
            idx = {c: i for i, c in enumerate(cats)}
            for r, v in enumerate(s.to_numpy(dtype=object)):
                if pd.notna(v) and v in idx:  # skips NA
                    m[r, idx[v]] = w / np.sqrt(2.0)  # so a full mismatch costs exactly w^2
            parts.append(m)
        return np.hstack(parts).astype(np.float32)
