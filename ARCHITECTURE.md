# System Architecture — Autonomous Real Estate Investment Intelligence

This document describes the **actual implemented architecture** across `backend/app/`, `frontend/src/`, and preserved teammate modules (`src/orchestrator/`, `agentic_ai_depi_person_two-main/`, `comps_agent_project/`, `agent4/`).

---

## 1. High-Level Component Architecture

```mermaid
flowchart LR
    U["Investor Browser (React 19 + TS + Recharts :5173)"] -->|"REST JSON /api/* & /health (Vite Proxy)"| API["FastAPI Server (uvicorn :8000)"]
    API -->|"Read / Filter / Aggregate"| REPO["PropertyRepository (Pandas CSV Loader)"]
    REPO --> DATA[("data/processed/*.csv & data_quality_report.json")]
    API -->|"Trigger Analysis"| SVC["AnalysisService"]
    SVC -->|"invoke(OrchestratorState)"| LG["LangGraph StateGraph (backend/app/orchestrator)"]

    subgraph LG_NODES["LangGraph Execution DAG"]
        IV["1. input_validation_node"] -->|"should_abort=False (Parallel Fan-Out)"| MKT["2. market_analysis_node (IntegratedMarketAgent)"]
        IV -->|"Parallel"| CMP["3. comparable_properties_node (IntegratedCompsAgent)"]
        IV -->|"Parallel"| RSK["5. risk_analysis_node (IntegratedFinancialRiskAgent)"]
        CMP -->|"Sequential Dependency"| FIN["4. financial_analysis_node (IntegratedFinancialRiskAgent)"]
        MKT --> DEC["6. decision_synthesis_node (FinalDecisionAgent)"]
        FIN --> DEC
        RSK --> DEC
    end

    LG -->|"format_final_output"| FMT["JSON Payload Formatter"]
    FMT -->|"Persist Report"| DB[("SQLite DB (backend/real_estate_intelligence.db)")]
    API -->|"Query History / Markdown"| DB
```

---

## 2. Main Components & Code Locations

| Layer | File(s) | Responsibility |
| :--- | :--- | :--- |
| **Presentation (SPA)** | `frontend/src/App.tsx`, `Layout.tsx`, `pages/*.tsx` | 7-route investor interface (`Dashboard`, `Explore`, `Compare`, `Market Insights`, `Risk Analysis`, `Reports`, `Settings`). |
| **API Gateway** | `backend/app/main.py`, `backend/app/api/routes.py` | FastAPI app with CORS middleware, lifespan data preloading, and 9 REST endpoints. |
| **Business Services** | `backend/app/services/property_service.py`, `analysis_service.py` | Pagination/search/aggregations over CSVs; merges request overrides with stored property attributes and invokes LangGraph. |
| **Orchestration Layer** | `backend/app/orchestrator/{graph,nodes,state,output_formatter}.py` | Compiled `StateGraph(OrchestratorState)` managing parallel/sequential execution, retries, circuit breaking, and state reduction. |
| **Domain Agents** | `backend/app/agents/{market_agent,comps_agent_adapter,financial_risk_agent,decision_agent}.py` | Wrappers around teammate modules (`agentic_ai_depi_person_two-main/`, `comps_agent_project/`, `agent4/`) + new `FinalDecisionAgent`. |
| **Persistence** | `backend/app/database/db.py` | SQLAlchemy ORM (`AnalysisRecord` -> `analyses` table) storing indexed KPIs and full JSON payloads. |
| **Legacy Standalone** | `src/orchestrator/`, `main.py` | Original Person 1 mock orchestrator (`BUY | NEGOTIATE | AVOID`) preserved for regression tests (`tests/test_orchestrator.py`). |

---

## 3. Shared State & Memory Management (`OrchestratorState`)

Defined in `backend/app/orchestrator/state.py:44-67` using `TypedDict(total=False)` with LangGraph `Annotated` channel reducers so parallel branches do not overwrite each other:

| Channel | Type / Reducer | Writers |
| :--- | :--- | :--- |
| `property_input` | `Optional[PropertyInput]` | Initialized before `graph.invoke()` |
| `market_analysis` | `Optional[MarketAnalysisOutput]` | `market_analysis_node` |
| `comparable_properties` | `Optional[ComparablePropertiesOutput]` | `comparable_properties_node` |
| `financial_analysis` | `Optional[FinancialAnalysisOutput]` | `financial_analysis_node` |
| `risk_analysis` | `Optional[RiskAnalysisOutput]` | `risk_analysis_node` |
| `final_recommendation` | `Optional[FinalRecommendationOutput]` | `decision_synthesis_node` |
| `execution_status` | `Annotated[Dict[str, str], merge_dicts]` | Every node (`SUCCESS`, `FAILED`, `SKIPPED`) |
| `retry_counts` | `Annotated[Dict[str, int], merge_dicts]` | Nodes 2–6 |
| `errors` | `Annotated[List[Dict[str, Any]], operator.add]` | Any failing node |
| `data_quality_warnings` | `Annotated[List[str], merge_warnings]` (deduplicated append) | `input_validation`, `comparable_properties`, `financial_analysis` |
| `should_abort`, `abort_reason` | `bool`, `Optional[str]` | `input_validation_node` |

**Memory Management:**
- `PropertyRepository` holds the `7,139`-row DataFrame and supporting CSVs in process memory as a module-level singleton (`routes.py:21-29`).
- `AGENT_REGISTRY` (`nodes.py:34-61`) caches lazy-initialized singletons protected by `threading.Lock()`. `IntegratedCompsAgent` holds two float32 embedding matrices (`4,620` real rows + `2,500` synthetic rows) in RAM.
- Conversation/session memory across HTTP calls is stored in SQLite (`analyses` table), not in LangGraph checkpoints (`MemorySaver` is not used).

---

## 4. Data Flow & Execution Sequence

1. **Request Intake (`POST /api/analyze`):** `routes.py:80` validates `AnalyzePropertyRequest` via Pydantic.
2. **Input Construction (`analysis_service.py:24-88`):** If `listing_id` matches `properties_master_cleaned.csv`, loads stored attributes and applies explicit overrides; otherwise validates required custom fields (`location`, `area_sqm`, `asking_price_egp`) and constructs `PropertyInput`.
3. **Validation Gate (`nodes.py:85-120`):** Rejects `asking_price_egp <= 0` or `area_sqm <= 10` (`should_abort=True` -> routes to `END` -> HTTP `400`).
4. **Parallel Execution Stage (`graph.py:28`):**
   - `market_analysis_node` queries `market_snapshot.csv`, `aqarmap_market_snapshot.csv`, `market_index_monthly.csv`, and empirical medians.
   - `comparable_properties_node` embeds the target into `FeatureEmbedder`, queries `NumpyStore` (excluding target ID), and computes weighted median fair value.
   - `risk_analysis_node` loads stored `risk_features.csv` (for `EGP-*`) or computes 9 dynamic risk scores.
5. **Sequential Stage (`graph.py:50`):** `financial_analysis_node` waits for `comparable_properties_node` so benchmark rental estimates anchor to `estimated_fair_market_value_egp`.
6. **Barrier Convergence (`graph.py:53-55`):** `decision_synthesis_node` waits for `market_analysis`, `financial_analysis`, and `risk_analysis`, then runs `FinalDecisionAgent.evaluate(...)`.
7. **Persistence & Response (`analysis_service.py:102-105`):** `format_final_output` converts state to JSON, `save_analysis` writes to SQLite `analyses`, and FastAPI returns HTTP `200`.

---

## 5. Error Handling & Dependencies Between Agents

- **Node-Level Retries (`nodes.py:64-80`):** `execute_with_retry` runs up to `max_retries=2` (3 attempts) with exponential backoff (`0.2s * 2^attempt`) for nodes 2–5, and `max_retries=1` for `decision_synthesis`.
- **Graceful Degradation:** If a single analytical node throws after retries, its `execution_status` is set to `FAILED`, the error is appended to `state["errors"]`, and remaining parallel nodes continue.
- **Critical Gatekeeper (`decision_agent.py:39-57`):** Only if **both** `comparable_properties` and `financial_analysis` are missing does `FinalDecisionAgent` issue an automatic `SELL` (`confidence=0.20`) due to insufficient evidence.
- **Known Dependency Gap:** `risk_analysis_node` executes in parallel with `market_analysis_node`, so `assess_risk(prop)` receives `market=None` (`nodes.py:232`) instead of using Person 2's live district demand and volatility scores.
