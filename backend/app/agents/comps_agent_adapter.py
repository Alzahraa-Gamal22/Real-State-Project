"""Person 3 — Comparable Properties Agent Adapter.

Directly integrates `comps_agent_project/comps_agent` (CompsAgent, FeatureEmbedder,
NumpyStore/ChromaStore, leave-one-out range calibration) and enriches its real corpus
with the standardized Egyptian cities generated in Phase 3 so `same_city` retrieval
works accurately for both real (`REAL-*`, `AQM-*`) and synthetic (`EGP-*`) properties.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Optional

import pandas as pd

from backend.app.core.config import settings
from backend.app.schemas.contracts import ComparablePropertiesOutput, PropertyInput

logger = logging.getLogger(__name__)


def _ensure_comps_package():
    comps_root = settings.COMPS_PROJECT_DIR
    if str(comps_root) not in sys.path:
        sys.path.insert(0, str(comps_root))


class IntegratedCompsAgent:
    """Wraps Person 3's CompsAgent for both Real and Synthetic corpora."""

    def __init__(self, data_dir: Optional[Path] = None):
        _ensure_comps_package()
        from comps_agent import CompsAgent, CompsConfig  # type: ignore

        self.comps_data_dir = Path(data_dir or (settings.COMPS_PROJECT_DIR / "data"))
        # Skip initial calibration on real corpus until city enrichment completes
        self.cfg_real = CompsConfig(calibration_n=120, half_width_by_scope={"_pending": 0.25})
        self.cfg_syn = CompsConfig(calibration_n=120)

        # Build Real corpus CompsAgent and enrich city column from Phase 3 cleaned dataset
        self.real_agent = CompsAgent(str(self.comps_data_dir), corpus="real", config=self.cfg_real)
        self._enrich_real_corpus_cities()

        # Build Synthetic corpus CompsAgent
        self.syn_agent = CompsAgent(str(self.comps_data_dir), corpus="synthetic", config=self.cfg_syn)

    def _enrich_real_corpus_cities(self):
        cleaned_real_path = settings.DATA_PROCESSED_DIR / "real_properties_cleaned.csv"
        if not cleaned_real_path.exists():
            return
        try:
            cleaned = pd.read_csv(cleaned_real_path, usecols=["property_id", "city", "finishing_level"])
            city_map = dict(zip(cleaned["property_id"].astype(str), cleaned["city"]))
            fin_map = dict(zip(cleaned["property_id"].astype(str), cleaned["finishing_level"]))

            df = self.real_agent.df.copy()
            mapped_cities = df["property_id"].astype(str).map(city_map)
            valid_cities = mapped_cities.where(~mapped_cities.isin(["Unspecified", "Greater Cairo / Other"]))
            df["city"] = valid_cities
            df["finishing_level"] = df["property_id"].astype(str).map(fin_map).fillna(df["finishing_level"])

            # Refit embedder & store with enriched city column so `same_city` scope works on real data!
            self.real_agent.df = df
            self.real_agent.embedder = self.real_agent.embedder.fit(df)
            from comps_agent.store import make_store  # type: ignore
            self.real_agent.store = make_store(self.real_agent.cfg.backend if self.real_agent.cfg.backend != "numpy" else "numpy")
            self.real_agent.store.add(df.property_id.tolist(), self.real_agent.embedder.transform(df), df)
            self.real_agent.calibrate()
            logger.info("Enriched CompsAgent real corpus with standardized cities (%d known city rows).", int(df["city"].notna().sum()))
        except Exception as exc:
            logger.warning("Could not enrich real comps corpus cities: %s", exc)

    def find_comparables(self, prop: PropertyInput) -> ComparablePropertiesOutput:
        _ensure_comps_package()
        from comps_agent.schemas import PropertyInput as CompsPropertyInput  # type: ignore

        # Choose corpus: synthetic for EGP-* benchmarks, real for all real/custom listings
        use_syn = prop.is_synthetic or str(prop.listing_id).upper().startswith("EGP-")
        agent = self.syn_agent if use_syn else self.real_agent

        comps_input = CompsPropertyInput(
            property_id=prop.listing_id if prop.listing_id in set(agent.df["property_id"]) else None,
            city=prop.city,
            location=prop.location,
            property_type=prop.property_type,
            area_sqm=prop.area_sqm,
            bedrooms=prop.bedrooms,
            bathrooms=float(prop.bathrooms),
            floor_level=prop.floor_level,
            property_age_years=prop.property_age_years,
            finishing_level=prop.finishing_level if prop.finishing_level != "Unspecified" else None,
            view=prop.view,
            seller_type=prop.seller_type,
            asking_price_egp=prop.asking_price_egp,
        )

        res = agent.run(comps_input)

        # Fallback to synthetic corpus if real corpus yielded insufficient comps
        if res.status == "insufficient_comps" and not use_syn:
            res_syn = self.syn_agent.run(comps_input.model_copy(update={"property_id": None}))
            if res_syn.status == "estimated":
                res = res_syn

        if res.status == "insufficient_comps" or res.estimated_market_value_egp is None:
            return ComparablePropertiesOutput(
                status="insufficient_comps",
                corpus=res.corpus,
                scope="none",
                matched_comps_count=0,
                estimated_fair_market_value_egp=prop.asking_price_egp,
                comp_avg_price_per_sqm_egp=round(prop.asking_price_egp / prop.area_sqm, 2),
                price_discrepancy_pct=0.0,
                comparables_summary=[],
                confidence_score=0.25,
                confidence_label="low",
                explanation=res.explanation,
                warnings=res.warnings,
            )

        # Convert CompsResult.price_gap_pct (ratio e.g. 0.0965) -> percentage (9.65%)
        discrepancy_pct = round((res.price_gap_pct or 0.0) * 100.0, 2)

        comps_list = [
            {
                "comp_id": c.property_id,
                "location": c.location or c.city or "Greater Cairo",
                "city": c.city,
                "area_sqm": c.area_sqm,
                "bedrooms": c.bedrooms,
                "price_egp": c.asking_price_egp,
                "price_per_sqm": c.asking_price_per_sqm_egp,
                "similarity_score": c.similarity,
                "weight": c.weight,
                "why": c.why,
            }
            for c in res.comparables
        ]

        return ComparablePropertiesOutput(
            status=res.status,
            corpus=res.corpus,
            scope=res.scope,
            matched_comps_count=res.comps_count,
            estimated_fair_market_value_egp=float(res.estimated_market_value_egp),
            comp_avg_price_per_sqm_egp=float(res.estimated_price_per_sqm_egp or 0.0),
            value_range_low_egp=res.value_range_low_egp,
            value_range_high_egp=res.value_range_high_egp,
            price_discrepancy_pct=discrepancy_pct,
            valuation_signal=res.valuation_signal,
            comparables_summary=comps_list,
            confidence_score=float(res.confidence_score),
            confidence_label=res.confidence_label,
            explanation=res.explanation,
            warnings=res.warnings,
        )
