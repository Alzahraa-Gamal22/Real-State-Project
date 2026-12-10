"""LangGraph Multi-Agent Workflow Definition (Person 1).

Preserves the exact parallel + sequential + conditional DAG topology:
START -> input_validation
  |-- (if invalid) -> END
  |-- (if valid)   -> [market_analysis, comparable_properties, risk_analysis] in parallel
                         `-- comparable_properties -> financial_analysis (sequential dependency)
                      [market_analysis, financial_analysis, risk_analysis] -> decision_synthesis (Person 5) -> END
"""

from __future__ import annotations

from typing import List, Union
from langgraph.graph import END, START, StateGraph

from backend.app.orchestrator.nodes import (
    comparable_properties_node,
    decision_synthesis_node,
    financial_analysis_node,
    input_validation_node,
    market_analysis_node,
    risk_analysis_node,
)
from backend.app.orchestrator.state import OrchestratorState


def route_after_input_validation(state: OrchestratorState) -> Union[List[str], str]:
    """Conditional gatekeeper: Aborts immediately if input validation fails;
    otherwise fans out to initial analysis branches in parallel.
    """
    if state.get("should_abort", False):
        return END
    return ["market_analysis", "comparable_properties", "risk_analysis"]


def build_orchestrator_graph():
    """Builds and compiles the StateGraph workflow."""
    builder = StateGraph(OrchestratorState)

    builder.add_node("input_validation", input_validation_node)
    builder.add_node("market_analysis", market_analysis_node)
    builder.add_node("comparable_properties", comparable_properties_node)
    builder.add_node("financial_analysis", financial_analysis_node)
    builder.add_node("risk_analysis", risk_analysis_node)
    builder.add_node("decision_synthesis", decision_synthesis_node)

    builder.add_edge(START, "input_validation")
    builder.add_conditional_edges("input_validation", route_after_input_validation)

    # Sequential dependency: Financial analysis leverages Comps valuation
    builder.add_edge("comparable_properties", "financial_analysis")

    # Convergence barrier: Person 5 Final Decision Agent waits for all analytical branches
    builder.add_edge("market_analysis", "decision_synthesis")
    builder.add_edge("financial_analysis", "decision_synthesis")
    builder.add_edge("risk_analysis", "decision_synthesis")

    builder.add_edge("decision_synthesis", END)

    return builder.compile()
