# Multi-Agent System — Detailed Agent Documentation

This document details every agent across both the **active integrated backend** (`backend/app/`) and the **original/standalone teammate folders** (`src/orchestrator/`, `agentic_ai_depi_person_two-main/`, `comps_agent_project/`, `agent4/`).

---

## Summary Matrix

| Agent | Role | Active Implementation | LLM / Model Used | Status |
| :--- | :--- | :--- | :--- | :--- |
| **1. Orchestrator Agent** | Person 1 | `backend/app/orchestrator/` (legacy mock version in `src/orchestrator/`) | None (LangGraph deterministic DAG) | **Implemented** |
| **2. Market Research Agent** | Person 2 | `backend/app/agents/market_agent.py` wrapping `agentic_ai_depi_person_two-main/market_agent.py` | Optional `llama-3.1-8b-instant` via `ChatGroq` (**inactive** by default) | **Implemented (Dataset Fallback Active)** |
| **3. Comparable Properties Agent** | Person 3 | `backend/app/agents/comps_agent_adapter.py` wrapping `comps_agent_project/comps_agent/` | Hand-weighted feature vector + L2 `NumpyStore` (optional `ChromaDB` not installed) | **Implemented** |
| **4. Financial Analysis Agent** | Person 4 | `backend/app/agents/financial_risk_agent.py` wrapping `agent4/financial_model.py` | None (Deterministic financial math & bisection IRR) | **Implemented** |
| **5. Risk Agent** | Person 4 | `backend/app/agents/financial_risk_agent.py` wrapping `agent4/risk_agent.py` | None (Rule-based 9-dimension weighted scoring) | **Implemented** |
| **6. Final Decision Agent** | Person 5 | `backend/app/agents/decision_agent.py` | None (Deterministic 4-pillar weighted scoring + guardrails) | **Implemented (Newly Built)** |

---

## Agent 1: Orchestrator Agent (Person 1)

1. **Agent Name:** Investment Orchestrator (`build_orchestrator_graph`).
2. **Main Responsibility:** Coordinates intake validation, parallel/sequential execution across analytical nodes, retries, error telemetry, state reduction, and standardized payload formatting.
3. **Input Data:** Initial `OrchestratorState` containing `property_input: PropertyInput`, empty `execution_status`, `retry_counts`, `errors`, `data_quality_warnings`.
4. **Output Data:** Complete `OrchestratorState` formatted via `format_final_output()` (`backend/app/orchestrator/output_formatter.py`).
5. **Tools Used:** `langgraph.graph.StateGraph`, `execute_with_retry`, `threading.Lock` for thread-safe lazy initialization (`get_agent`).
6. **LLM / Model Used:** None.
7. **Prompt Engineering Approach:** Not applicable (deterministic state-machine routing).
8. **Main Functions & Classes:**
   - `OrchestratorState`, `NodeExecutionStatus`, `merge_dicts`, `merge_warnings` (`backend/app/orchestrator/state.py`)
   - `build_orchestrator_graph()`, `route_after_input_validation()` (`backend/app/orchestrator/graph.py`)
   - `get_agent()`, `execute_with_retry()`, `input_validation_node()`, `market_analysis_node()`, `comparable_properties_node()`, `financial_analysis_node()`, `risk_analysis_node()`, `decision_synthesis_node()` (`backend/app/orchestrator/nodes.py`)
   - `format_final_output()` (`backend/app/orchestrator/output_formatter.py`)
9. **Communication with Other Agents:** Reads/writes `OrchestratorState` channels; invokes agents via `AGENT_REGISTRY` using standardized method names (`analyze`, `find_comparables`, `evaluate_returns`, `assess_risk`, `evaluate`).
10. **Error Handling & Fallback Mechanisms:** Circuit breaker (`input_validation_node` sets `should_abort=True` on missing input, `asking_price_egp <= 0`, or `area_sqm <= 10`). Downstream nodes retry up to `2` times (`0.2s * 2^attempt` backoff) and record `FAILED` status + error dict without crashing sibling parallel branches.
11. **Current Implementation Status:** **Fully implemented** in both `backend/app/orchestrator/` (real agents) and `src/orchestrator/` (mock agents).

---

## Agent 2: Market Research Agent (Person 2)

1. **Agent Name:** `IntegratedMarketAgent` (wrapping `agentic_ai_depi_person_two-main/market_agent.py`).
2. **Main Responsibility:** Evaluates Egyptian district pricing benchmarks, 12-month growth, 3-year CAGR, buyer demand, volatility, local amenities, and 2022–2026 monthly price index series.
3. **Input Data:** `PropertyInput` (`city`, `location`, `property_type`).
4. **Output Data:** `MarketAnalysisOutput` (`market_segment`, `location`, `avg_price_per_sqm_egp`, `market_trend`, `quarterly_growth_rate_pct`, `price_growth_12m_pct`, `price_cagr_3y_pct`, `area_demand_level`, `demand_score_0_100`, `market_volatility_score_0_100`, `rental_yield_estimate`, `key_amenities`, `monthly_trend_series`, `data_confidence`, `data_origin`, `notes`).
5. **Tools Used:**
   - Active default: Pandas lookups on `market_snapshot.csv`, `aqarmap_market_snapshot.csv`, `market_index_monthly.csv`, and `properties_master_cleaned.csv`.
   - Optional (inactive): `DuckDuckGoSearchRun` (`langchain_community`) + `ChatGroq` (`langchain_groq`) in `agentic_ai_depi_person_two-main/market_agent.py:8-64`.
6. **LLM / Model Used:** `ChatGroq(model="llama-3.1-8b-instant", temperature=0.2)` with `.with_structured_output(MarketAnalysisOutput)` — **currently inactive** (`ENABLE_WEB_SEARCH=false`, `GROQ_API_KEY=""`, and `langchain_groq` is not installed in `.venv_win`).
7. **Prompt Engineering Approach:** In standalone `agentic_ai_depi_person_two-main/market_agent.py:41-56`: system role prompt (*"expert Real Estate Market Research Agent in Egypt"*) + human prompt injecting `{location}` and `{search_data}` with Pydantic structured output binding. Not executed in default offline mode.
8. **Main Functions & Classes:**
   - `IntegratedMarketAgent` (`_match_snapshot`, `_get_monthly_series`, `_empirical_listing_benchmark`, `analyze`) in `backend/app/agents/market_agent.py`
   - `run_market_research`, `generate_market_chart` in `agentic_ai_depi_person_two-main/market_agent.py`
9. **Communication with Other Agents:** Runs in parallel with `comparable_properties` and `risk_analysis`; writes `state["market_analysis"]` consumed by `decision_synthesis_node`.
10. **Error Handling & Fallback Mechanisms:** If `ENABLE_WEB_SEARCH` + `GROQ_API_KEY` fail or are disabled, falls back to blended `0.6 * snapshot_ppsm + 0.4 * empirical_median_ppsm`, then city/district snapshot, then Aqarmap observed benchmark, then Greater Cairo baseline `32,000 EGP/m²`. *(Note: unused standalone `agentic_ai_depi_person_two-main/market_agent.py:67` still has `35000.0 + len(location_name)*800`.)*
11. **Current Implementation Status:** **Implemented and active** via dataset-backed intelligence; live web/LLM branch is optional/inactive.

---

## Agent 3: Comparable Properties Agent (Person 3)

1. **Agent Name:** `IntegratedCompsAgent` wrapping `CompsAgent` (`comps_agent_project/comps_agent/agent.py`).
2. **Main Responsibility:** Retrieves comparable Egyptian property listings via vector similarity and hard attribute filters, estimates fair market value and calibrated 80% price range, and calculates asking-price discrepancy.
3. **Input Data:** `PropertyInput` (`listing_id`, `city`, `location`, `property_type`, `area_sqm`, `bedrooms`, `bathrooms`, `floor_level`, `property_age_years`, `finishing_level`, `view`, `seller_type`, `asking_price_egp`, `is_synthetic`).
4. **Output Data:** `ComparablePropertiesOutput` (`status`, `corpus`, `scope`, `matched_comps_count`, `estimated_fair_market_value_egp`, `comp_avg_price_per_sqm_egp`, `value_range_low_egp`, `value_range_high_egp`, `price_discrepancy_pct`, `valuation_signal`, `comparables_summary`, `confidence_score`, `confidence_label`, `explanation`, `warnings`).
5. **Tools Used:** `FeatureEmbedder` (`embedding.py`), `NumpyStore` (or optional `ChromaStore` in `store.py`), `weighted_quantile` & `confidence` (`valuation.py`), `load_corpus` (`data.py`).
6. **LLM / Model Used:** **None.** Uses deterministic numerical/categorical feature embedding (`Dim` = numeric z-scores + one-hot categories) and exact L2 distance.
7. **Prompt Engineering Approach:** Not applicable (no LLM). Explanations are Python f-strings in `CompsAgent._explain()` (`agent.py:200-209`).
8. **Main Functions & Classes:**
   - `IntegratedCompsAgent` (`_enrich_real_corpus_cities`, `find_comparables`) in `backend/app/agents/comps_agent_adapter.py`
   - `CompsAgent` (`calibrate`, `run`, `run_state`, `_resolve`, `_scopes`, `_hard_filter`, `_estimate`, `_why`, `_explain`) in `comps_agent_project/comps_agent/agent.py`
   - `FeatureEmbedder` (`embedding.py`), `NumpyStore` / `ChromaStore` (`store.py`), `weighted_quantile` / `confidence` (`valuation.py`)
9. **Communication with Other Agents:** Writes `state["comparable_properties"]`. `financial_analysis_node` runs **sequentially after** `comparable_properties_node` (`graph.py:50`) and uses `estimated_fair_market_value_egp` as the rent valuation base. Also consumed by `decision_synthesis_node`.
10. **Error Handling & Fallback Mechanisms:**
    - Scope ladder fallback: `same_location` -> `same_city` -> `global` (requiring `>= 3` comps after hard filtering `area ±35%`, `bedrooms ±1`, same `property_type`).
    - Corpus fallback (`comps_agent_adapter.py:86-90`): if `real` corpus returns `insufficient_comps`, retries against `syn_agent`.
    - If still `< 3` comps, returns `status="insufficient_comps"`, defaults fair value to `asking_price_egp` (`discrepancy=0.0%`), `confidence_score=0.25`, and withholds valuation signal when `confidence_label == "low"`.
11. **Current Implementation Status:** **Fully implemented and active** (`real_agent` enriched with `1,254` inferred cities + `syn_agent`).

---

## Agent 4: Financial Analysis Agent (Person 4 — Financial Module)

1. **Agent Name:** `IntegratedFinancialRiskAgent.evaluate_returns` wrapping `agent4/financial_model.py` & `agent4/data_loader.py`.
2. **Main Responsibility:** Computes rental income, vacancy loss, operating expenses, NOI, gross/net rental yields, cap rate, cash-on-cash ROI, DSCR, 5-year unlevered/levered IRR, and 3 vacancy sensitivity scenarios.
3. **Input Data:** `PropertyInput` + optional `ComparablePropertiesOutput` (`estimated_fair_market_value_egp`).
4. **Output Data:** `FinancialAnalysisOutput` (monthly/annual rent, vacancy rate, effective rent, opex, NOI, yields, annual cashflow, cap rate, CoC ROI, debt service, cash invested, DSCR, 5Y unlevered/levered IRR, `scenario_analysis`, `assumptions_used`, `financial_data_type`).
5. **Tools Used:** `agent4/data_loader.py` (`load_data`, `get_property_bundle`), `agent4/financial_model.py` (`calculate_financials`, `scenario_analysis`), internal `_estimate_dynamic_financial_row` & `_approx_irr` bisection solver.
6. **LLM / Model Used:** None.
7. **Prompt Engineering Approach:** Not applicable.
8. **Main Functions & Classes:**
   - `IntegratedFinancialRiskAgent` (`_has_stored_bundle`, `_estimate_dynamic_financial_row`, `_approx_irr`, `evaluate_returns`) in `backend/app/agents/financial_risk_agent.py`
   - `calculate_financials`, `scenario_analysis`, `safe_float` in `agent4/financial_model.py`
9. **Communication with Other Agents:** Depends on `comparable_properties` (`comps.estimated_fair_market_value_egp`); writes `state["financial_analysis"]` consumed by `decision_synthesis_node`.
10. **Error Handling & Fallback Mechanisms:** For `EGP-*` IDs without custom overrides, reads stored `financial_inputs.csv`. For real/custom properties or user-overridden financing/rent inputs, computes benchmark projections dynamically; if `comps` failed or returned `0`, falls back to `prop.asking_price_egp`. `_approx_irr` returns `None` if NPV sign does not bracket zero in `[-0.49, 1.50]`.
11. **Current Implementation Status:** **Fully implemented and active.**

---

## Agent 5: Risk Assessment Agent (Person 4 — Risk Module)

1. **Agent Name:** `IntegratedFinancialRiskAgent.assess_risk` wrapping `agent4/risk_agent.py`.
2. **Main Responsibility:** Scores 9 property/market/legal risk dimensions (`0–100`), assigns overall risk score (`1–10` and `0–100`), detects knockout flags, assesses legal/delivery/liquidity risks, and generates due-diligence mitigations.
3. **Input Data:** `PropertyInput` (and optional `MarketAnalysisOutput`, though `None` in current parallel graph).
4. **Output Data:** `RiskAnalysisOutput` (`overall_risk_score`, `risk_score_0_100`, `risk_level`, `knockout_flag`, `legal_risk_status`, `developer_delivery_risk`, `liquidity_risk`, `dimensions`, `risk_flags`, `mitigations`, `risk_data_type`).
5. **Tools Used:** `agent4/risk_agent.py` (`assess_risk`), `agent4/data_loader.py` (`get_property_bundle`).
6. **LLM / Model Used:** None.
7. **Prompt Engineering Approach:** Not applicable.
8. **Main Functions & Classes:** `IntegratedFinancialRiskAgent.assess_risk` (`backend/app/agents/financial_risk_agent.py:258-342`), `assess_risk` (`agent4/risk_agent.py:3-66`).
9. **Communication with Other Agents:** Runs in parallel with `market_analysis` and `comparable_properties`; writes `state["risk_analysis"]` consumed by `decision_synthesis_node`.
10. **Error Handling & Fallback Mechanisms:** Reads `risk_features.csv` for `EGP-*` IDs; dynamically computes 9 dimensions for real/custom properties. Flags dimensions `>= 50` (`agent4/risk_agent.py:26`).
11. **Current Implementation Status:** **Fully implemented and active.**

---

## Agent 6: Final Decision Agent (Person 5 — Completed Missing Component)

1. **Agent Name:** `FinalDecisionAgent` (`backend/app/agents/decision_agent.py`).
2. **Main Responsibility:** Aggregates Market, Comps, Financial, and Risk outputs into a transparent multi-criteria investment score (`0–100`), `BUY | HOLD | SELL` verdict, target entry price, executive summary, expected returns, risk summary, drivers, mitigations, and `structured_report`.
3. **Input Data:** `PropertyInput`, `MarketAnalysisOutput`, `ComparablePropertiesOutput`, `FinancialAnalysisOutput`, `RiskAnalysisOutput`, `data_quality_warnings`.
4. **Output Data:** `FinalRecommendationOutput`.
5. **Tools Used:** Pure Python multi-pillar scoring matrix (`0.30*valuation + 0.30*financial + 0.20*market + 0.20*risk_safety`) + hard knockout/overpricing guardrails.
6. **LLM / Model Used:** None.
7. **Prompt Engineering Approach:** Not applicable (template-based executive summaries populated with verified numeric outputs).
8. **Main Functions & Classes:** `FinalDecisionAgent.evaluate()` (`backend/app/agents/decision_agent.py:27-237`).
9. **Communication with Other Agents:** Barrier node waiting for `market_analysis`, `financial_analysis`, and `risk_analysis` (`graph.py:53-55`); writes `state["final_recommendation"]`.
10. **Error Handling & Fallback Mechanisms:** Gatekeeper checks `if not financials and not comps` -> immediately returns `SELL` with `confidence=0.20` and `decision_score=15.0`. If individual optional branches (`market` or `risk`) failed, defaults missing pillar values neutrally (`60.0` market demand / `5.0` risk).
11. **Current Implementation Status:** **Fully implemented and active** (created during integration to complete the missing Person 5 slot).

---

## Duplicated Responsibilities, Unnecessary Agents & Integration Gaps

1. **Duplicated Orchestrator Packages:** Both `src/orchestrator/` (using `Mock*Agent`s and `BUY | NEGOTIATE | AVOID`) and `backend/app/orchestrator/` (using real integrated agents and `BUY | HOLD | SELL`) exist side-by-side. `main.py` still runs the mock `src/orchestrator/` pipeline (`sample_orchestrator_output.json`).
2. **Legacy Standalone Entrypoints:** `agentic_ai_depi_person_two-main/app.py` (Streamlit UI), `agent4/agent4_runner.py` (CLI), and `comps_agent_project/demo.py` remain standalone; only their core functions/classes are imported into `backend/app/agents/`.
3. **Agent Numbering Overlap (Person 4 vs. Person 5):** `src/orchestrator/contracts.py:61,76` labeled Financial as Person 4 and Risk as Person 5, whereas `agent4/` implemented both Financial and Risk, and the integrated architecture assigns Final Decision Synthesis to Person 5.
4. **Missing Parallel-to-Risk Context (`nodes.py:232`):** Because `risk_analysis_node` runs in parallel with `market_analysis_node`, `assess_risk` receives `market=None` and cannot use Person 2's actual district volatility or demand score on real/custom properties.
5. **Verdict Label Divergence (`SELL` vs. `AVOID`):** `FinalDecisionAgent` outputs `"SELL"`, whereas the redesigned React frontend (`frontend/src/utils/propertyVisuals.ts:29-31`) translates `"SELL"` into `"AVOID"` for end users.
