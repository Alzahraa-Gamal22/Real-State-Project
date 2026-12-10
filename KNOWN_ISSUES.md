# Known Issues, Code Review Findings & Remediation Roadmap

All findings below are grounded in direct inspection of source code, datasets, and test outputs without altering existing project files.

---

## 1. Critical Severity

| ID | Category | Location | Finding |
| :--- | :--- | :--- | :--- |
| **CRIT-01** | Data Provenance / Domain Validity | `data/processed/properties_master_cleaned.csv`, `agent4/data/*.csv` | **Zero verified closed-sale transactions and zero real rental records exist.** All `7,139` listings use asking prices (`transaction_price_verified=False`), and all `2,500` financial/risk rows + `928` monthly market index rows are synthetic. Dynamic projections for real properties rely on assumed yield tiers (`6.3%–7.5%`). |
| **CRIT-02** | Security / CORS | `backend/app/main.py:38-44` | `CORSMiddleware` sets `allow_origins=settings.CORS_ORIGINS + ["*"]` together with `allow_credentials=True`. Combining wildcard `"*"` with credentials violates CORS security best practices and opens API access to any origin. |
| **CRIT-03** | Security / Auth | `backend/app/api/routes.py` | **No authentication, authorization, or rate limiting** exists on any endpoint (`POST /api/analyze`, `GET /api/analyses`, `GET /api/reports/{analysis_id}/markdown`), allowing unauthenticated users to trigger compute and write/read SQLite records. |

---

## 2. High Severity

| ID | Category | Location | Finding |
| :--- | :--- | :--- | :--- |
| **HIGH-01** | Financial Formula Bug | `backend/app/agents/financial_risk_agent.py:149` (`_estimate_dynamic_financial_row`) | Remaining year-5 loan balance uses linear approximation `loan_amount * (loan_term - yr) / loan_term` instead of standard annuity amortization balance `P * ((1+r)^n - (1+r)^k)/((1+r)^n - 1)`. This understates remaining debt at year 5 and slightly inflates `irr_5y_levered_pct` for financed properties. |
| **HIGH-02** | Geographic Data Coverage | `scripts/build_expanded_dataset.py:39-227`, `data/reports/data_quality_report.json:19-20` | Only **`27.59%` (`1,280 / 4,639`)** of real listings map to a standardized Egyptian city; `2,010` are `"Greater Cairo / Other"` and `1,349` are `"Unspecified"`. Furthermore, all `4,614` `REAL-*` records are hardcoded to `property_type="Apartment"` (`build_expanded_dataset.py:293`). |
| **HIGH-03** | Frontend/Backend Filtering Mismatch | `frontend/src/pages/ExplorePage.tsx:114-149`, `backend/app/api/routes.py:52-69` | `priceRange`, `areaRange`, `bedroomsFilter`, `riskFilter`, `recFilter`, and `sortBy` filter **only the currently fetched 36-item page**, not all `7,139` rows on the server (`GET /api/properties` lacks price/area/bedroom/sort query parameters). |
| **HIGH-04** | Performance Bottleneck | `backend/app/agents/comps_agent_adapter.py:39-48` | First `POST /api/analyze` synchronously initializes both `CompsAgent` instances and executes `120` LOO calibration queries per corpus (~10–15 seconds cold-start latency). |

---

## 3. Medium Severity

| ID | Category | Location | Finding |
| :--- | :--- | :--- | :--- |
| **MED-01** | Financial Definition Overlap | `backend/app/agents/financial_risk_agent.py:229` (`evaluate_returns`) | `net_rental_yield_pct = round((metrics["noi_egp"] / purchase) * 100, 2)` is identical to `cap_rate_pct` and ignores `finishing_capex` + `2%` acquisition costs (`cash_invested` unlevered basis). |
| **MED-02** | Risk Weight Omission | `backend/app/agents/financial_risk_agent.py:282-292` (`assess_risk`) | `flood_risk` (`18.0`) is populated in `dimensions` but receives **zero weight** in the dynamic `overall_100` formula (weights sum to `1.00` without `flood_risk`). |
| **MED-03** | Agent Dependency Gap | `backend/app/orchestrator/graph.py:28`, `nodes.py:232` | `risk_analysis_node` runs in parallel with `market_analysis_node` and calls `agent.assess_risk(prop)` without `market`, so dynamic risk assessment falls back to hardcoded `market_vol_risk=38.0` and `vacancy_risk=46.0` instead of Person 2's city demand/volatility metrics. |
| **MED-04** | Input Override Logic Bug | `backend/app/services/analysis_service.py:41-44` (`build_property_input`) | Skips updating `property_type` if `"Apartment"` or `construction_status` if `"ready"` when a `listing_id` is supplied, preventing callers from overriding an existing `"Villa"` or `"under_construction"` record back to `"Apartment"` or `"ready"`. |
| **MED-05** | Verdict & Risk UI Mappings | `frontend/src/utils/propertyVisuals.ts:27-31`, `RiskAnalysisPage.tsx:100-108` | Frontend translates backend `"SELL"` to `"AVOID"`, and `RiskAnalysisPage` maps qualitative `liquidity_risk` strings to heuristic numbers (`22/30/45/72`) for plotting the 9-axis radar chart. |
| **MED-06** | Disconnected User Settings | `frontend/src/pages/SettingsPage.tsx:14` | `SettingsPage` saves `egyptprop_currency_fmt` to `localStorage`, but `HomePage`, `ExplorePage`, `ComparePage`, and `ResultsPage` do not read this setting. |
| **MED-07** | Legacy & Duplicate Code | `src/orchestrator/`, `main.py`, `agentic_ai_depi_person_two-main/market_agent.py`, `agent4/data/listings_master.csv` | Duplicate `listings_master.csv` (`656 KB`) stored in 3 places; legacy `src/orchestrator/` uses mocks and `BUY/NEGOTIATE/AVOID`; unused Person 2 fallback uses `35000 + len(location)*800`. |
| **MED-08** | Database Initialization & Concurrency | `backend/app/database/db.py:47,80,89,115` | `init_db()` (`Base.metadata.create_all`) is invoked on every DB read/write call; SQLite lacks Alembic migrations and can hit write-lock contention under concurrent requests. |

---

## 4. Low Severity

| ID | Category | Location | Finding |
| :--- | :--- | :--- | :--- |
| **LOW-01** | Rounding Inconsistency | `backend/app/agents/financial_risk_agent.py:91` | `monthly_rent = round(annual_rent / 12.0, -1)` causes minor mismatch (`monthly_rent * 12 != annual_rent`). |
| **LOW-02** | Return KPI Approximation | `frontend/src/pages/HomePage.tsx:58-63` | `Est. Annual Return` computes `asking_price_egp * net_rental_yield_pct / 100` (NOI) from summary records instead of fetching after-debt `estimated_annual_cashflow_egp`. |
| **LOW-03** | Market Segment Property Type Ignored | `backend/app/agents/market_agent.py:139-151` | `_empirical_listing_benchmark` filters by location/city without filtering by `prop.property_type`. |
| **LOW-04** | Unused / Missing Tests & DevOps | Root & `frontend/` | No `Dockerfile`, `docker-compose.yml`, CI workflow, or automated frontend tests (Vitest/Playwright). Optional `chromadb`, `langchain-groq`, and `duckduckgo-search` are not installed in `.venv_win`. |

---

## 5. Missing Features
- Real verified Egyptian property transaction prices and real rental comparables.
- Trained supervised ML price/rent prediction models (`scikit-learn` / `LightGBM`).
- Payback Period calculation in financial underwriting.
- Server-side multi-criteria filtering/sorting in `GET /api/properties`.
- User authentication, role-based access, and multi-tenant portfolios.
- Automated frontend UI & end-to-end browser test suite.
- Containerization (`Dockerfile` / `docker-compose.yml`) and CI/CD pipelines.

---

## 6. Prioritized Improvement Roadmap

1. **Must Fix:**
   - Remove `"*"` from `CORS_ORIGINS` in `backend/app/main.py:40` and add API key/JWT authentication + rate limiting.
   - Replace linear loan balance in `financial_risk_agent.py:149` with exact annuity amortization balance.
   - Add server-side `min_price`, `max_price`, `min_area`, `max_area`, `bedrooms`, and `sort_by` parameters to `GET /api/properties`.
   - Pre-warm or cache serialized `CompsAgent` embeddings/calibration at startup to eliminate the 10–15s first-request stall.
2. **Should Improve:**
   - Expand Egyptian Arabic/English district/compound normalization (or fuzzy/semantic matching) to lift city mapping above `90%`.
   - Pass `MarketAnalysisOutput` into `RiskAnalysisOutput` (or compute liquidity risk numerically) and reconcile `SELL` vs `AVOID` vocabulary between backend and frontend.
   - Remove redundant `init_db()` calls per query in `db.py` and wire `SettingsPage` formatting preferences across pages.
3. **Future Enhancements:**
   - Ingest verified rental & transaction datasets; train and cross-validate supervised ML valuation models.
   - Add Docker + `docker-compose.yml`, PostgreSQL migration via Alembic, and Playwright + Vitest automated UI tests.
