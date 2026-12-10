"""Standardized Output Formatter for Frontend / API Consumer.

Converts the internal OrchestratorState into a production-ready, client-friendly
JSON-serializable dictionary with audit trails, transparent assumptions,
and localized Egyptian market nuances.
"""

from typing import Dict, Any
from orchestrator.state import OrchestratorState


def format_final_output(state: OrchestratorState) -> Dict[str, Any]:
    """Generates the structured contract consumed by Streamlit or FastAPI."""
    prop = state.get("property_input")
    rec = state.get("final_recommendation")
    market = state.get("market_analysis")
    comps = state.get("comparable_properties")
    financials = state.get("financial_analysis")
    risk = state.get("risk_analysis")

    # If workflow aborted early
    if state.get("should_abort", False):
        return {
            "status": "ABORTED",
            "abort_reason": state.get("abort_reason", "Workflow aborted prematurely."),
            "listing_id": prop.listing_id if prop else "UNKNOWN",
            "recommendation": None,
            "errors": state.get("errors", []),
            "execution_telemetry": {
                "nodes": state.get("execution_status", {}),
                "retries": state.get("retry_counts", {}),
            }
        }

    return {
        "status": "COMPLETED",
        "listing_id": prop.listing_id if prop else "N/A",
        "property_summary": {
            "property_type": prop.property_type if prop else None,
            "location": prop.location if prop else None,
            "area_sqm": prop.area_sqm if prop else None,
            "bedrooms": prop.bedrooms if prop else None,
            "bathrooms": prop.bathrooms if prop else None,
            "asking_price_egp": prop.asking_price_egp if prop else None,
            "asking_price_per_sqm_egp": prop.price_per_sqm_calculated_egp if prop else None,
            "finishing_level": prop.finishing_level if prop else None,
            "installment_plan": {
                "advertised_down_payment_egp": prop.advertised_down_payment_egp if prop else None,
                "advertised_term": prop.advertised_installment_term if prop else None,
            },
            "source_reference": prop.source_url if prop else None,
            "is_verified_deed": prop.is_verified_transaction if prop else False,
        },
        "investment_verdict": {
            "decision": rec.decision if rec else "PENDING",
            "confidence_score": rec.confidence_score if rec else 0.0,
            "executive_summary": rec.executive_summary if rec else "",
            "suggested_negotiation_target_egp": rec.suggested_negotiation_target_egp if rec else None,
            "key_positive_drivers": rec.key_positive_drivers if rec else [],
            "key_risk_drivers": rec.key_risk_drivers if rec else [],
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
        }
    }
