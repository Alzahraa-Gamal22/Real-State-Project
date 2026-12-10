"""Shared State Schema for the LangGraph Investment Orchestrator Workflow."""

from __future__ import annotations

import operator
from enum import Enum
from typing import Annotated, Any, Dict, List, Optional, TypedDict

from backend.app.schemas.contracts import (
    ComparablePropertiesOutput,
    FinalRecommendationOutput,
    FinancialAnalysisOutput,
    MarketAnalysisOutput,
    PropertyInput,
    RiskAnalysisOutput,
)


class NodeExecutionStatus(str, Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    SKIPPED = "SKIPPED"


def merge_dicts(current: Dict[str, Any], update: Dict[str, Any]) -> Dict[str, Any]:
    """Reducer that merges concurrent dictionary updates from parallel nodes."""
    res = dict(current or {})
    res.update(update or {})
    return res


def merge_warnings(current: List[str], update: List[str]) -> List[str]:
    """Reducer that deduplicates and appends warnings."""
    res = list(current or [])
    for item in (update or []):
        if item not in res:
            res.append(item)
    return res


class OrchestratorState(TypedDict, total=False):
    """The central state dictionary passed between all nodes in the LangGraph."""

    # 1. Inputs
    property_input: Optional[PropertyInput]
    raw_input_data: Optional[Dict[str, Any]]

    # 2. Agent Outputs
    market_analysis: Optional[MarketAnalysisOutput]
    comparable_properties: Optional[ComparablePropertiesOutput]
    financial_analysis: Optional[FinancialAnalysisOutput]
    risk_analysis: Optional[RiskAnalysisOutput]

    # 3. Decision & Delivery (Person 5)
    final_recommendation: Optional[FinalRecommendationOutput]

    # 4. Observability & Control Flow
    execution_status: Annotated[Dict[str, str], merge_dicts]
    retry_counts: Annotated[Dict[str, int], merge_dicts]
    errors: Annotated[List[Dict[str, Any]], operator.add]
    data_quality_warnings: Annotated[List[str], merge_warnings]
    should_abort: bool
    abort_reason: Optional[str]
