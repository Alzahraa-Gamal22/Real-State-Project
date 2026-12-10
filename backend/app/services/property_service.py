"""Property Repository & Market Aggregation Service."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

from backend.app.core.config import settings
from backend.app.schemas.contracts import PropertyInput


def _clean_record(d: Dict[str, Any]) -> Dict[str, Any]:
    out = {}
    for k, v in d.items():
        if isinstance(v, float) and math.isnan(v):
            out[k] = None
        elif pd.isna(v):
            out[k] = None
        else:
            out[k] = v
    return out


class PropertyRepository:
    def __init__(self, data_dir: Optional[Path] = None):
        self.data_dir = Path(data_dir or settings.DATA_PROCESSED_DIR)
        master_path = self.data_dir / "properties_master_cleaned.csv"
        if not master_path.exists():
            raise FileNotFoundError(
                f"Cleaned dataset not found at {master_path}. Run scripts/build_expanded_dataset.py first."
            )
        self.df = pd.read_csv(master_path, low_memory=False)
        self.financial_df = self._safe_csv(self.data_dir / "financial_inputs.csv")
        self.risk_df = self._safe_csv(self.data_dir / "risk_features.csv")
        self.snapshot_df = self._safe_csv(self.data_dir / "market_snapshot.csv")
        self.index_df = self._safe_csv(self.data_dir / "market_index_monthly.csv")

    @staticmethod
    def _safe_csv(path: Path) -> pd.DataFrame:
        return pd.read_csv(path, low_memory=False) if path.exists() else pd.DataFrame()

    def counts(self) -> Dict[str, int]:
        total = int(len(self.df))
        syn = int(self.df["is_synthetic"].sum())
        real = total - syn
        return {"total": total, "real": real, "synthetic": syn}

    def list_properties(
        self,
        page: int = 1,
        page_size: int = 20,
        city: Optional[str] = None,
        property_type: Optional[str] = None,
        origin: Optional[str] = None,
        search: Optional[str] = None,
        exclude_outliers: bool = True,
    ) -> Dict[str, Any]:
        sub = self.df
        if exclude_outliers and "is_price_outlier" in sub.columns:
            sub = sub[~sub["is_price_outlier"]]
        if city and city.lower() != "all":
            sub = sub[sub["city"].astype(str).str.lower() == city.strip().lower()]
        if property_type and property_type.lower() != "all":
            sub = sub[sub["property_type"].astype(str).str.lower() == property_type.strip().lower()]
        if origin in ("real", "synthetic"):
            sub = sub[sub["data_origin"] == origin]
        if search:
            q = search.strip().lower()
            mask = (
                sub["property_id"].astype(str).str.lower().str.contains(q, regex=False)
                | sub["location"].astype(str).str.lower().str.contains(q, regex=False)
                | sub["city"].astype(str).str.lower().str.contains(q, regex=False)
            )
            sub = sub[mask]

        total = int(len(sub))
        start = max(0, (page - 1) * page_size)
        end = start + page_size
        page_df = sub.iloc[start:end]
        items = [_clean_record(r) for r in page_df.to_dict(orient="records")]
        return {"total": total, "page": page, "page_size": page_size, "items": items}

    def get_property_by_id(self, property_id: str) -> Optional[Dict[str, Any]]:
        hit = self.df[self.df["property_id"].astype(str) == str(property_id).strip()]
        if hit.empty:
            return None
        rec = _clean_record(hit.iloc[0].to_dict())
        # Attach stored financial & risk preview if available
        if not self.financial_df.empty:
            fin_hit = self.financial_df[self.financial_df["property_id"].astype(str) == str(property_id)]
            if not fin_hit.empty:
                rec["stored_financials"] = _clean_record(fin_hit.iloc[0].to_dict())
        if not self.risk_df.empty:
            risk_hit = self.risk_df[self.risk_df["property_id"].astype(str) == str(property_id)]
            if not risk_hit.empty:
                rec["stored_risk"] = _clean_record(risk_hit.iloc[0].to_dict())
        return rec

    def to_property_input(self, record: Dict[str, Any]) -> PropertyInput:
        return PropertyInput(
            listing_id=str(record["property_id"]),
            property_type=str(record.get("property_type") or "Apartment"),
            city=record.get("city"),
            location=str(record.get("location") or record.get("city") or "Greater Cairo"),
            area_sqm=float(record["area_sqm"]),
            bedrooms=int(record.get("bedrooms") or 2),
            bathrooms=int(record.get("bathrooms") or 1),
            asking_price_egp=float(record["asking_price_egp"]),
            finishing_level=str(record.get("finishing_level") or "Unspecified"),
            floor_level=record.get("floor_level"),
            year_built=record.get("year_built"),
            property_age_years=record.get("property_age_years"),
            construction_status=str(record.get("construction_status") or "ready"),
            view=record.get("view"),
            seller_type=record.get("seller_type"),
            advertised_down_payment_egp=record.get("advertised_down_payment_egp"),
            advertised_installment_term=record.get("advertised_installment_term"),
            source_url=record.get("source_url"),
            price_per_sqm_calculated_egp=record.get("asking_price_per_sqm_egp"),
            is_verified_transaction=bool(record.get("transaction_price_verified", False)),
            is_synthetic=bool(record.get("is_synthetic", False)),
            data_type=str(record.get("price_type") or "Observed asking-price listing"),
        )

    def get_dashboard_summary(self) -> Dict[str, Any]:
        clean = self.df[~self.df["is_price_outlier"]] if "is_price_outlier" in self.df.columns else self.df
        c = self.counts()

        # City breakdown (excluding unspecified)
        city_grp = (
            clean[~clean["city"].isin(["Unspecified", "Greater Cairo / Other"])]
            .groupby("city", as_index=False)
            .agg(
                listings_count=("property_id", "count"),
                avg_price_egp=("asking_price_egp", "mean"),
                avg_price_per_sqm_egp=("asking_price_per_sqm_egp", "mean"),
                median_price_per_sqm_egp=("asking_price_per_sqm_egp", "median"),
            )
            .sort_values("listings_count", ascending=False)
        )
        city_stats = [
            {
                "city": r["city"],
                "listings_count": int(r["listings_count"]),
                "avg_price_egp": round(float(r["avg_price_egp"]), 0),
                "avg_price_per_sqm_egp": round(float(r["avg_price_per_sqm_egp"]), 0),
                "median_price_per_sqm_egp": round(float(r["median_price_per_sqm_egp"]), 0),
            }
            for _, r in city_grp.iterrows()
        ]

        # Property type stats
        type_grp = (
            clean.groupby("property_type", as_index=False)
            .agg(count=("property_id", "count"), avg_price_per_sqm=("asking_price_per_sqm_egp", "mean"))
        )
        type_stats = [
            {
                "property_type": r["property_type"],
                "count": int(r["count"]),
                "avg_price_per_sqm_egp": round(float(r["avg_price_per_sqm"]), 0),
            }
            for _, r in type_grp.iterrows()
        ]

        # Market trend series (overall Egyptian index 2022-2026)
        market_trends = []
        if not self.index_df.empty:
            idx = self.index_df.copy()
            idx["market_month"] = pd.to_datetime(idx["market_month"], errors="coerce")
            agg = (
                idx.groupby("market_month", as_index=False)[
                    ["estimated_avg_price_per_sqm_egp", "price_index_base_100", "demand_index_base_100", "supply_index_base_100"]
                ]
                .mean()
                .sort_values("market_month")
            )
            for _, r in agg.iloc[::3].tail(18).iterrows():
                market_trends.append({
                    "month": r["market_month"].strftime("%Y-%m"),
                    "avg_price_per_sqm_egp": round(float(r["estimated_avg_price_per_sqm_egp"]), 0),
                    "price_index": round(float(r["price_index_base_100"]), 1),
                    "demand_index": round(float(r["demand_index_base_100"]), 1),
                    "supply_index": round(float(r["supply_index_base_100"]), 1),
                })

        # Top investment opportunities (combining synthetic ROI/risk + well-priced real listings)
        opportunities = []
        if not self.financial_df.empty and not self.risk_df.empty:
            merged = (
                self.df[self.df["is_synthetic"]]
                .merge(self.financial_df[["property_id", "cap_rate", "annual_cash_flow_after_debt_egp", "irr_5y_levered", "monthly_rent_egp"]], on="property_id")
                .merge(self.risk_df[["property_id", "overall_risk_score", "risk_level", "knockout_flag"]], on="property_id")
            )
            viable = merged[(~merged["knockout_flag"]) & (merged["overall_risk_score"] < 45) & (merged["cap_rate"] >= 0.058)]
            top = viable.sort_values(["cap_rate", "irr_5y_levered"], ascending=False).head(8)
            for _, r in top.iterrows():
                opportunities.append({
                    "property_id": r["property_id"],
                    "city": r["city"],
                    "location": r["location"],
                    "property_type": r["property_type"],
                    "area_sqm": float(r["area_sqm"]),
                    "asking_price_egp": float(r["asking_price_egp"]),
                    "asking_price_per_sqm_egp": float(r["asking_price_per_sqm_egp"]),
                    "estimated_monthly_rent_egp": float(r["monthly_rent_egp"]),
                    "cap_rate_pct": round(float(r["cap_rate"]) * 100, 2),
                    "irr_5y_levered_pct": round(float(r["irr_5y_levered"]) * 100, 2) if pd.notna(r["irr_5y_levered"]) else None,
                    "risk_level": r["risk_level"],
                    "is_synthetic": True,
                })

        # Also add top real well-priced listings relative to city median
        real_known = clean[(~clean["is_synthetic"]) & (~clean["city"].isin(["Unspecified", "Greater Cairo / Other"]))].copy()
        if not real_known.empty:
            med_by_city = real_known.groupby("city")["asking_price_per_sqm_egp"].transform("median")
            real_known["discount_vs_city_pct"] = ((real_known["asking_price_per_sqm_egp"] - med_by_city) / med_by_city * 100).round(1)
            real_deals = real_known[real_known["discount_vs_city_pct"].between(-30, -8)].sort_values("discount_vs_city_pct").head(6)
            for _, r in real_deals.iterrows():
                opportunities.append({
                    "property_id": r["property_id"],
                    "city": r["city"],
                    "location": r["location"],
                    "property_type": r["property_type"],
                    "area_sqm": float(r["area_sqm"]),
                    "asking_price_egp": float(r["asking_price_egp"]),
                    "asking_price_per_sqm_egp": float(r["asking_price_per_sqm_egp"]),
                    "discount_vs_city_pct": float(r["discount_vs_city_pct"]),
                    "risk_level": "Pending Audit",
                    "is_synthetic": False,
                })

        # Market snapshot cards
        market_snapshots = []
        if not self.snapshot_df.empty:
            for _, r in self.snapshot_df.iterrows():
                market_snapshots.append({
                    "city": r["city"],
                    "location": r["location"],
                    "avg_price_per_sqm_egp": float(r["estimated_avg_price_per_sqm_egp"]),
                    "demand_score": float(r["demand_score_0_100"]),
                    "volatility_score": float(r["market_volatility_score_0_100"]),
                    "growth_12m_pct": round(float(r["price_growth_12m_pct"]) * 100, 2),
                    "cagr_3y_pct": round(float(r["price_cagr_3y_pct"]) * 100, 2),
                    "base_gross_yield_pct": round(float(r["base_gross_yield_assumed"]) * 100, 2),
                })

        return {
            "dataset_counts": c,
            "avg_asking_price_egp": round(float(clean["asking_price_egp"].mean()), 0),
            "median_asking_price_egp": round(float(clean["asking_price_egp"].median()), 0),
            "avg_price_per_sqm_egp": round(float(clean["asking_price_per_sqm_egp"].mean()), 0),
            "median_price_per_sqm_egp": round(float(clean["asking_price_per_sqm_egp"].median()), 0),
            "cities_covered": int(len(city_stats)),
            "city_statistics": city_stats,
            "property_type_statistics": type_stats,
            "market_trends": market_trends,
            "market_snapshots": market_snapshots,
            "investment_opportunities": opportunities,
        }

    def get_data_quality_report(self) -> Dict[str, Any]:
        qpath = settings.DATA_REPORTS_DIR / "data_quality_report.json"
        if qpath.exists():
            return json.loads(qpath.read_text(encoding="utf-8"))
        return {"error": "data_quality_report.json not found"}
