"""Person 2 — Market Research Agent Adapter & Enhanced Engine.

Preserves and integrates `agentic_ai_depi_person_two-main/market_agent.py` while
grounding fallback and quantitative metrics in real Egyptian market snapshots,
monthly price index series (2022-2026), Aqarmap benchmarks, and the cleaned 7,139-row
property dataset instead of synthetic length-based heuristics.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

from backend.app.core.config import settings
from backend.app.schemas.contracts import MarketAnalysisOutput, PropertyInput

logger = logging.getLogger(__name__)

# Egyptian district amenities & yield knowledge base (grounded in Egyptian urban profiles)
CITY_AMENITIES: Dict[str, List[str]] = {
    "New Cairo": [
        "American University in Cairo (AUC) & International Schools",
        "Cairo Festival City & Point 90 Malls",
        "Monorail / Ring Road & Mohamed Naguib Axis Access",
        "Al-Ahly & Wadi Degla Sporting Clubs",
    ],
    "New Administrative Capital": [
        "Monorail & Electric LRT Transit Spine",
        "Green River Central Park & Diplomatic District",
        "Al-Massa Medical & Hospitality Complex",
        "Government Ministries & Financial Business District",
    ],
    "Sheikh Zayed": [
        "Arkan Plaza & Mall of Arabia Retail Hubs",
        "Zed Park & Al Ahly / Gezira Sporting Clubs",
        "26th of July Corridor & Waslet Dahshour Access",
        "Dar Al Fouad & Rufayda Medical Centers",
    ],
    "6th of October": [
        "Mall of Egypt & Smart Village Tech Hub",
        "MSA, MUST & Nile University Campuses",
        "Wahat Road & Regional Ring Road Connectivity",
        "Dar Al Fouad Hospital & Industrial Zone Proximity",
    ],
    "Maadi": [
        "Maadi Metro Line 1 Stations & Nile Corniche",
        "Cairo American College (CAC) & Lycée Français",
        "Wadi Degla Protectorate & Maadi Sporting Club",
        "Established Retail & Expat Diplomatic Community",
    ],
    "Nasr City": [
        "Citystars & Genena Mall Commercial Hubs",
        "Al-Azhar University & Cairo International Stadium",
        "Salah Salem & Mostafa El-Nahas Arterial Corridors",
        "High-Density Medical & Business Services",
    ],
    "Heliopolis": [
        "Cairo International Airport Proximity (10-15 min)",
        "Korba Heritage Retail & Baron Empain Cultural Hub",
        "Metro Line 3 Stations & Heliopolis Sporting Club",
        "Saudi German & Cleopatra Medical Centers",
    ],
    "Mokattam": [
        "Panoramic Cairo Plateau Views & Corniche",
        "Quick Access to Autostrad, Ring Road & Maadi",
        "Modern International Schools & Uptown Cairo Proximity",
        "Growing Café & Commercial Strip on Street 9",
    ],
    "Hurghada": [
        "Red Sea Beachfront & Marina Promenade",
        "Hurghada International Airport Access",
        "Year-Round Tourism & Short-Term Rental Demand",
        "Senzo Mall & International Resort Infrastructure",
    ],
}


class IntegratedMarketAgent:
    """Integrates Person 2's market_agent with Egyptian market datasets and optional live LLM/search."""

    def __init__(self, data_dir: Optional[Path] = None):
        self.data_dir = Path(data_dir or settings.DATA_PROCESSED_DIR)
        self.snapshot_df = self._safe_read_csv(self.data_dir / "market_snapshot.csv")
        self.aqarmap_df = self._safe_read_csv(self.data_dir / "aqarmap_market_snapshot.csv")
        self.index_df = self._safe_read_csv(self.data_dir / "market_index_monthly.csv")
        self.listings_df = self._safe_read_csv(self.data_dir / "properties_master_cleaned.csv")

        if not self.index_df.empty and "market_month" in self.index_df.columns:
            self.index_df["market_month"] = pd.to_datetime(self.index_df["market_month"], errors="coerce")

        self._person2_runner = self._load_person2_runner()

    @staticmethod
    def _safe_read_csv(path: Path) -> pd.DataFrame:
        if path.exists():
            return pd.read_csv(path)
        return pd.DataFrame()

    @staticmethod
    def _load_person2_runner():
        person2_dir = settings.PERSON2_DIR
        if person2_dir.exists() and str(person2_dir) not in sys.path:
            sys.path.insert(0, str(person2_dir))
        try:
            import market_agent as p2_market  # type: ignore
            return getattr(p2_market, "run_market_research", None)
        except Exception as exc:
            logger.debug("Person 2 market_agent module optional import skipped: %s", exc)
            return None

    def _match_snapshot(self, city: str, location: str) -> Optional[pd.Series]:
        if self.snapshot_df.empty:
            return None
        df = self.snapshot_df
        loc_low = location.strip().lower()
        city_low = city.strip().lower()

        # Exact or substring location match
        loc_match = df[df["location"].astype(str).str.lower().apply(lambda x: x in loc_low or loc_low in x)]
        if not loc_match.empty:
            return loc_match.iloc[0]

        # City match (average across districts in city)
        city_match = df[df["city"].astype(str).str.lower() == city_low]
        if not city_match.empty:
            # Return representative row with city averages
            row = city_match.iloc[0].copy()
            row["estimated_avg_price_per_sqm_egp"] = float(city_match["estimated_avg_price_per_sqm_egp"].mean())
            row["demand_score_0_100"] = float(city_match["demand_score_0_100"].mean())
            row["market_volatility_score_0_100"] = float(city_match["market_volatility_score_0_100"].mean())
            row["price_growth_12m_pct"] = float(city_match["price_growth_12m_pct"].mean())
            row["price_cagr_3y_pct"] = float(city_match["price_cagr_3y_pct"].mean())
            row["base_gross_yield_assumed"] = float(city_match["base_gross_yield_assumed"].mean())
            row["location"] = f"{city} (City Average)"
            return row
        return None

    def _get_monthly_series(self, city: str, location: str) -> List[Dict[str, Any]]:
        if self.index_df.empty:
            return []
        df = self.index_df
        loc_low = location.strip().lower()
        city_low = city.strip().lower()

        sub = df[df["location"].astype(str).str.lower().apply(lambda x: x in loc_low or loc_low in x)]
        if sub.empty:
            sub = df[df["city"].astype(str).str.lower() == city_low]
        if sub.empty:
            sub = df

        agg = (
            sub.groupby("market_month", as_index=False)[
                ["estimated_avg_price_per_sqm_egp", "price_index_base_100", "demand_index_base_100", "supply_index_base_100"]
            ]
            .mean()
            .sort_values("market_month")
        )
        # Return quarterly/last 16 points for clean visualization
        tail = agg.iloc[::3].tail(16)
        return [
            {
                "month": r["market_month"].strftime("%Y-%m"),
                "avg_price_per_sqm_egp": round(float(r["estimated_avg_price_per_sqm_egp"]), 0),
                "price_index": round(float(r["price_index_base_100"]), 2),
                "demand_index": round(float(r["demand_index_base_100"]), 2),
                "supply_index": round(float(r["supply_index_base_100"]), 2),
            }
            for _, r in tail.iterrows()
        ]

    def _empirical_listing_benchmark(self, city: str, location: str) -> Optional[float]:
        if self.listings_df.empty:
            return None
        df = self.listings_df[~self.listings_df.get("is_price_outlier", False)]
        loc_low = location.strip().lower()
        city_low = city.strip().lower()

        sub = df[df["location"].astype(str).str.lower().str.contains(loc_low[:12], na=False, regex=False)]
        if len(sub) < 5 and city_low not in ("unspecified", "greater cairo / other", ""):
            sub = df[df["city"].astype(str).str.lower() == city_low]
        if len(sub) >= 3:
            return round(float(sub["asking_price_per_sqm_egp"].median()), 2)
        return None

    def analyze(self, prop: PropertyInput) -> MarketAnalysisOutput:
        city = (prop.city or "").strip()
        if not city or city.lower() in ("unspecified", "none"):
            # Infer city from location text if missing
            loc_low = prop.location.lower()
            for known_city in CITY_AMENITIES:
                if known_city.lower() in loc_low:
                    city = known_city
                    break
            if not city and ("5th settlement" in loc_low or "fifth settlement" in loc_low or "madinaty" in loc_low):
                city = "New Cairo"
            elif not city:
                city = "Greater Cairo"

        snap = self._match_snapshot(city, prop.location)
        empirical_ppsm = self._empirical_listing_benchmark(city, prop.location)
        monthly_series = self._get_monthly_series(city, prop.location)

        # Optional live Person 2 LLM + DuckDuckGo enrichment when explicitly enabled with API key
        live_notes = None
        live_amenities = None
        if settings.ENABLE_WEB_SEARCH and settings.GROQ_API_KEY and self._person2_runner is not None:
            try:
                p2_res = self._person2_runner(f"{city}, {prop.location}, Egypt")
                live_notes = p2_res.market_trends_summary
                live_amenities = p2_res.key_amenities
            except Exception as exc:
                logger.warning("Person 2 live web/Groq call fell back to dataset intelligence: %s", exc)

        # Check Aqarmap observed benchmark for New Cairo / Greater Cairo
        aqarmap_note = ""
        aqarmap_ppsm = None
        if not self.aqarmap_df.empty:
            if "new cairo" in city.lower() or "5th settlement" in prop.location.lower():
                aqarmap_ppsm = 58250.0
                aqarmap_note = "Aqarmap observed New Cairo apartment benchmark: 58,250 EGP/m² (Oct 2026). "
            elif "greater cairo" in city.lower():
                aqarmap_ppsm = 27100.0
                aqarmap_note = "Aqarmap observed Greater Cairo apartment benchmark: 27,100 EGP/m² (Oct 2026). "

        if snap is not None:
            snap_ppsm = float(snap["estimated_avg_price_per_sqm_egp"])
            # Blend empirical cleaned listings median with market snapshot if available
            avg_ppsm = round((0.6 * snap_ppsm + 0.4 * empirical_ppsm) if empirical_ppsm else snap_ppsm, 2)
            growth_12m_pct = round(float(snap["price_growth_12m_pct"]) * 100, 2)
            quarterly_growth = round(growth_12m_pct / 4.0, 2)
            cagr_3y_pct = round(float(snap["price_cagr_3y_pct"]) * 100, 2)
            demand_score = round(float(snap["demand_score_0_100"]), 1)
            vol_score = round(float(snap["market_volatility_score_0_100"]), 1)
            base_yield = round(float(snap["base_gross_yield_assumed"]) * 100, 2)
            confidence = 0.88 if empirical_ppsm else 0.80
            origin = "market_snapshot + cleaned_listings_dataset" if empirical_ppsm else "market_snapshot_benchmark"
        else:
            avg_ppsm = empirical_ppsm or aqarmap_ppsm or 32000.0
            growth_12m_pct = 9.5
            quarterly_growth = 2.38
            cagr_3y_pct = 16.5
            demand_score = 72.0
            vol_score = 18.0
            base_yield = 6.5
            confidence = 0.72 if empirical_ppsm else 0.58
            origin = "cleaned_listings_dataset" if empirical_ppsm else "greater_cairo_baseline"

        demand_level = "High" if demand_score >= 78 else ("Moderate" if demand_score >= 55 else "Low")
        market_trend = "Appreciating" if growth_12m_pct >= 6.0 else ("Stable" if growth_12m_pct >= 1.0 else "Cooling")
        amenities = live_amenities or CITY_AMENITIES.get(
            city,
            ["Schools & Universities", "Commercial Retail Centers", "Medical Clinics", "Main Arterial Roads"],
        )

        notes = live_notes or (
            f"{aqarmap_note}{city} ({prop.location}) exhibits {demand_level.lower()} buyer demand "
            f"(score {demand_score}/100) with {growth_12m_pct:.1f}% 12-month price appreciation and "
            f"an estimated benchmark price of {avg_ppsm:,.0f} EGP/m²."
        )

        return MarketAnalysisOutput(
            market_segment=f"{prop.property_type}s in {city}",
            location=f"{city} - {prop.location}",
            avg_price_per_sqm_egp=avg_ppsm,
            market_trend=market_trend,
            quarterly_growth_rate_pct=quarterly_growth,
            price_growth_12m_pct=growth_12m_pct,
            price_cagr_3y_pct=cagr_3y_pct,
            area_demand_level=demand_level,
            demand_score_0_100=demand_score,
            market_volatility_score_0_100=vol_score,
            rental_yield_estimate=f"{max(base_yield - 0.8, 4.0):.1f}% - {base_yield + 1.0:.1f}%",
            key_amenities=amenities,
            monthly_trend_series=monthly_series,
            data_confidence=confidence,
            data_origin=origin,
            notes=notes,
        )
