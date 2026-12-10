"""Pytest Suite for Person 1 — Investment Orchestrator Agent.

Validates the full workflow execution:
1. End-to-end execution on valid property input
2. Input validation & early circuit breaker abortion
3. Fault tolerance and agent failure handling with retries
4. Gating behavior when critical data is missing
5. Decision synthesis output (BUY vs NEGOTIATE vs AVOID)
6. Standardized JSON response formatting
"""

import pytest
import sys
from pathlib import Path

# Add src to sys.path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from orchestrator.contracts import PropertyInput
from orchestrator.graph import build_orchestrator_graph
from orchestrator.output_formatter import format_final_output
from orchestrator.nodes import AGENT_REGISTRY, NodeExecutionStatus
from orchestrator.mocks import (
    MockMarketAgent,
    MockComparableAgent,
    MockFinancialAgent,
    MockRiskAgent,
)


@pytest.fixture
def sample_property():
    """Provides a realistic sample property in New Cairo."""
    return PropertyInput(
        listing_id="TEST-NC-001",
        property_type="Apartment",
        location="New Cairo - 5th Settlement / Mountain View iCity",
        area_sqm=180.0,
        bedrooms=3,
        bathrooms=3,
        asking_price_egp=8373000.0,
        finishing_level="Fully finished",
        advertised_down_payment_egp=837300.0,
        advertised_installment_term="Up to 8 years",
        source_url="https://aqarmap.com.eg/en/listing/test-001",
        is_verified_transaction=False
    )


def test_end_to_end_successful_execution(sample_property):
    """Test 1: Verify the complete LangGraph executes and produces a valid decision."""
    graph = build_orchestrator_graph()
    initial_state = {
        "property_input": sample_property,
        "execution_status": {},
        "retry_counts": {},
        "errors": [],
        "data_quality_warnings": []
    }

    result = graph.invoke(initial_state)

    # Assert all nodes executed successfully
    status = result.get("execution_status", {})
    assert status.get("input_validation") == NodeExecutionStatus.SUCCESS.value
    assert status.get("market_analysis") == NodeExecutionStatus.SUCCESS.value
    assert status.get("comparable_properties") == NodeExecutionStatus.SUCCESS.value
    assert status.get("financial_analysis") == NodeExecutionStatus.SUCCESS.value
    assert status.get("risk_analysis") == NodeExecutionStatus.SUCCESS.value
    assert status.get("decision_synthesis") == NodeExecutionStatus.SUCCESS.value

    # Assert final recommendation exists
    rec = result.get("final_recommendation")
    assert rec is not None
    assert rec.decision in ["BUY", "NEGOTIATE", "AVOID"]
    assert rec.confidence_score > 0.0
    assert len(rec.executive_summary) > 20


def test_missing_or_invalid_inputs():
    """Test 2: Verify input validation node catches bad input and aborts workflow."""
    graph = build_orchestrator_graph()

    # Case A: Missing property input
    result_empty = graph.invoke({})
    assert result_empty.get("should_abort") is True
    assert "No property input" in result_empty.get("abort_reason", "")
    assert result_empty.get("final_recommendation") is None

    # Case B: Negative asking price
    with pytest.raises(Exception):
        # Pydantic contract prevents negative price creation
        PropertyInput(
            listing_id="BAD-001",
            property_type="Apartment",
            location="New Cairo",
            area_sqm=100.0,
            bedrooms=2,
            bathrooms=1,
            asking_price_egp=-500000.0
        )


def test_agent_failure_and_partial_results(sample_property, monkeypatch):
    """Test 3: Verify retry limit is hit and partial state is preserved when an agent fails."""
    # Simulate a crashing Market Agent
    class CrashingMarketAgent:
        def analyze(self, prop):
            raise ConnectionError("Remote database timed out after 3 retries")

    monkeypatch.setitem(AGENT_REGISTRY, "market_agent", CrashingMarketAgent())

    graph = build_orchestrator_graph()
    initial_state = {
        "property_input": sample_property,
        "execution_status": {},
        "retry_counts": {},
        "errors": [],
        "data_quality_warnings": []
    }

    result = graph.invoke(initial_state)

    # Market analysis should be marked failed
    assert result["execution_status"]["market_analysis"] == NodeExecutionStatus.FAILED.value
    assert len(result["errors"]) >= 1

    # But Comps, Financials, and Risk should still succeed (fault-tolerance!)
    assert result["execution_status"]["comparable_properties"] == NodeExecutionStatus.SUCCESS.value
    assert result["execution_status"]["financial_analysis"] == NodeExecutionStatus.SUCCESS.value

    # Decision synthesis should still produce a verdict using available evidence
    assert result.get("final_recommendation") is not None


def test_insufficient_critical_data_gating(sample_property, monkeypatch):
    """Test 4: Verify gatekeeper halts decision when both comps and financials fail."""
    class CrashingAgent:
        def find_comparables(self, prop):
            raise RuntimeError("Valuation model unavailable")
        def evaluate_returns(self, prop, comps):
            raise RuntimeError("Financial model unavailable")

    monkeypatch.setitem(AGENT_REGISTRY, "comparable_agent", CrashingAgent())
    monkeypatch.setitem(AGENT_REGISTRY, "financial_agent", CrashingAgent())

    graph = build_orchestrator_graph()
    result = graph.invoke({
        "property_input": sample_property,
        "execution_status": {},
        "retry_counts": {},
        "errors": [],
        "data_quality_warnings": []
    })

    rec = result.get("final_recommendation")
    assert rec is not None
    # Must reject investment when critical financial models are missing
    assert rec.decision == "AVOID"
    assert rec.confidence_score <= 0.30
    assert "Insufficient analytical evidence" in rec.executive_summary


def test_decision_synthesis_logic_buy_vs_negotiate(sample_property, monkeypatch):
    """Test 5: Verify business logic differences between overpriced vs bargain properties."""
    # Subtest A: Overpriced property triggers NEGOTIATE
    class HighPricedCompsAgent:
        def find_comparables(self, prop):
            # Comps show fair market is 6M, but asking is 8.37M (28% overpriced)
            from orchestrator.contracts import ComparablePropertiesOutput
            return ComparablePropertiesOutput(
                matched_comps_count=4,
                estimated_fair_market_value_egp=6000000.0,
                comp_avg_price_per_sqm_egp=33333.0,
                price_discrepancy_pct=39.5,
                comparables_summary=[],
                confidence_score=0.90
            )

    monkeypatch.setitem(AGENT_REGISTRY, "comparable_agent", HighPricedCompsAgent())

    graph = build_orchestrator_graph()
    result = graph.invoke({
        "property_input": sample_property,
        "execution_status": {},
        "retry_counts": {},
        "errors": [],
        "data_quality_warnings": []
    })

    rec = result.get("final_recommendation")
    assert rec.decision == "NEGOTIATE"
    assert rec.suggested_negotiation_target_egp is not None
    assert rec.suggested_negotiation_target_egp < sample_property.asking_price_egp


def test_output_formatter_schema(sample_property):
    """Test 6: Verify final formatted payload conforms to frontend JSON contract."""
    graph = build_orchestrator_graph()
    state = graph.invoke({
        "property_input": sample_property,
        "execution_status": {},
        "retry_counts": {},
        "errors": [],
        "data_quality_warnings": []
    })

    payload = format_final_output(state)

    assert payload["status"] == "COMPLETED"
    assert payload["listing_id"] == sample_property.listing_id
    assert "property_summary" in payload
    assert "investment_verdict" in payload
    assert "analytical_evidence" in payload
    assert "transparency_and_audit" in payload
    assert payload["investment_verdict"]["decision"] in ["BUY", "NEGOTIATE", "AVOID"]
