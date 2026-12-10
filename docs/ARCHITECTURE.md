# System Architecture & Integration Changelog

## 1. Shared State (`OrchestratorState`)
Defined in `backend/app/orchestrator/state.py` using `TypedDict` and LangGraph `Annotated` reducers:
- `property_input: PropertyInput`
- `market_analysis: MarketAnalysisOutput` (Person 2)
- `comparable_properties: ComparablePropertiesOutput` (Person 3)
- `financial_analysis: FinancialAnalysisOutput` (Person 4)
- `risk_analysis: RiskAnalysisOutput` (Person 4)
- `final_recommendation: FinalRecommendationOutput` (Person 5)
- Concurrent reducers: `execution_status` (`merge_dicts`), `retry_counts` (`merge_dicts`), `errors` (`operator.add`), `data_quality_warnings` (`merge_warnings`), `should_abort`, `abort_reason`.

## 2. Teammate Integration Notes
- **Person 1 (`src/orchestrator/` -> `backend/app/orchestrator/`):** Preserved exact LangGraph DAG (`input_validation` -> parallel `market_analysis`, `comparable_properties`, `risk_analysis` -> sequential `financial_analysis` -> barrier `decision_synthesis`), retry wrapper (`execute_with_retry`), and circuit breaker. Replaced mock registry entries with thread-safe lazy singletons (`get_agent()`).
- **Person 2 (`agentic_ai_depi_person_two-main/` -> `backend/app/agents/market_agent.py`):** Preserved optional `run_market_research` (Groq + DuckDuckGo) hook while replacing the deterministic length-based fallback with real Egyptian `market_snapshot.csv`, `aqarmap_market_snapshot.csv`, `market_index_monthly.csv`, and empirical cleaned dataset medians.
- **Person 3 (`comps_agent_project/` -> `backend/app/agents/comps_agent_adapter.py`):** Directly instantiates `CompsAgent` for both `real` and `synthetic` corpora. Enriched the `real` corpus in memory with standardized Egyptian cities (`1,254` known city rows) so `same_city` matching operates effectively on real listings, and converts `price_gap_pct` ratio to percentage (`price_discrepancy_pct`).
- **Person 4 (`agent4/` -> `backend/app/agents/financial_risk_agent.py`):** Directly calls `get_property_bundle`, `calculate_financials`, `scenario_analysis`, and `assess_risk` for `EGP-*` synthetic records, and runs dynamic institutional underwriting + 9-dimension risk scoring through the same formulas for real and user-submitted properties.
- **Person 5 (`backend/app/agents/decision_agent.py`):** Implemented the missing Final Decision Agent (`FinalDecisionAgent`), scoring Valuation (30%), Financial Returns (30%), Market Fundamentals (20%), and Risk & Legal Safety (20% + knockout guardrails) to output `BUY | HOLD | SELL`, expected returns, target entry price, and structured reports.
