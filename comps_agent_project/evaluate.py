"""Leave-one-out backtest: predict every listing's price from the OTHER listings, compare with its real asking price.

Usage: python evaluate.py [--corpus synthetic|real] [--n 800]
"""
import argparse
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))
from comps_agent import CompsAgent, CompsConfig  # noqa: E402


def baseline_fn():
    spec = importlib.util.spec_from_file_location("comps_engine", ROOT / "data" / "comps_engine.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.estimate_real_comps


def metrics(actual, pred, lo=None, hi=None):
    actual, pred = np.asarray(actual, float), np.asarray(pred, float)
    ape = np.abs(pred - actual) / actual
    out = {"n": len(actual), "MAPE": ape.mean(), "MedAPE": np.median(ape),
           "within10%": (ape <= 0.10).mean(), "within20%": (ape <= 0.20).mean(),
           "bias(median signed err)": np.median((pred - actual) / actual)}
    if lo is not None:
        out["range_coverage"] = float(np.mean((actual >= lo) & (actual <= hi)))
        out["median_range_width"] = float(np.median((hi - lo) / pred))
    return out


def run(corpus: str, n: int, cfg: CompsConfig = None, with_baseline=True, seed=0):
    agent = CompsAgent(ROOT / "data", corpus, cfg)
    ids = agent.df.property_id.sample(min(n, len(agent.df)), random_state=seed).tolist()
    rows = []
    for pid in ids:
        r = agent.run(pid)
        rows.append((pid, r.status, r.estimated_market_value_egp, r.value_range_low_egp, r.value_range_high_egp,
                     r.confidence_label, r.scope))
    res = pd.DataFrame(rows, columns=["property_id", "status", "pred", "lo", "hi", "conf", "scope"])
    res = res.merge(agent.df[["property_id", "asking_price_egp"]], on="property_id")
    ok = res[res.status.eq("estimated")]
    print(f"\n=== {corpus}: coverage of estimates {len(ok)}/{len(res)}")
    print("scopes:", ok.scope.value_counts().to_dict())
    m = metrics(ok.asking_price_egp, ok.pred, ok.lo, ok.hi)
    print({k: round(float(v), 3) for k, v in m.items()})
    print("by confidence label (MedAPE / n):")
    for lab, g in ok.groupby("conf"):
        print(f"  {lab:7s} {np.median(np.abs(g.pred - g.asking_price_egp) / g.asking_price_egp):.3f}  n={len(g)}")
    if with_baseline:
        est = baseline_fn()
        d = agent.df.rename(columns={"location": "location_clean"}).copy()
        d["location_clean"] = d.location_clean.astype("object").where(d.location_clean.notna(), None)
        base = []
        for pid in ids:
            b = est(pid, d)
            base.append(b["estimated_price_egp"])
        bdf = pd.DataFrame({"property_id": ids, "bpred": base}).merge(agent.df[["property_id", "asking_price_egp"]])
        bok = bdf.dropna()
        print(f"baseline (comps_engine.py logic) coverage {len(bok)}/{len(bdf)}:",
              {k: round(float(v), 3) for k, v in metrics(bok.asking_price_egp, bok.bpred).items()})
        # apples-to-apples on the rows both methods answered
        both = ok.merge(bok[["property_id", "bpred"]], on="property_id")
        print("same rows -> mine:", {k: round(float(v), 3) for k, v in metrics(both.asking_price_egp, both.pred).items() if k in ("MAPE", "MedAPE", "within10%", "within20%")})
        print("same rows -> baseline:", {k: round(float(v), 3) for k, v in metrics(both.asking_price_egp, both.bpred).items() if k in ("MAPE", "MedAPE", "within10%", "within20%")})
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", default="both")
    ap.add_argument("--n", type=int, default=800)
    a = ap.parse_args()
    for c in (["synthetic", "real"] if a.corpus == "both" else [a.corpus]):
        run(c, a.n)
