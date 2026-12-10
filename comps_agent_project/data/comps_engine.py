"""Transparent leave-one-out Comps baseline for the separate real asking-price track."""
import pandas as pd

def estimate_real_comps(target_property_id, comps_df, max_comps=5):
    required={"property_id","area_sqm","bedrooms","asking_price_egp","asking_price_per_sqm_egp","location_clean"}
    missing=required-set(comps_df.columns)
    if missing: raise ValueError(f"Missing columns: {sorted(missing)}")
    tdf=comps_df.loc[comps_df.property_id.eq(target_property_id)]
    if len(tdf)!=1: raise KeyError(f"Target {target_property_id!r} must occur exactly once")
    t=tdf.iloc[0]
    # Exclude target before any estimation; target asking price is never used below.
    pool=comps_df.loc[comps_df.property_id.ne(target_property_id)].copy()
    pool=pool.loc[pool.area_sqm.between(t.area_sqm*0.70,t.area_sqm*1.30)]
    pool=pool.loc[(pool.bedrooms-t.bedrooms).abs().le(1)]
    same_loc=pool.loc[pool.location_clean.eq(t.location_clean)] if pd.notna(t.location_clean) else pool.iloc[0:0]
    scope="same_location"
    if len(same_loc)>=3:
        pool=same_loc
    else:
        scope="global_fallback_location_unavailable_or_lt3"
    pool=pool.copy()
    pool["area_gap_pct"]=(pool.area_sqm-t.area_sqm).abs()/t.area_sqm
    pool["bedroom_gap"]=(pool.bedrooms-t.bedrooms).abs()
    pool["distance_score"]=pool.area_gap_pct+0.15*pool.bedroom_gap
    pool=pool.sort_values(["distance_score","area_gap_pct"]).head(max_comps)
    if len(pool)<3:
        return {"status":"insufficient_comps","comps_count":int(len(pool)),"scope":scope,"estimated_price_egp":None,"estimated_price_per_sqm_egp":None}
    weights=1.0/(pool.distance_score.to_numpy(dtype=float)+0.05)
    ppsm=pool.asking_price_per_sqm_egp.to_numpy(dtype=float)
    est_ppsm=float((weights*ppsm).sum()/weights.sum())
    return {"status":"estimated","comps_count":int(len(pool)),"scope":scope,
            "estimated_price_per_sqm_egp":est_ppsm,"estimated_price_egp":est_ppsm*float(t.area_sqm),
            "comparables":pool[["property_id","area_sqm","bedrooms","asking_price_per_sqm_egp","location_clean","distance_score"]].to_dict(orient="records"),
            "target_asking_price_used":False}
