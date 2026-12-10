<<<<<<< HEAD
# Autonomous Real Estate Investment Intelligence

An end-to-end **LangGraph Multi-Agent AI System** for evaluating Egyptian real estate investments — integrating all 5 specialized agents, an expanded **7,139-record cleaned dataset** (`4,639` real asking-price listings + `2,500` synthetic benchmark underwriting records), a **FastAPI + SQLite** backend, and a **React + TypeScript + Tailwind + Recharts** interactive investment dashboard.

---

## System Architecture & Team Contributions

| Role | Component | Original Source Preserved | Integrated Module |
| :--- | :--- | :--- | :--- |
| **Person 1** | LangGraph Orchestrator | `src/orchestrator/` | `backend/app/orchestrator/` (`graph.py`, `nodes.py`, `state.py`, `output_formatter.py`) |
| **Person 2** | Market Research Agent | `agentic_ai_depi_person_two-main/` | `backend/app/agents/market_agent.py` (dataset-backed + optional Groq/DuckDuckGo) |
| **Person 3** | Comparable Properties Agent | `comps_agent_project/` | `backend/app/agents/comps_agent_adapter.py` (vector retrieval, scope ladder, LOO calibration) |
| **Person 4** | Financial & Risk Agent | `agent4/` | `backend/app/agents/financial_risk_agent.py` (NOI, Cap Rate, CoC ROI, IRR, 3 scenarios, 9-dim risk) |
| **Person 5** | Final Decision Agent | *(Completed Missing Agent)* | `backend/app/agents/decision_agent.py` (4-pillar scoring, `BUY \| HOLD \| SELL`, full reports) |

### LangGraph Execution DAG
```text
START
  └─▶ input_validation (Circuit Breaker & Data Provenance Warnings)
        ├─[invalid]─▶ END (ABORTED)
        └─[valid]───▶ PARALLEL FAN-OUT:
                        ├─▶ market_analysis (Person 2) ────────────────┐
                        ├─▶ comparable_properties (Person 3)           │
                        │     └─[sequential]─▶ financial_analysis (P4)─┼─▶ decision_synthesis (Person 5) ─▶ END
                        └─▶ risk_analysis (Person 4) ──────────────────┘
```

---

## Dataset Expansion & Provenance (`data/`)

Run `scripts/build_expanded_dataset.py` to reproduce the cleaned dataset, quality report, and EDA charts:
- **Total Clean Usable Records:** `7,139` (`data/processed/properties_master_cleaned.csv`)
  - **Real Asking Listings (`is_synthetic=False`):** `4,639` (`data/processed/real_properties_cleaned.csv`) — combines cleaned Egyptian apartment listings + Aqarmap observed starter listings, enriched with finishing levels and deterministic Egyptian city normalization.
  - **Synthetic Benchmark Listings (`is_synthetic=True`):** `2,500` — paired 1:1 with `financial_inputs.csv` and `risk_features.csv`.
- **Quality Report & Charts:** `data/reports/data_quality_report.md`, `data_quality_report.json`, and 4 Matplotlib EDA charts.
- **Provenance Rule:** Asking prices are explicitly flagged `transaction_price_verified=False`; synthetic records are strictly separated via `is_synthetic`.

---

## Quickstart

### 1. Backend Setup & Run (FastAPI + LangGraph)
```powershell
# Activate virtual environment (or create one with python -m venv .venv_win)
.\.venv_win\Scripts\Activate.ps1
pip install -r requirements.txt

# Copy environment template
copy .env.example .env

# (Optional) Rebuild expanded dataset & charts
python scripts/build_expanded_dataset.py

# Start FastAPI server on port 8000
uvicorn backend.app.main:app --reload --port 8000
```
API docs available at: `http://127.0.0.1:8000/docs`

### 2. Frontend Setup & Run (React + Vite + Tailwind)
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` (Vite proxies `/api` and `/health` to `http://127.0.0.1:8000`).

---

## REST API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/health` | Service status & dataset record counts |
| `GET` | `/api/properties` | Paginated, searchable listing explorer (`city`, `property_type`, `origin`, `search`) |
| `GET` | `/api/properties/{property_id}` | Full property details + stored financial/risk records if available |
| `POST` | `/api/analyze` | Executes the 5-agent LangGraph pipeline & saves verdict to SQLite |
| `GET` | `/api/analysis/{analysis_id}` | Retrieves persisted investment analysis JSON |
| `GET` | `/api/analyses` | Lists recent executed analyses |
| `GET` | `/api/dashboard/summary` | City metrics, market index trends, opportunities, & telemetry |
| `GET` | `/api/reports/{analysis_id}/markdown` | Downloads structured Markdown investment report |
| `GET` | `/api/data-quality` | Returns dataset quality & provenance JSON report |

---

## Testing

Run all 29 unit, integration, orchestrator, and API tests:
```powershell
.\.venv_win\Scripts\python.exe -m pytest tests agent4/tests comps_agent_project/tests backend/tests -v
```

Frontend production build check:
```powershell
cd frontend
npm run build
```
=======
