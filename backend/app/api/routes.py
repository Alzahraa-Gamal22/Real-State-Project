"""FastAPI REST API Endpoints for Autonomous Real Estate Investment Intelligence."""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import PlainTextResponse

from backend.app.core.config import settings
from backend.app.database.db import get_analysis_by_id, get_analysis_stats, list_recent_analyses
from backend.app.schemas.api_models import AnalyzePropertyRequest, HealthResponse, PropertyListResponse
from backend.app.services.analysis_service import AnalysisService
from backend.app.services.property_service import PropertyRepository

logger = logging.getLogger(__name__)
router = APIRouter()

# Lazy singletons
_repo: Optional[PropertyRepository] = None
_analysis_service: Optional[AnalysisService] = None


def get_repo() -> PropertyRepository:
    global _repo
    if _repo is None:
        _repo = PropertyRepository()
    return _repo


def get_analysis_service(repo: PropertyRepository = Depends(get_repo)) -> AnalysisService:
    global _analysis_service
    if _analysis_service is None:
        _analysis_service = AnalysisService(repo)
    return _analysis_service


@router.get("/health", response_model=HealthResponse, tags=["System"])
def health_check(repo: PropertyRepository = Depends(get_repo)):
    c = repo.counts()
    return HealthResponse(
        status="ok",
        app_name=settings.APP_NAME,
        version=settings.APP_VERSION,
        dataset_records=c["total"],
        real_records=c["real"],
        synthetic_records=c["synthetic"],
    )


@router.get("/api/properties", response_model=PropertyListResponse, tags=["Properties"])
def list_properties(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    city: Optional[str] = Query(None),
    property_type: Optional[str] = Query(None),
    origin: Optional[str] = Query(None, description="real | synthetic"),
    search: Optional[str] = Query(None),
    repo: PropertyRepository = Depends(get_repo),
):
    return repo.list_properties(
        page=page,
        page_size=page_size,
        city=city,
        property_type=property_type,
        origin=origin,
        search=search,
    )


@router.get("/api/properties/{property_id}", tags=["Properties"])
def get_property_detail(property_id: str, repo: PropertyRepository = Depends(get_repo)):
    prop = repo.get_property_by_id(property_id)
    if not prop:
        raise HTTPException(status_code=404, detail=f"Property '{property_id}' not found.")
    return prop


@router.post("/api/analyze", tags=["Analysis"])
def analyze_property(
    request: AnalyzePropertyRequest,
    service: AnalysisService = Depends(get_analysis_service),
):
    try:
        result = service.run_analysis(request)
        if result.get("status") == "ABORTED":
            raise HTTPException(status_code=400, detail=result.get("abort_reason", "Invalid property input."))
        return result
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Analysis workflow error")
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(exc)}") from exc


@router.get("/api/analysis/{analysis_id}", tags=["Analysis"])
def get_analysis(analysis_id: str):
    record = get_analysis_by_id(analysis_id)
    if not record:
        raise HTTPException(status_code=404, detail=f"Analysis '{analysis_id}' not found.")
    return record


@router.get("/api/analyses", tags=["Analysis"])
def list_analyses(limit: int = Query(25, ge=1, le=100)):
    return {"items": list_recent_analyses(limit=limit)}


@router.get("/api/dashboard/summary", tags=["Dashboard"])
def dashboard_summary(repo: PropertyRepository = Depends(get_repo)):
    summary = repo.get_dashboard_summary()
    db_stats = get_analysis_stats()
    recent = list_recent_analyses(limit=8)
    return {
        **summary,
        "analyses_telemetry": db_stats,
        "recent_analyses": recent,
    }


@router.get("/api/data-quality", tags=["Data"])
def data_quality(repo: PropertyRepository = Depends(get_repo)):
    return repo.get_data_quality_report()


@router.get("/api/reports/{analysis_id}/markdown", response_class=PlainTextResponse, tags=["Reports"])
def download_markdown_report(analysis_id: str):
    data = get_analysis_by_id(analysis_id)
    if not data:
        raise HTTPException(status_code=404, detail=f"Report for '{analysis_id}' not found.")

    p = data.get("property_summary", {})
    v = data.get("investment_verdict", {})
    ev = data.get("analytical_evidence", {})
    mkt = ev.get("market_intelligence") or {}
    cmp = ev.get("comparables_valuation") or {}
    fin = ev.get("financial_returns") or {}
    rsk = ev.get("risk_assessment") or {}
    audit = data.get("transparency_and_audit", {})

    lines = [
        f"# Investment Intelligence Report — {data.get('listing_id')}",
        f"**Analysis ID:** `{analysis_id}`  ",
        f"**Generated UTC:** {audit.get('timestamp_utc')}",
        "",
        "## 1. Final Investment Recommendation",
        f"- **Verdict:** **{v.get('decision')}**",
        f"- **Composite Score:** {v.get('decision_score_0_100')}/100",
        f"- **Confidence:** {round((v.get('confidence_score') or 0) * 100, 1)}%",
        f"- **Risk Level:** {v.get('risk_level')}",
    ]
    if v.get("suggested_negotiation_target_egp"):
        lines.append(f"- **Suggested Target Price:** {v['suggested_negotiation_target_egp']:,.0f} EGP")
    lines += [
        "",
        f"> {v.get('executive_summary')}",
        "",
        "## 2. Property Profile",
        f"- **Type:** {p.get('property_type')} | **Area:** {p.get('area_sqm')} m² | **Beds/Baths:** {p.get('bedrooms')}/{p.get('bathrooms')}",
        f"- **City / Location:** {p.get('city') or 'N/A'} — {p.get('location')}",
        f"- **Asking Price:** {p.get('asking_price_egp', 0):,.0f} EGP ({p.get('asking_price_per_sqm_egp', 0):,.0f} EGP/m²)",
        f"- **Finishing:** {p.get('finishing_level')} | **Origin:** {'Synthetic Benchmark' if p.get('is_synthetic') else 'Real Observed Listing'}",
        "",
        "## 3. Market Research (Person 2)",
        f"- **Segment:** {mkt.get('market_segment')} | **Demand:** {mkt.get('area_demand_level')}",
        f"- **Benchmark Price/m²:** {mkt.get('avg_price_per_sqm_egp', 0):,.0f} EGP/m² | **12M Growth:** {mkt.get('price_growth_12m_pct')}%",
        f"- **Notes:** {mkt.get('notes')}",
        "",
        "## 4. Comparable Valuation (Person 3)",
        f"- **Estimated Fair Value:** {cmp.get('estimated_fair_market_value_egp', 0):,.0f} EGP ({cmp.get('comp_avg_price_per_sqm_egp', 0):,.0f} EGP/m²)",
        f"- **Price Discrepancy vs Comps:** {cmp.get('price_discrepancy_pct')}% ({cmp.get('valuation_signal') or 'N/A'})",
        f"- **Matched Comps:** {cmp.get('matched_comps_count')} (Scope: {cmp.get('scope')})",
        "",
        "## 5. Financial Returns & Underwriting (Person 4)",
        f"- **Est. Monthly Rent:** {fin.get('estimated_monthly_rent_egp', 0):,.0f} EGP/mo",
        f"- **Net Operating Income (NOI):** {fin.get('noi_egp', 0):,.0f} EGP/yr",
        f"- **Gross / Net Yield:** {fin.get('gross_rental_yield_pct')}% / {fin.get('net_rental_yield_pct')}%",
        f"- **Cap Rate:** {fin.get('cap_rate_pct')}% | **Cash-on-Cash ROI:** {fin.get('cash_on_cash_roi_pct')}%",
        f"- **Annual Cash Flow:** {fin.get('estimated_annual_cashflow_egp', 0):,.0f} EGP/yr",
        "",
        "## 6. Risk Assessment (Person 4)",
        f"- **Risk Score:** {rsk.get('overall_risk_score')}/10 ({rsk.get('risk_level')})",
        f"- **Legal Status:** {rsk.get('legal_risk_status')}",
        f"- **Liquidity Risk:** {rsk.get('liquidity_risk')}",
        "",
        "## 7. Key Drivers & Mitigations",
        "### Positive Drivers",
    ]
    for d in v.get("key_positive_drivers", []):
        lines.append(f"- (+) {d}")
    lines.append("### Risk Drivers")
    for d in v.get("key_risk_drivers", []):
        lines.append(f"- (!) {d}")
    lines.append("### Data Quality Warnings")
    for w in audit.get("data_quality_warnings", []):
        lines.append(f"- [WARN] {w}")

    return "\n".join(lines)
