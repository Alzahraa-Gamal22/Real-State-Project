"""Analysis Orchestration Service connecting API -> LangGraph -> SQLite DB."""

from __future__ import annotations

import logging
import uuid
from typing import Any, Dict

from backend.app.database.db import save_analysis
from backend.app.orchestrator.graph import build_orchestrator_graph
from backend.app.orchestrator.output_formatter import format_final_output
from backend.app.schemas.api_models import AnalyzePropertyRequest
from backend.app.schemas.contracts import PropertyInput
from backend.app.services.property_service import PropertyRepository

logger = logging.getLogger(__name__)


class AnalysisService:
    def __init__(self, repo: PropertyRepository):
        self.repo = repo
        self.graph = build_orchestrator_graph()

    def build_property_input(self, req: AnalyzePropertyRequest) -> PropertyInput:
        # Case 1: Lookup existing property_id from dataset
        if req.listing_id:
            existing = self.repo.get_property_by_id(req.listing_id)
            if existing:
                prop = self.repo.to_property_input(existing)
                updates: Dict[str, Any] = {}
                for field in (
                    "property_type", "city", "location", "area_sqm", "bedrooms", "bathrooms",
                    "asking_price_egp", "finishing_level", "construction_status",
                    "floor_level", "year_built", "advertised_down_payment_egp",
                    "advertised_installment_term", "expected_monthly_rent_egp",
                    "down_payment_pct", "interest_rate", "loan_term_years",
                ):
                    val = getattr(req, field, None)
                    if val is not None and (field != "finishing_level" or val != "Unspecified"):
                        # Avoid overwriting existing fields with default values unless user explicitly changed them
                        if field == "property_type" and val == "Apartment" and existing.get("property_type"):
                            continue
                        if field == "construction_status" and val == "ready" and existing.get("construction_status"):
                            continue
                        updates[field] = val
                if updates:
                    prop = prop.model_copy(update=updates)
                    prop.price_per_sqm_calculated_egp = round(prop.asking_price_egp / prop.area_sqm, 2)
                return prop

        # Case 2: New custom property submitted from Frontend
        missing = []
        if not req.location:
            missing.append("location")
        if req.area_sqm is None:
            missing.append("area_sqm")
        if req.asking_price_egp is None:
            missing.append("asking_price_egp")
        if missing:
            raise ValueError(
                f"Property '{req.listing_id}' not found in dataset, and required fields are missing for custom analysis: {', '.join(missing)}"
            )

        listing_id = req.listing_id or f"CUSTOM-{uuid.uuid4().hex[:6].upper()}"
        return PropertyInput(
            listing_id=listing_id,
            property_type=req.property_type or "Apartment",
            city=req.city,
            location=req.location,
            area_sqm=req.area_sqm,
            bedrooms=req.bedrooms if req.bedrooms is not None else 2,
            bathrooms=req.bathrooms if req.bathrooms is not None else 2,
            asking_price_egp=req.asking_price_egp,
            finishing_level=req.finishing_level or "Unspecified",
            construction_status=req.construction_status or "ready",
            floor_level=req.floor_level,
            year_built=req.year_built,
            advertised_down_payment_egp=req.advertised_down_payment_egp,
            advertised_installment_term=req.advertised_installment_term,
            expected_monthly_rent_egp=req.expected_monthly_rent_egp,
            down_payment_pct=req.down_payment_pct,
            interest_rate=req.interest_rate,
            loan_term_years=req.loan_term_years,
            is_verified_transaction=False,
            is_synthetic=False,
            data_type="User-submitted property analysis",
        )

    def run_analysis(self, req: AnalyzePropertyRequest) -> Dict[str, Any]:
        prop = self.build_property_input(req)
        analysis_id = f"ANL-{uuid.uuid4().hex[:10].upper()}"

        logger.info("Starting LangGraph orchestration for listing=%s analysis_id=%s", prop.listing_id, analysis_id)
        final_state = self.graph.invoke({
            "property_input": prop,
            "execution_status": {},
            "retry_counts": {},
            "errors": [],
            "data_quality_warnings": [],
        })

        payload = format_final_output(final_state, analysis_id=analysis_id)
        if payload.get("status") == "COMPLETED":
            save_analysis(payload)
        return payload
