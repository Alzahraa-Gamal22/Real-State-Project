"""Small, deterministic data-access layer for the academic real-estate multi-agent project."""
from pathlib import Path
import pandas as pd

class Dataset:
    def __init__(self, data_dir):
        self.root = Path(data_dir)
        self.tables = {}
        for name in ["listings_master", "financial_inputs", "risk_features", "market_snapshot", "market_index_monthly", "comps_real_clean"]:
            self.tables[name] = pd.read_csv(self.root / f"{name}.csv")
        self._validate_keys()

    def _validate_keys(self):
        L = self.tables["listings_master"]
        if L.property_id.duplicated().any():
            raise ValueError("Duplicate property_id in listings_master.csv")
        ids = set(L.property_id)
        for name in ["financial_inputs", "risk_features"]:
            df = self.tables[name]
            if df.property_id.duplicated().any() or set(df.property_id) != ids:
                raise ValueError(f"{name}.csv must be one-to-one with listings_master on property_id")

    def property_bundle(self, property_id):
        L = self.tables["listings_master"]
        hit = L.loc[L.property_id.eq(property_id)]
        if len(hit) != 1:
            raise KeyError(f"property_id {property_id!r} not found exactly once")
        prop = hit.iloc[0]
        loc = prop.location
        def one(name, key, value):
            x = self.tables[name].loc[self.tables[name][key].eq(value)]
            return None if x.empty else x.iloc[0].to_dict()
        fin = one("financial_inputs", "property_id", property_id)
        risk = one("risk_features", "property_id", property_id)
        snap = one("market_snapshot", "location", loc)
        hist = self.tables["market_index_monthly"].loc[self.tables["market_index_monthly"].location.eq(loc)].sort_values("market_month")
        return {"property": prop.to_dict(), "financial": fin, "risk": risk,
                "market_snapshot": snap, "market_history": hist.to_dict(orient="records")}

    def synthetic_comps(self, property_id, max_comps=5):
        """Select same-location, area +/-30%, bedrooms +/-1 peers; target is always excluded."""
        L = self.tables["listings_master"]
        target_rows = L.loc[L.property_id.eq(property_id)]
        if len(target_rows) != 1:
            raise KeyError(f"property_id {property_id!r} not found exactly once")
        t = target_rows.iloc[0]
        pool = L.loc[L.property_id.ne(property_id)].copy()
        pool = pool.loc[pool.area_sqm.between(t.area_sqm * 0.70, t.area_sqm * 1.30)]
        pool = pool.loc[(pool.bedrooms - t.bedrooms).abs().le(1)]
        pool = pool.loc[pool.location.eq(t.location)]
        pool["area_gap_pct"] = (pool.area_sqm - t.area_sqm).abs() / t.area_sqm
        pool["bedroom_gap"] = (pool.bedrooms - t.bedrooms).abs()
        pool["distance_score"] = pool.area_gap_pct + 0.15 * pool.bedroom_gap
        pool = pool.sort_values(["distance_score", "area_gap_pct"]).head(max_comps)
        if len(pool) < 3:
            return {"status":"insufficient_comps", "comps_count":int(len(pool)), "comparables":pool.to_dict(orient="records"), "estimated_market_value_egp":None}
        # inverse-distance weighted asking price per sqm, then scale by target area
        w = 1.0 / (pool.distance_score.to_numpy() + 0.05)
        ppsm = pool.asking_price_per_sqm_egp.to_numpy(dtype=float)
        estimate = float((w * ppsm).sum() / w.sum() * t.area_sqm)
        return {"status":"estimated", "comps_count":int(len(pool)), "comparables":pool.to_dict(orient="records"),
                "estimated_price_per_sqm_egp":estimate / float(t.area_sqm), "estimated_market_value_egp":estimate,
                "valuation_method":"inverse_distance_weighted_same_location_synthetic_asking_prices"}
