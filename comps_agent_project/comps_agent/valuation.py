"""Pure numeric helpers: weighted quantiles, value range, confidence."""
from __future__ import annotations

import numpy as np


def weighted_quantile(values: np.ndarray, weights: np.ndarray, q: float) -> float:
    order = np.argsort(values)
    v, w = np.asarray(values, float)[order], np.asarray(weights, float)[order]
    cum = (np.cumsum(w) - 0.5 * w) / w.sum()
    return float(np.interp(q, cum, v))


def value_range(ppsm: np.ndarray, weights: np.ndarray, est: float, range_scale: float, min_halfwidth: float):
    """Range in price-per-sqm. Half-width = max(min_halfwidth, range_scale * weighted spread)."""
    lo_q, hi_q = weighted_quantile(ppsm, weights, 0.25), weighted_quantile(ppsm, weights, 0.75)
    spread = (hi_q - lo_q) / 2.0 / est  # relative half-IQR
    half = max(min_halfwidth, range_scale * spread)
    return est * (1 - half), est * (1 + half), half


def confidence(n: int, k_target: int, mean_dist: float, cv: float, scope: str) -> tuple[float, str]:
    count_f = min(n / k_target, 1.0)
    close_f = float(np.clip(1.0 - mean_dist / 3.0, 0, 1))
    disp_f = float(np.clip(1.0 - cv / 0.35, 0, 1))
    scope_f = {"same_location": 1.0, "same_city": 0.7, "global": 0.4}.get(scope, 0.0)
    score = 0.25 * count_f + 0.25 * close_f + 0.35 * disp_f + 0.15 * scope_f
    label = "high" if score >= 0.70 else "medium" if score >= 0.50 else "low"
    return round(float(score), 3), label
