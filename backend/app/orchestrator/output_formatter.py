"""Standardized Output Formatter for FastAPI / React Frontend Consumer."""

from __future__ import annotations

from typing import Any, Dict
from backend.app.orchestrator.state import OrchestratorState


def format_final_output(state: OrchestratorState, analysis_id: str | None = None) -> Dict[str, Any]:
    """Converts OrchestratorState into the structured JSON payload consumed by API & UI."""
    prop = state.get("property_input")
    rec = state.get("final_recommendation")
    market = state.get("market_analysis")
    comps = state.get("comparable_properties")
    financials = state.get("financial_analysis")
    risk = state.get("risk_analysis")

    if state.get("should_abort", False):
        return {
            "status": "ABORTED",
            "analysis_id": analysis_id,
            "abort_reason": state.get("abort_reason", "Workflow aborted prematurely."),
            "listing_id": prop.listing_id if prop else "UNKNOWN",
            "investment_verdict": None,
            "errors": state.get("errors", []),
            "transparency_and_audit": {
                "execution_status_by_agent": state.get("execution_status", {}),
                "retry_telemetry": state.get("retry_counts", {}),
                "data_quality_warnings": state.get("data_quality_warnings", []),
            },
        }

    return {
        "status": "COMPLETED",
        "analysis_id": analysis_id,
        "listing_id": prop.listing_id if prop else "N/A",
        "property_summary": {
            "listing_id": prop.listing_id if prop else None,
            "property_type": prop.property_type if prop else None,
            "city": prop.city if prop else None,
            "location": prop.location if prop else None,
            "area_sqm": prop.area_sqm if prop else None,
            "bedrooms": prop.bedrooms if prop else None,
            "bathrooms": prop.bathrooms if prop else None,
            "asking_price_egp": prop.asking_price_egp if prop else None,
            "asking_price_per_sqm_egp": prop.price_per_sqm_calculated_egp if prop else None,
            "finishing_level": prop.finishing_level if prop else None,
            "construction_status": prop.construction_status if prop else None,
            "installment_plan": {
                "advertised_down_payment_egp": prop.advertised_down_payment_egp if prop else None,
                "advertised_term": prop.advertised_installment_term if prop else None,
            },
            "source_reference": prop.source_url if prop else None,
            "is_verified_deed": prop.is_verified_transaction if prop else False,
            "is_synthetic": prop.is_synthetic if prop else False,
            "data_type": prop.data_type if prop else None,
        },
        "investment_verdict": {
            "decision": rec.decision if rec else "HOLD",
            "decision_score_0_100": rec.decision_score_0_100 if rec else 0.0,
            "confidence_score": rec.confidence_score if rec else 0.0,
            "risk_level": rec.risk_level if rec else "Medium",
            "executive_summary": rec.executive_summary if rec else "",
            "detailed_reasoning": rec.detailed_reasoning if rec else {},
            "expected_returns": rec.expected_returns if rec else {},
            "suggested_negotiation_target_egp": rec.suggested_negotiation_target_egp if rec else None,
            "key_positive_drivers": rec.key_positive_drivers if rec else [],
            "key_risk_drivers": rec.key_risk_drivers if rec else [],
            "mitigation_steps": rec.mitigation_steps if rec else [],
            "structured_report": rec.structured_report if rec else {},
        },
        "analytical_evidence": {
            "market_intelligence": market.model_dump() if market else None,
            "comparables_valuation": comps.model_dump() if comps else None,
            "financial_returns": financials.model_dump() if financials else None,
            "risk_assessment": risk.model_dump() if risk else None,
        },
        "transparency_and_audit": {
            "data_quality_warnings": rec.data_quality_warnings if rec else state.get("data_quality_warnings", []),
            "assumptions_applied": financials.assumptions_used if financials else {},
            "execution_status_by_agent": state.get("execution_status", {}),
            "retry_telemetry": state.get("retry_counts", {}),
            "errors_logged": state.get("errors", []),
            "timestamp_utc": rec.timestamp if rec else None,
        },
    }
