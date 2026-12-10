"""Execution Nodes for LangGraph Investment Orchestration.

Each node represents an execution boundary:
- Wraps agent calls with retry logic and exception handling
- Records execution status and telemetry in the shared state via reducers
- Preserves partial state upon failure
- Enforces data contracts using Pydantic validation
"""

import time
from datetime import datetime, timezone
from typing import Dict, Any, Callable, Optional
from pydantic import ValidationError

from orchestrator.state import OrchestratorState, NodeExecutionStatus
from orchestrator.contracts import (
    PropertyInput,
    MarketAnalysisOutput,
    ComparablePropertiesOutput,
    FinancialAnalysisOutput,
    RiskAnalysisOutput,
    FinalRecommendationOutput,
)
from orchestrator.mocks import (
    MockMarketAgent,
    MockComparableAgent,
    MockFinancialAgent,
    MockRiskAgent,
)

# Registry of agent runners (can be hot-swapped with real agents)
AGENT_REGISTRY = {
    "market_agent": MockMarketAgent(),
    "comparable_agent": MockComparableAgent(),
    "financial_agent": MockFinancialAgent(),
    "risk_agent": MockRiskAgent(),
}


def execute_with_retry(
    action: Callable[[], Any],
    node_name: str,
    max_retries: int = 2,
    delay_sec: float = 0.5
) -> tuple[Any, int, list[str]]:
    """Generic resilient execution wrapper with exponential backoff."""
    errors = []
    for attempt in range(max_retries + 1):
        try:
            result = action()
            return result, attempt, errors
        except Exception as e:
            err_msg = f"Attempt {attempt + 1}/{max_retries + 1} failed: {type(e).__name__}: {str(e)}"
            errors.append(err_msg)
            if attempt < max_retries:
                time.sleep(delay_sec * (2 ** attempt))
    raise RuntimeError(f"Node '{node_name}' failed after {max_retries + 1} attempts. Errors: {'; '.join(errors)}")


# ============================================================================
# NODE 1: Input Intake & Validation
# ============================================================================
def input_validation_node(state: OrchestratorState) -> Dict[str, Any]:
    """Validates property data before initiating downstream agent pipelines."""
    prop = state.get("property_input")
    if not prop:
        return {
            "execution_status": {"input_validation": NodeExecutionStatus.FAILED.value},
            "errors": [{"node": "input_validation", "error": "Missing property_input in state", "time": str(datetime.now(timezone.utc))}],
            "should_abort": True,
            "abort_reason": "Fatal: No property input provided to workflow.",
        }

    # Business rule sanity checks for Egyptian property listings
    if prop.asking_price_egp <= 0:
        return {
            "execution_status": {"input_validation": NodeExecutionStatus.FAILED.value},
            "should_abort": True,
            "abort_reason": f"Invalid asking price: {prop.asking_price_egp} EGP",
        }

    if prop.area_sqm <= 10:
        return {
            "execution_status": {"input_validation": NodeExecutionStatus.FAILED.value},
            "should_abort": True,
            "abort_reason": f"Unrealistic property area: {prop.area_sqm} sqm",
        }

    warnings = []
    if not prop.is_verified_transaction:
        warnings.append(
            "Listing price is an unverified observed asking price from public portal; not a closed transaction."
        )

    if not prop.finishing_level or prop.finishing_level.lower() == "unspecified":
        warnings.append("Finishing level is unspecified; fit-out expense estimates may carry higher variance.")

    return {
        "execution_status": {"input_validation": NodeExecutionStatus.SUCCESS.value},
        "data_quality_warnings": warnings,
        "should_abort": False,
    }


# ============================================================================
# NODE 2: Market Analysis Node (Person 2 Agent)
# ============================================================================
def market_analysis_node(state: OrchestratorState) -> Dict[str, Any]:
    """Executes Market Analysis Agent."""
    prop: Optional[PropertyInput] = state.get("property_input")
    if not prop:
        return {
            "execution_status": {"market_analysis": NodeExecutionStatus.SKIPPED.value},
            "errors": [{"node": "market_analysis", "error": "No property input available"}]
        }

    agent = AGENT_REGISTRY["market_agent"]
    try:
        output, attempts, _ = execute_with_retry(
            lambda: agent.analyze(prop),
            node_name="market_analysis",
            max_retries=2
        )
        return {
            "market_analysis": output,
            "execution_status": {"market_analysis": NodeExecutionStatus.SUCCESS.value},
            "retry_counts": {"market_analysis": attempts},
        }
    except Exception as e:
        return {
            "execution_status": {"market_analysis": NodeExecutionStatus.FAILED.value},
            "errors": [{"node": "market_analysis", "error": str(e), "timestamp": str(datetime.now(timezone.utc))}],
        }


# ============================================================================
# NODE 3: Comparable Properties Node (Person 3 Agent)
# ============================================================================
def comparable_properties_node(state: OrchestratorState) -> Dict[str, Any]:
    """Executes Comparable Properties Agent."""
    prop: Optional[PropertyInput] = state.get("property_input")
    if not prop:
        return {
            "execution_status": {"comparable_properties": NodeExecutionStatus.SKIPPED.value},
            "errors": [{"node": "comparable_properties", "error": "No property input available"}]
        }

    agent = AGENT_REGISTRY["comparable_agent"]
    try:
        output, attempts, _ = execute_with_retry(
            lambda: agent.find_comparables(prop),
            node_name="comparable_properties",
            max_retries=2
        )
        return {
            "comparable_properties": output,
            "execution_status": {"comparable_properties": NodeExecutionStatus.SUCCESS.value},
            "retry_counts": {"comparable_properties": attempts},
        }
    except Exception as e:
        return {
            "execution_status": {"comparable_properties": NodeExecutionStatus.FAILED.value},
            "errors": [{"node": "comparable_properties", "error": str(e), "timestamp": str(datetime.now(timezone.utc))}],
        }


# ============================================================================
# NODE 4: Financial Analysis Node (Person 4 Agent)
# ============================================================================
def financial_analysis_node(state: OrchestratorState) -> Dict[str, Any]:
    """Executes Financial Analysis Agent (depends on property + comps if available)."""
    prop: Optional[PropertyInput] = state.get("property_input")
    if not prop:
        return {
            "execution_status": {"financial_analysis": NodeExecutionStatus.SKIPPED.value},
            "errors": [{"node": "financial_analysis", "error": "No property input available"}]
        }

    comps: Optional[ComparablePropertiesOutput] = state.get("comparable_properties")
    agent = AGENT_REGISTRY["financial_agent"]
    try:
        output, attempts, _ = execute_with_retry(
            lambda: agent.evaluate_returns(prop, comps),
            node_name="financial_analysis",
            max_retries=2
        )
        return {
            "financial_analysis": output,
            "execution_status": {"financial_analysis": NodeExecutionStatus.SUCCESS.value},
            "retry_counts": {"financial_analysis": attempts},
        }
    except Exception as e:
        return {
            "execution_status": {"financial_analysis": NodeExecutionStatus.FAILED.value},
            "errors": [{"node": "financial_analysis", "error": str(e), "timestamp": str(datetime.now(timezone.utc))}],
        }


# ============================================================================
# NODE 5: Risk Analysis Node (Person 5 Agent)
# ============================================================================
def risk_analysis_node(state: OrchestratorState) -> Dict[str, Any]:
    """Executes Risk Analysis Agent."""
    prop: Optional[PropertyInput] = state.get("property_input")
    if not prop:
        return {
            "execution_status": {"risk_analysis": NodeExecutionStatus.SKIPPED.value},
            "errors": [{"node": "risk_analysis", "error": "No property input available"}]
        }

    agent = AGENT_REGISTRY["risk_agent"]
    try:
        output, attempts, _ = execute_with_retry(
            lambda: agent.assess_risk(prop),
            node_name="risk_analysis",
            max_retries=2
        )
        return {
            "risk_analysis": output,
            "execution_status": {"risk_analysis": NodeExecutionStatus.SUCCESS.value},
            "retry_counts": {"risk_analysis": attempts},
        }
    except Exception as e:
        return {
            "execution_status": {"risk_analysis": NodeExecutionStatus.FAILED.value},
            "errors": [{"node": "risk_analysis", "error": str(e), "timestamp": str(datetime.now(timezone.utc))}],
        }


# ============================================================================
# NODE 6: Decision Synthesis & Recommendation Node
# ============================================================================
def decision_synthesis_node(state: OrchestratorState) -> Dict[str, Any]:
    """Evaluates agent findings to synthesize a transparent, explainable BUY, NEGOTIATE, or AVOID verdict."""
    prop: Optional[PropertyInput] = state.get("property_input")
    if not prop:
        return {
            "execution_status": {"decision_synthesis": NodeExecutionStatus.FAILED.value},
            "errors": [{"node": "decision_synthesis", "error": "No property input to evaluate"}]
        }

    market: Optional[MarketAnalysisOutput] = state.get("market_analysis")
    comps: Optional[ComparablePropertiesOutput] = state.get("comparable_properties")
    financials: Optional[FinancialAnalysisOutput] = state.get("financial_analysis")
    risk: Optional[RiskAnalysisOutput] = state.get("risk_analysis")
    warnings = list(state.get("data_quality_warnings", []))

    # Gatekeeper: Did critical financial or valuation analysis run?
    if not financials and not comps:
        rec = FinalRecommendationOutput(
            listing_id=prop.listing_id,
            decision="AVOID",
            confidence_score=0.20,
            executive_summary=(
                "Insufficient analytical evidence to support investment. Both valuation comparables and "
                "financial modeling stages failed to yield verified metrics."
            ),
            suggested_negotiation_target_egp=None,
            key_positive_drivers=[],
            key_risk_drivers=["Critical data missing: Valuation and financial yield modeling failed."],
            data_quality_warnings=warnings,
            timestamp=datetime.now(timezone.utc).isoformat()
        )
        return {
            "final_recommendation": rec,
            "execution_status": {"decision_synthesis": NodeExecutionStatus.SUCCESS.value}
        }

    positive_drivers = []
    risk_drivers = []

    # Financial appraisal
    net_yield = financials.net_rental_yield_pct if financials else 0.0
    if net_yield >= 7.0:
        positive_drivers.append(f"Strong net rental yield of {net_yield}% exceeds Cairo residential benchmark.")
    elif net_yield >= 5.0:
        positive_drivers.append(f"Acceptable net rental yield of {net_yield}%.")
    else:
        risk_drivers.append(f"Sub-par net rental yield ({net_yield}%).")

    # Valuation appraisal
    discrepancy = comps.price_discrepancy_pct if comps else 0.0
    fair_value = comps.estimated_fair_market_value_egp if comps else prop.asking_price_egp
    if discrepancy <= -5.0:
        positive_drivers.append(f"Priced attractively {abs(discrepancy)}% below estimated fair market comps.")
    elif discrepancy > 8.0:
        risk_drivers.append(f"Asking price is overpriced by {discrepancy}% relative to comparable properties.")

    # Market growth
    if market and market.quarterly_growth_rate_pct >= 10.0:
        positive_drivers.append(f"High-growth district ({market.quarterly_growth_rate_pct}% quarterly price appreciation).")

    # Risk factors
    overall_risk = risk.overall_risk_score if risk else 5.0
    if risk:
        risk_drivers.extend(risk.risk_flags)

    # Core Decision Matrix
    decision = "AVOID"
    target_price = None

    if overall_risk >= 7.0:
        decision = "AVOID"
        summary = (
            f"Investment not recommended for listing {prop.listing_id}. The property exhibits an elevated "
            f"risk score of {overall_risk}/10 with unresolved legal or developer delivery flags."
        )
    elif discrepancy > 5.0:
        decision = "NEGOTIATE"
        target_price = round(fair_value * 0.98, -3)
        summary = (
            f"Property {prop.listing_id} shows viable fundamentals but asking price ({prop.asking_price_egp:,.0f} EGP) "
            f"is {discrepancy}% above fair market value ({fair_value:,.0f} EGP). Recommend negotiating down to target {target_price:,.0f} EGP."
        )
    elif net_yield >= 5.5 and overall_risk <= 5.0 and discrepancy <= 5.0:
        decision = "BUY"
        summary = (
            f"Strong acquisition candidate. Asking price aligns with fair market valuation ({discrepancy}% variance), "
            f"supported by a {net_yield}% net yield and manageable risk profile ({overall_risk}/10)."
        )
    else:
        decision = "NEGOTIATE"
        target_price = round(prop.asking_price_egp * 0.93, -3)
        summary = (
            f"Borderline return profile. Recommend negotiating a discount down to {target_price:,.0f} EGP to improve yield."
        )

    confidence = round(
        ((comps.confidence_score if comps else 0.5) + (market.data_confidence if market else 0.5)) / 2,
        2
    )

    rec = FinalRecommendationOutput(
        listing_id=prop.listing_id,
        decision=decision,
        confidence_score=confidence,
        executive_summary=summary,
        suggested_negotiation_target_egp=target_price,
        key_positive_drivers=positive_drivers,
        key_risk_drivers=risk_drivers,
        data_quality_warnings=warnings,
        timestamp=datetime.now(timezone.utc).isoformat()
    )

    return {
        "final_recommendation": rec,
        "execution_status": {"decision_synthesis": NodeExecutionStatus.SUCCESS.value}
    }
