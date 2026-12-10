"""Comps Agent (Person 3): finds similar listings and estimates fair value from them.

Pipeline (RAG-style, retrieval -> grounded estimate -> explanation):
  1. embed the target property            (FeatureEmbedder)
  2. retrieve nearest listings            (vector store, location scope ladder: location -> city -> global)
  3. hard-filter (area, bedrooms, type)   and drop the target itself (never leak its own price)
  4. similarity-weighted median of price/sqm -> value, quartile-based range, confidence
  5. build a plain-language explanation with the comps it used
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, Union

import numpy as np
import pandas as pd

from .data import load_corpus
from .embedding import FeatureEmbedder
from .schemas import Comparable, CompsResult, PropertyInput
from .store import make_store
from .valuation import confidence, weighted_quantile


@dataclass
class CompsConfig:
    k: int = 8                      # comps used for the estimate
    min_comps: int = 3              # below this -> "insufficient_comps"
    candidates: int = 80            # fetched from the vector store before hard filters
    area_tolerance: float = 0.35    # +/-35% area
    bedroom_tolerance: int = 1
    weight_power: float = 2.0
    weight_eps: float = 0.25
    range_scale: float = 1.0
    min_halfwidth: float = 0.08
    fair_band: float = 0.10         # |gap| <= 10% => "fair"
    backend: str = "auto"           # auto | numpy | chroma
    target_coverage: float = 0.80   # share of true prices the value range should contain
    calibration_n: int = 400        # leave-one-out samples used to calibrate range width per scope
    half_width_by_scope: dict = field(default_factory=dict)  # filled by calibrate()


class CompsAgent:
    def __init__(self, data_dir: str, corpus: str = "synthetic", config: Optional[CompsConfig] = None):
        self.cfg = config or CompsConfig()
        self.corpus = corpus
        self.df = load_corpus(data_dir, corpus)
        self.embedder = FeatureEmbedder().fit(self.df)
        self.store = make_store(self.cfg.backend if self.cfg.backend != "numpy" else "numpy")
        self.store.add(self.df.property_id.tolist(), self.embedder.transform(self.df), self.df)
        if not self.cfg.half_width_by_scope:
            self.calibrate()

    # ---------------------------------------------------------------- public API
    def calibrate(self, seed: int = 0) -> dict:
        """Leave-one-out pass: value-range half-width per scope = the `target_coverage` quantile of |error|,
        so the range really contains ~80% of true asking prices instead of being a made-up +/-x%."""
        self.cfg.half_width_by_scope = {"_calibrating": 0.0}
        errs: dict = {}
        for pid in self.df.property_id.sample(min(self.cfg.calibration_n, len(self.df)), random_state=seed):
            r = self.run(pid)
            if r.status == "estimated":
                a = float(self.df.loc[self.df.property_id.eq(pid), "asking_price_egp"].iloc[0])
                errs.setdefault(r.scope, []).append(abs(r.estimated_market_value_egp - a) / a)
        allerr = [e for v in errs.values() for e in v]
        fallback = float(np.quantile(allerr, self.cfg.target_coverage)) if allerr else 0.25
        table = {sc: float(np.quantile(v, self.cfg.target_coverage)) if len(v) >= 30 else fallback for sc, v in errs.items()}
        for sc in ("same_location", "same_city", "global"):
            table.setdefault(sc, max(fallback, 0.25) if sc != "same_location" else fallback)
        self.cfg.half_width_by_scope = table
        return table

    def run(self, target: Union[str, dict, PropertyInput]) -> CompsResult:
        prop = self._resolve(target)
        vec = self.embedder.transform(pd.DataFrame([prop.model_dump()]))[0]
        exclude = prop.property_id if prop.property_id in set(self.df.property_id) else None
        warnings: list[str] = []

        chosen, scope = None, "none"
        for scope_name, where in self._scopes(prop):
            hits = self.store.query(vec, self.cfg.candidates, where=where, exclude_id=exclude)
            rows = self._hard_filter(prop, hits)
            if len(rows) >= self.cfg.min_comps:
                chosen, scope = rows[: self.cfg.k], scope_name
                break
            if scope_name == "same_location" and where:
                warnings.append("Fewer than %d comparable listings in the same location; widened the search." % self.cfg.min_comps)
        if chosen is None:
            return CompsResult(status="insufficient_comps", target_property_id=prop.property_id, corpus=self.corpus,
                               scope="none", comps_count=0, warnings=warnings + ["No comparable listings found."],
                               explanation="Not enough similar listings to estimate a fair value.")
        return self._estimate(prop, chosen, scope, warnings)

    def run_state(self, state: dict) -> dict:
        """LangGraph-compatible node: reads state['property'] (dict or property_id), writes state['comps']."""
        res = self.run(state["property"] if "property" in state else state["property_id"])
        return {**state, "comps": res.model_dump()}

    # ---------------------------------------------------------------- internals
    def _resolve(self, target) -> PropertyInput:
        if isinstance(target, PropertyInput):
            return target
        if isinstance(target, str):
            hit = self.df.loc[self.df.property_id.eq(target)]
            if len(hit) != 1:
                raise KeyError(f"property_id {target!r} not found exactly once in the {self.corpus} corpus")
            r = hit.iloc[0]
            d = {k: (None if pd.isna(r[k]) else r[k]) for k in PropertyInput.model_fields if k in r.index}
            d["asking_price_egp"] = float(r.asking_price_egp)
            return PropertyInput(**d)
        return PropertyInput(**{k: v for k, v in target.items() if k in PropertyInput.model_fields})

    def _scopes(self, p: PropertyInput):
        if p.location:
            yield "same_location", {"location": p.location}
        if p.city:
            yield "same_city", {"city": p.city}
        yield "global", None

    def _hard_filter(self, p: PropertyInput, hits):
        out = []
        lo, hi = p.area_sqm * (1 - self.cfg.area_tolerance), p.area_sqm * (1 + self.cfg.area_tolerance)
        for i, d in hits:
            r = self.df.iloc[i]
            if not (lo <= r.area_sqm <= hi) or abs(int(r.bedrooms) - p.bedrooms) > self.cfg.bedroom_tolerance:
                continue
            if p.property_type and pd.notna(r.property_type) and str(r.property_type).lower() != p.property_type.lower():
                continue
            out.append((i, d))
        return out

    def _estimate(self, p: PropertyInput, chosen, scope: str, warnings: list) -> CompsResult:
        idx = [i for i, _ in chosen]
        dist = np.array([d for _, d in chosen])
        rows = self.df.iloc[idx]
        ppsm = rows.asking_price_per_sqm_egp.to_numpy(float)
        w = 1.0 / (dist + self.cfg.weight_eps) ** self.cfg.weight_power
        w = w / w.sum()
        est_ppsm = weighted_quantile(ppsm, w, 0.5)
        half = self.cfg.half_width_by_scope.get(scope, 0.25)
        half = max(half, self.cfg.min_halfwidth)
        lo, hi = est_ppsm * (1 - half), est_ppsm * (1 + half)
        cv = float(np.sqrt(np.cov(ppsm, aweights=w)) / est_ppsm) if len(ppsm) > 1 else 1.0
        score, label = confidence(len(chosen), self.cfg.k, float(dist.mean()), cv, scope)
        est_value = est_ppsm * p.area_sqm

        if scope != "same_location":
            warnings.append(f"Comps come from a wider scope ({scope}); location-specific pricing is not captured.")
        if cv > 0.30:
            warnings.append("Comparable prices are widely dispersed; treat the estimate with caution.")
        if self.corpus == "synthetic":
            warnings.append("Prices are synthetic asking prices, not verified transactions.")
        else:
            warnings.append("Prices are real asking prices, not verified transactions.")

        gap = signal = None
        if p.asking_price_egp:
            gap = (p.asking_price_egp - est_value) / est_value
            if label == "low":  # a low-confidence estimate must not drive a BUY/AVOID-style signal downstream
                warnings.append("Over/undervalued signal withheld because comps confidence is low.")
            else:
                signal = "fair" if abs(gap) <= self.cfg.fair_band else ("overvalued" if gap > 0 else "undervalued")

        comps = [
            Comparable(
                property_id=r.property_id, location=None if pd.isna(r.location) else str(r.location),
                city=None if pd.isna(r.city) else str(r.city), area_sqm=float(r.area_sqm), bedrooms=int(r.bedrooms),
                asking_price_egp=float(r.asking_price_egp), asking_price_per_sqm_egp=round(float(r.asking_price_per_sqm_egp), 2),
                similarity=round(float(1.0 / (1.0 + d)), 3), weight=round(float(wi), 3),
                why=self._why(p, r),
            )
            for (i, d), wi, (_, r) in zip(chosen, w, rows.iterrows())
        ]
        res = CompsResult(
            status="estimated", target_property_id=p.property_id, corpus=self.corpus, scope=scope, comps_count=len(comps),
            estimated_price_per_sqm_egp=round(est_ppsm, 2), estimated_market_value_egp=round(est_value, 0),
            value_range_low_egp=round(lo * p.area_sqm, 0), value_range_high_egp=round(hi * p.area_sqm, 0),
            confidence_score=score, confidence_label=label, asking_price_egp=p.asking_price_egp,
            price_gap_pct=None if gap is None else round(float(gap), 4), valuation_signal=signal,
            comparables=comps, warnings=warnings,
        )
        res.explanation = self._explain(p, res)
        return res

    @staticmethod
    def _why(p: PropertyInput, r) -> str:
        bits = []
        if p.location and pd.notna(r.location) and str(r.location).lower() == p.location.lower():
            bits.append("same location")
        elif p.city and pd.notna(r.city) and str(r.city).lower() == p.city.lower():
            bits.append("same city")
        gap = (r.area_sqm - p.area_sqm) / p.area_sqm
        bits.append("similar size" if abs(gap) <= 0.10 else f"{abs(gap):.0%} {'larger' if gap > 0 else 'smaller'}")
        bd = int(r.bedrooms) - p.bedrooms
        bits.append("same bedrooms" if bd == 0 else f"{abs(bd)} bedroom {'more' if bd > 0 else 'fewer'}")
        if p.finishing_level and pd.notna(r.finishing_level) and str(r.finishing_level).lower() == p.finishing_level.lower():
            bits.append("same finishing")
        return ", ".join(bits)

    def _explain(self, p: PropertyInput, r: CompsResult) -> str:
        where = {"same_location": f"in {p.location}", "same_city": f"in {p.city}", "global": "across the market"}[r.scope]
        s = (f"Based on {r.comps_count} comparable listings {where}, the estimated fair value is "
             f"EGP {r.estimated_market_value_egp:,.0f} (EGP {r.estimated_price_per_sqm_egp:,.0f}/sqm), "
             f"with a likely range of EGP {r.value_range_low_egp:,.0f} - {r.value_range_high_egp:,.0f}. "
             f"Confidence: {r.confidence_label} ({r.confidence_score:.2f}).")
        if r.valuation_signal:
            s += (f" The asking price of EGP {r.asking_price_egp:,.0f} is {abs(r.price_gap_pct):.0%} "
                  f"{'above' if r.price_gap_pct > 0 else 'below'} the comps estimate, so it looks {r.valuation_signal}.")
        return s
