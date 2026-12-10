"""Execution Nodes for LangGraph Investment Orchestration (Person 1).

Connects all 5 specialized agents through resilient LangGraph boundaries:
- Lazy-loads the real integrated teammate agents into AGENT_REGISTRY
- Wraps every agent invocation in retry logic with exponential backoff
- Records per-node status, retry telemetry, and errors in OrchestratorState
- Preserves partial state upon failure
- Validates outputs with Pydantic contracts
"""

from __future__ import annotations

import logging
import threading
import time
from datetime import datetime, timezone
from typing import Any, Callable, Dict, Optional

from backend.app.agents.comps_agent_adapter import IntegratedCompsAgent
from backend.app.agents.decision_agent import FinalDecisionAgent
from backend.app.agents.financial_risk_agent import IntegratedFinancialRiskAgent
from backend.app.agents.market_agent import IntegratedMarketAgent
from backend.app.orchestrator.state import NodeExecutionStatus, OrchestratorState
from backend.app.schemas.contracts import (
    ComparablePropertiesOutput,
    FinancialAnalysisOutput,
    MarketAnalysisOutput,
    PropertyInput,
    RiskAnalysisOutput,
)

logger = logging.getLogger(__name__)

# Registry of active agents (lazily initialized on first call; hot-swappable for tests)
AGENT_REGISTRY: Dict[str, Any] = {}
_REGISTRY_LOCK = threading.Lock()


def get_agent(key: str) -> Any:
    """Thread-safe lazy singleton factory so parallel LangGraph nodes don't race."""
    if key in AGENT_REGISTRY and AGENT_REGISTRY[key] is not None:
        return AGENT_REGISTRY[key]

    with _REGISTRY_LOCK:
        if key in AGENT_REGISTRY and AGENT_REGISTRY[key] is not None:
            return AGENT_REGISTRY[key]

        if key == "market_agent":
            AGENT_REGISTRY[key] = IntegratedMarketAgent()
        elif key == "comparable_agent":
            AGENT_REGISTRY[key] = IntegratedCompsAgent()
        elif key in ("financial_agent", "risk_agent"):
            # Person 4 handles both financial analysis and risk assessment
            shared = AGENT_REGISTRY.get("financial_agent") or AGENT_REGISTRY.get("risk_agent")
            if shared is None:
                shared = IntegratedFinancialRiskAgent()
            AGENT_REGISTRY["financial_agent"] = shared
            AGENT_REGISTRY["risk_agent"] = shared
        elif key == "decision_agent":
            AGENT_REGISTRY[key] = FinalDecisionAgent()
        else:
            raise KeyError(f"Unknown agent key: {key}")

        return AGENT_REGISTRY[key]


def execute_with_retry(
    action: Callable[[], Any],
    node_name: str,
    max_retries: int = 2,
    delay_sec: float = 0.2,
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
            logger.warning("[%s] %s", node_name, err_msg)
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

    if prop.asking_price_egp <= 0:
        return {
            "execution_status": {"input_validation": NodeExecutionStatus.FAILED.value},
            "errors": [{"node": "input_validation", "error": f"Invalid asking price: {prop.asking_price_egp}"}],
            "should_abort": True,
            "abort_reason": f"Invalid asking price: {prop.asking_price_egp} EGP",
        }

    if prop.area_sqm <= 10:
        return {
            "execution_status": {"input_validation": NodeExecutionStatus.FAILED.value},
            "errors": [{"node": "input_validation", "error": f"Unrealistic area: {prop.area_sqm}"}],
            "should_abort": True,
            "abort_reason": f"Unrealistic property area: {prop.area_sqm} sqm",
        }

    warnings = []
    if not prop.is_verified_transaction:
        warnings.append("Listing price is an observed asking price, not a verified closed transaction deed.")
    if prop.is_synthetic or str(prop.listing_id).upper().startswith("EGP-"):
        warnings.append("Property record is from the synthetic benchmark dataset (is_synthetic=True).")
    if not prop.finishing_level or prop.finishing_level.lower() == "unspecified":
        warnings.append("Finishing level is unspecified; fit-out capex estimates carry higher variance.")

    return {
        "execution_status": {"input_validation": NodeExecutionStatus.SUCCESS.value},
        "data_quality_warnings": warnings,
        "should_abort": False,
    }


# ============================================================================
# NODE 2: Market Research Node (Person 2 Agent)
# ============================================================================
def market_analysis_node(state: OrchestratorState) -> Dict[str, Any]:
    prop: Optional[PropertyInput] = state.get("property_input")
    if not prop:
        return {
            "execution_status": {"market_analysis": NodeExecutionStatus.SKIPPED.value},
            "errors": [{"node": "market_analysis", "error": "No property input available"}],
        }

    agent = get_agent("market_agent")
    try:
        output, attempts, _ = execute_with_retry(lambda: agent.analyze(prop), node_name="market_analysis")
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
    prop: Optional[PropertyInput] = state.get("property_input")
    if not prop:
        return {
            "execution_status": {"comparable_properties": NodeExecutionStatus.SKIPPED.value},
            "errors": [{"node": "comparable_properties", "error": "No property input available"}],
        }

    agent = get_agent("comparable_agent")
    try:
        output, attempts, _ = execute_with_retry(
            lambda: agent.find_comparables(prop), node_name="comparable_properties"
        )
        warnings = list(getattr(output, "warnings", []) or [])
        return {
            "comparable_properties": output,
            "execution_status": {"comparable_properties": NodeExecutionStatus.SUCCESS.value},
            "retry_counts": {"comparable_properties": attempts},
            "data_quality_warnings": warnings,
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
    prop: Optional[PropertyInput] = state.get("property_input")
    if not prop:
        return {
            "execution_status": {"financial_analysis": NodeExecutionStatus.SKIPPED.value},
            "errors": [{"node": "financial_analysis", "error": "No property input available"}],
        }

    comps: Optional[ComparablePropertiesOutput] = state.get("comparable_properties")
    agent = get_agent("financial_agent")
    try:
        output, attempts, _ = execute_with_retry(
            lambda: agent.evaluate_returns(prop, comps), node_name="financial_analysis"
        )
        warnings = []
        if getattr(output, "financial_data_type", "") == "synthetic_assumptions":
            warnings.append("Financial underwriting metrics use synthetic benchmark assumptions (not audited financials).")
        else:
            warnings.append("Financial projections are modelled from market yield benchmarks and explicit assumptions.")
        return {
            "financial_analysis": output,
            "execution_status": {"financial_analysis": NodeExecutionStatus.SUCCESS.value},
            "retry_counts": {"financial_analysis": attempts},
            "data_quality_warnings": warnings,
        }
    except Exception as e:
        return {
            "execution_status": {"financial_analysis": NodeExecutionStatus.FAILED.value},
            "errors": [{"node": "financial_analysis", "error": str(e), "timestamp": str(datetime.now(timezone.utc))}],
        }


# ============================================================================
# NODE 5: Risk Analysis Node (Person 4 Agent)
# ============================================================================
def risk_analysis_node(state: OrchestratorState) -> Dict[str, Any]:
    prop: Optional[PropertyInput] = state.get("property_input")
    if not prop:
        return {
            "execution_status": {"risk_analysis": NodeExecutionStatus.SKIPPED.value},
            "errors": [{"node": "risk_analysis", "error": "No property input available"}],
        }

    agent = get_agent("risk_agent")
    try:
        output, attempts, _ = execute_with_retry(
            lambda: agent.assess_risk(prop), node_name="risk_analysis"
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
# NODE 6: Final Decision Synthesis Node (Person 5 Agent)
# ============================================================================
def decision_synthesis_node(state: OrchestratorState) -> Dict[str, Any]:
    prop: Optional[PropertyInput] = state.get("property_input")
    if not prop:
        return {
            "execution_status": {"decision_synthesis": NodeExecutionStatus.FAILED.value},
            "errors": [{"node": "decision_synthesis", "error": "No property input to evaluate"}],
        }

    market: Optional[MarketAnalysisOutput] = state.get("market_analysis")
    comps: Optional[ComparablePropertiesOutput] = state.get("comparable_properties")
    financials: Optional[FinancialAnalysisOutput] = state.get("financial_analysis")
    risk: Optional[RiskAnalysisOutput] = state.get("risk_analysis")
    warnings = list(state.get("data_quality_warnings", []))

    agent = get_agent("decision_agent")
    try:
        rec, attempts, _ = execute_with_retry(
            lambda: agent.evaluate(prop, market, comps, financials, risk, warnings),
            node_name="decision_synthesis",
            max_retries=1,
        )
        return {
            "final_recommendation": rec,
            "execution_status": {"decision_synthesis": NodeExecutionStatus.SUCCESS.value},
            "retry_counts": {"decision_synthesis": attempts},
        }
    except Exception as e:
        return {
            "execution_status": {"decision_synthesis": NodeExecutionStatus.FAILED.value},
            "errors": [{"node": "decision_synthesis", "error": str(e), "timestamp": str(datetime.now(timezone.utc))}],
        }
