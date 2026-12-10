# Actual Technology Stack — Verified Inventory

Every technology listed below was verified in `requirements.txt`, `frontend/package.json`, `.venv_win` installed packages, and active source files.

---

## 1. Programming Languages

| Language | Usage Scope | Where Used |
| :--- | :--- | :--- |
| **Python `3.12.4`** | Backend API, LangGraph orchestration, data engineering pipeline, valuation/financial/risk logic, pytest suites | `backend/`, `src/`, `scripts/`, `comps_agent_project/`, `agent4/`, `tests/` |
| **TypeScript `~7.0.2`** | Strongly typed SPA pages, API client, charts, and data contracts | `frontend/src/**/*.ts`, `frontend/src/**/*.tsx` |
| **SQL (SQLite dialect)** | Relational storage for persisted property analysis reports | `backend/real_estate_intelligence.db` via SQLAlchemy |
| **CSS** | Global theme tokens, print rules, Tailwind v4 utilities | `frontend/src/index.css` |

---

## 2. Frontend Framework & Libraries (`frontend/package.json`)

| Package | Version | Purpose & Usage |
| :--- | :--- | :--- |
| **React & React DOM** | `^19.3.1` | Component-based SPA rendering across 8 page modules (`frontend/src/pages/`). |
| **Vite** | `^8.4.0` | Dev server (`:5173` with `/api` & `/health` proxy) and production bundler (`frontend/vite.config.ts`). |
| **Tailwind CSS & `@tailwindcss/vite`** | `^4.3.5` | Utility-first styling (`#F5F7FA` canvas, `#101B2D` navy, `#0D9488` teal, `#C5A46D` gold). |
| **React Router DOM** | `^7.18.7` | Client-side routing (`/`, `/explore`, `/compare`, `/market`, `/risk`, `/reports`, `/report/:analysisId`, `/settings`). |
| **Recharts** | `^3.11.3` | Interactive `BarChart`, `AreaChart`, `LineChart`, `PieChart`, and `RadarChart` components. |
| **Lucide React** | `^1.87.0` | UI iconography across navigation, KPI cards, and property specs. |

---

## 3. Backend & Multi-Agent Frameworks (`.venv_win` Verified)

| Package | Installed Version | Purpose & Usage |
| :--- | :--- | :--- |
| **FastAPI** | `0.115.6` | REST API framework, OpenAPI/Swagger (`/docs`), CORS middleware (`backend/app/main.py`, `routes.py`). |
| **Uvicorn** | `0.34.0` | ASGI HTTP server running the FastAPI backend on `127.0.0.1:8000`. |
| **LangGraph** | `1.2.15` | `StateGraph(OrchestratorState)` DAG orchestration with parallel fan-out, conditional routing, and barrier convergence (`backend/app/orchestrator/graph.py`, `src/orchestrator/graph.py`). |
| **LangChain Core** | `1.6.11` | Core dependency of LangGraph; also imported in optional `agentic_ai_depi_person_two-main/market_agent.py`. |
| **Pydantic** | `2.14.1` | Strict input/output schema validation (`contracts.py`, `api_models.py`, `comps_agent/schemas.py`). |
| **Python-Dotenv** | `1.2.4` | Loads `.env` environment configuration (`backend/app/core/config.py`). |
| **HTTPX** | `0.28.1` | HTTP client used by Starlette/FastAPI `TestClient` and live endpoint checks. |

---

## 4. Data, Vector Retrieval, Financial & Visualization Libraries

| Library | Version | Purpose & Usage |
| :--- | :--- | :--- |
| **Pandas** | `3.0.6` | CSV ingestion, cleaning, deduplication, aggregations, and joins (`build_expanded_dataset.py`, `property_service.py`, `agent4/`, `comps_agent/`). |
| **NumPy** | `2.5.4` | Z-score/log transforms, one-hot feature vectors, exact Euclidean L2 search (`NumpyStore`), weighted quantiles, and LOO calibration. |
| **SQLAlchemy** | `2.1.9` | ORM (`AnalysisRecord`) managing SQLite persistence in `backend/app/database/db.py`. |
| **Matplotlib** | `3.11.2` | Offline EDA PNG charts in `data/reports/*.png` (`build_expanded_dataset.py`) and `agent4/visualization.py`. |
| **Pytest** | `9.1.1` | Unit, orchestrator, dataset, and API integration testing (`29` passing tests). |

---

## 5. LLM Providers, RAG, Databases & Optional / Unused Technologies

| Technology | Status in Repository | Details |
| :--- | :--- | :--- |
| **SQLite** | **Active** | File database `backend/real_estate_intelligence.db` (`analyses` table, `29` records). |
| **NumpyStore (Custom L2 Vector Index)** | **Active** | Default in-memory exact L2 search backend in `comps_agent_project/comps_agent/store.py`. |
| **ChromaDB** | **Optional / Not Installed** | Referenced in `store.py` & `requirements-optional.txt`, but **not installed** in `.venv_win`. |
| **Groq LLM (`llama-3.1-8b-instant`) & DuckDuckGo Search** | **Optional / Inactive** | Referenced in `agentic_ai_depi_person_two-main/market_agent.py`; `langchain-groq` and `duckduckgo-search` are **not installed** in `.venv_win`, `GROQ_API_KEY` is unset, and `ENABLE_WEB_SEARCH=false`. |
| **Streamlit & Plotly** | **Standalone Teammate Only** | Used only in `agentic_ai_depi_person_two-main/app.py`; not installed in `.venv_win` and not part of the integrated React/FastAPI app. |
| **Supervised ML (`scikit-learn`, `xgboost`, `torch`)** | **Not Used** | Not installed and not implemented anywhere in the codebase. |
| **Docker / CI/CD** | **Not Implemented** | No `Dockerfile`, `docker-compose.yml`, or GitHub Actions workflows exist. |
