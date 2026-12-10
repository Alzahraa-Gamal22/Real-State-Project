"""Shared State Schema for the Investment Orchestrator Workflow.

Uses TypedDict compatible with LangGraph. Employs Annotated reducer channels
so parallel nodes can concurrently update execution status, telemetry, errors,
and warnings without channel collision.
"""

from typing import TypedDict, Optional, List, Dict, Any, Annotated
import operator
from enum import Enum

from orchestrator.contracts import (
    PropertyInput,
    MarketAnalysisOutput,
    ComparablePropertiesOutput,
    FinancialAnalysisOutput,
    RiskAnalysisOutput,
    FinalRecommendationOutput,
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
    
    # 1. Inputs (Provided at workflow launch)
    property_input: Optional[PropertyInput]
    raw_input_data: Optional[Dict[str, Any]]
    
    # 2. Agent Outputs (Populated as nodes finish)
    market_analysis: Optional[MarketAnalysisOutput]
    comparable_properties: Optional[ComparablePropertiesOutput]
    financial_analysis: Optional[FinancialAnalysisOutput]
    risk_analysis: Optional[RiskAnalysisOutput]
    
    # 3. Decision & Delivery
    final_recommendation: Optional[FinalRecommendationOutput]
    
    # 4. Observability & Control Flow (Managed concurrently by reducers)
    execution_status: Annotated[Dict[str, str], merge_dicts]
    retry_counts: Annotated[Dict[str, int], merge_dicts]
    errors: Annotated[List[Dict[str, Any]], operator.add]
    data_quality_warnings: Annotated[List[str], merge_warnings]
    should_abort: bool
    abort_reason: Optional[str]
