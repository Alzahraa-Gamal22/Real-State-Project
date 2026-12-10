# Evaluation & Testing Report — Evidence-Based Audit

All results in this report were directly observed by executing the repository's existing test suites, backtest script, and frontend build on **2026-12-10**. Metrics not implemented in the codebase are explicitly marked **NOT EVALUATED**.

---

## 1. Automated Pytest Suite Execution (System, Agent, & API Tests)

**Command Executed:**
```powershell
.\.venv_win\Scripts\python.exe -m pytest tests agent4/tests comps_agent_project/tests backend/tests -v
```
**Observed Outcome:** **`29 passed, 1 warning in 56.66s`** (exit code `0`).

| Test Suite | Tests Passed | What It Verifies | Source File |
| :--- | :---: | :--- | :--- |
| Original Orchestrator Suite | **6 / 6** | Mock end-to-end LangGraph execution, missing/negative input gating, agent crash recovery, dual-failure `AVOID` gatekeeper, `BUY` vs `NEGOTIATE` logic, formatter schema. | `tests/test_orchestrator.py` |
| Financial & Risk Agent Suite | **4 / 4** | Exact 2,500-row ID matching across `listings`/`financial`/`risk`, `EGP-000001` output structure & 3 scenarios, `KeyError` on unknown ID, non-null 5Y IRR across all 2,500 rows. | `agent4/tests/test_agent4.py` |
| Comps Agent Suite | **11 / 11** | Self-exclusion (no target price leakage across 40 IDs), price-invariance when changing target asking price, `same_city` fallback, safe `insufficient_comps`, LangGraph `run_state`, real corpus dedup & junk location exclusion, global scope confidence flagging. | `comps_agent_project/tests/test_comps_agent.py` |
| Integrated System & API Suite | **8 / 8** | Dataset `>= 3,000` real records & provenance checks, Person 2–5 individual agent contracts, knockout -> `SELL`, dual failure -> `SELL`, orchestrator failure recovery, FastAPI `/health`, `/api/properties`, `/api/properties/{id}`, `/api/analyze` across 4 cities/types (`REAL-000001`, `AQM-NC-001`, `EGP-000001`, custom `Duplex` in Sheikh Zayed), `/api/analysis/{id}`, `/api/reports/{id}/markdown`, `422` invalid input rejection, `/api/dashboard/summary`. | `backend/tests/test_integrated_system.py` |

---

## 2. Valuation / Comparable Retrieval Backtest (`comps_agent_project/evaluate.py`)

**Command Executed:**
```powershell
.\.venv_win\Scripts\python.exe comps_agent_project\evaluate.py --corpus both --n 400
```
**Methodology:** Leave-one-out backtest (`random_state=0`, `n=400` sampled properties per corpus) predicting each property's asking price strictly from peer listings (excluding target ID and never using target asking price), compared against the `comps_engine.py` baseline.

### A. Synthetic Corpus (`listings_master.csv`, 2,500 rows)
- **Coverage:** `399 / 400` estimated (`same_location: 393`, `same_city: 5`, `global: 1`)
- **CompsAgent Metrics:**
  - `MAPE`: **`0.110` (11.0%)**
  - `MedAPE`: **`0.093` (9.3%)**
  - `within10%`: **`0.531` (53.1%)**
  - `within20%`: **`0.855` (85.5%)**
  - `bias (median signed err)`: **`+0.001` (+0.1%)**
  - `range_coverage` (target `0.80`): **`0.784` (78.4%)**
  - `median_range_width`: **`0.345` (34.5%)**
- **By Confidence Label (`MedAPE / n`):** `high: 0.093 (n=362)`, `medium: 0.091 (n=35)`, `low: 0.038 (n=2)`.
- **Baseline (`comps_engine.py`) Comparison on Same 399 Rows:**
  - CompsAgent: `MAPE 0.110`, `MedAPE 0.093`, `within10% 0.531`, `within20% 0.855`
  - Baseline: `MAPE 0.127`, `MedAPE 0.109`, `within10% 0.449`, `within20% 0.805`

### B. Real Corpus (`comps_real_clean.csv`, 4,620 raw rows before city enrichment)
- **Coverage:** `400 / 400` estimated (`global: 289`, `same_location: 111`)
- **CompsAgent Metrics:**
  - `MAPE`: **`0.276` (27.6%)**
  - `MedAPE`: **`0.141` (14.1%)**
  - `within10%`: **`0.412` (41.2%)**
  - `within20%`: **`0.585` (58.5%)**
  - `bias (median signed err)`: **`-0.005` (-0.5%)**
  - `range_coverage` (target `0.80`): **`0.818` (81.8%)**
  - `median_range_width`: **`1.058` (105.8% — very wide range due to `72.25%` global fallbacks)**
- **By Confidence Label (`MedAPE / n`):** `high: 0.048 (n=107)`, `medium: 0.156 (n=144)`, `low: 0.266 (n=149)`.
- **Baseline (`comps_engine.py`) Comparison on Same 400 Rows:**
  - CompsAgent: `MAPE 0.276`, `MedAPE 0.141`, `within10% 0.412`, `within20% 0.585`
  - Baseline: `MAPE 0.345`, `MedAPE 0.191`, `within10% 0.318`, `within20% 0.525`

---

## 3. Evaluation Matrix by Category (Implemented vs. NOT EVALUATED)

### A. ML Evaluation
| Metric | Status | Result / Evidence |
| :--- | :--- | :--- |
| `MAE` | **NOT EVALUATED** | Only relative percentage errors (`MAPE`, `MedAPE`) are computed in `evaluate.py`. |
| `MSE` / `RMSE` | **NOT EVALUATED** | Not implemented. |
| `R²` | **NOT EVALUATED** | Not implemented. |
| `Accuracy`, `Precision`, `Recall`, `F1` | **NOT EVALUATED** | No classification model or ground-truth BUY/HOLD/SELL labels exist. |
| Cross-validation & Leakage checks | **Implemented (LOO)** | Leave-one-out backtest + explicit unit tests (`test_target_never_among_its_own_comps`, `test_estimate_independent_of_target_price`). |
| Train/test performance | **Partially Implemented** | LOO out-of-sample simulation on asking prices (`evaluate.py`); no temporal train/test split on closed sales. |

### B. Agent Evaluation
| Metric | Status | Result / Evidence |
| :--- | :--- | :--- |
| Task completion rate / Output validity | **Tested in Pytest** | `100%` of tested valid properties (`REAL-000001`, `AQM-NC-001`, `EGP-000001`, custom Duplex) completed all 6 nodes with Pydantic-valid outputs (`test_integrated_system.py`). No bulk 7,139-property benchmark run recorded. |
| Agent failure recovery | **Tested (Simulated)** | `test_agent_failure_and_partial_results` and `test_orchestrator_agent_failure_recovery` confirm graceful fallback when Market Agent raises errors. |
| Tool-call success rate (DuckDuckGo/Groq) | **NOT EVALUATED** | Optional web/LLM path is inactive and untested. |
| Workflow execution time | **Observed Ad-Hoc** | First `/api/analyze` call takes ~10–15s due to synchronous `CompsAgent` calibration; subsequent requests complete in ~0.09–0.15s (observed during smoke test; formal p95 latency benchmark **NOT EVALUATED**). |

### C. RAG Evaluation
| Metric | Status | Result / Evidence |
| :--- | :--- | :--- |
| `Precision@K` / `Recall@K` / `MRR` / `NDCG` | **NOT EVALUATED** | No human-annotated relevance judgments exist for retrieved comparables. |
| `Faithfulness` / `Answer Relevance` / `Context Relevance` | **NOT EVALUATED** | No text RAG generation pipeline or RAGAS evaluation exists. |

### D. Financial Evaluation
| Metric | Status | Result / Evidence |
| :--- | :--- | :--- |
| Comparison with independent ground-truth / real rents | **NOT EVALUATED** | No real Egyptian rental or closed-transaction dataset exists in the repository to validate yield/IRR predictions. |
| Calculation correctness & scenario consistency | **Partially Tested** | `test_agent4.py` verifies non-null IRRs, `NOI > 0` on `EGP-000001`, and 3 scenario outputs. No mathematical unit tests verify `_approx_irr` or annuity amortization edge cases. |

### E. System & Frontend Evaluation
| Metric | Status | Result / Evidence |
| :--- | :--- | :--- |
| Backend Unit & API Integration Tests | **Implemented (29/29 Pass)** | Verified via `pytest` (`tests`, `agent4/tests`, `comps_agent_project/tests`, `backend/tests`). |
| Frontend TypeScript & Vite Build | **Implemented (Pass)** | `npm run build` (`tsc && vite build`) passed in `5.19s` with `0` errors. |
| Frontend Live Proxy Verification | **Implemented (Pass)** | Verified HTTP `200` via Vite `:5173` -> FastAPI `:8000` for `/health`, `/api/dashboard/summary`, `/api/properties`. |
| Automated Frontend Unit / E2E UI Tests | **NOT EVALUATED** | No Vitest, Jest, or Playwright suite exists; automated Chrome browser check failed due to missing `DevToolsActivePort`. |
| Load / Concurrency Stress Testing | **NOT EVALUATED** | Not implemented. |
