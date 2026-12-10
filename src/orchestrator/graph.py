"""LangGraph Multi-Agent Workflow Definition for Real Estate Investment Intelligence.

Constructs the execution directed acyclic graph (DAG), connecting parallel and
sequential analytical stages with conditional error gateways.
"""

from typing import List, Union
from langgraph.graph import StateGraph, START, END

from orchestrator.state import OrchestratorState
from orchestrator.nodes import (
    input_validation_node,
    market_analysis_node,
    comparable_properties_node,
    financial_analysis_node,
    risk_analysis_node,
    decision_synthesis_node,
)


def route_after_input_validation(state: OrchestratorState) -> Union[List[str], str]:
    """Conditional gatekeeper: Aborts immediately if input validation fails;

    otherwise fans out to all initial analysis branches in parallel.
    """
    if state.get("should_abort", False):
        return END
    return ["market_analysis", "comparable_properties", "risk_analysis"]


def build_orchestrator_graph():
    """Builds and compiles the StateGraph workflow."""
    builder = StateGraph(OrchestratorState)

    # 1. Register Nodes
    builder.add_node("input_validation", input_validation_node)
    builder.add_node("market_analysis", market_analysis_node)
    builder.add_node("comparable_properties", comparable_properties_node)
    builder.add_node("financial_analysis", financial_analysis_node)
    builder.add_node("risk_analysis", risk_analysis_node)
    builder.add_node("decision_synthesis", decision_synthesis_node)

    # 2. Add Edges & Execution Order
    # START -> Input Validation
    builder.add_edge(START, "input_validation")

    # Conditional Fan-Out Gatekeeper:
    # If invalid -> END
    # If valid -> Fan out to Market, Comps, and Risk in parallel
    builder.add_conditional_edges(
        "input_validation",
        route_after_input_validation
    )

    # Sequential Dependency:
    # Financial Analysis relies on Comparable Valuation to compute realistic yield benchmarks
    builder.add_edge("comparable_properties", "financial_analysis")

    # Convergence / Barrier:
    # Decision Synthesis waits for Market Analysis, Financial Analysis, and Risk Analysis
    builder.add_edge("market_analysis", "decision_synthesis")
    builder.add_edge("financial_analysis", "decision_synthesis")
    builder.add_edge("risk_analysis", "decision_synthesis")

    # Decision Synthesis -> END
    builder.add_edge("decision_synthesis", END)

    # Compile into executable LangGraph runnable
    return builder.compile()
