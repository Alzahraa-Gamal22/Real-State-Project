# Autonomous Real Estate Investment Intelligence

An end-to-end **LangGraph Multi-Agent AI System** designed to evaluate Egyptian real estate investment opportunities. The platform integrates five specialized agents, an expanded dataset of **7,139 property records**, a **FastAPI + SQLite** backend, and an interactive **React + TypeScript + Tailwind CSS + Recharts** dashboard.

The system provides data-driven property analysis, market research, comparable property retrieval, financial evaluation, risk assessment, and final investment recommendations.

---

## System Architecture & Team Contributions

The project was developed collaboratively by five team members, each responsible for a specialized component. All five components have been completed and integrated into the final system.

| Team Member | Component | Original Source | Integrated Module |
| :--- | :--- | :--- | :--- |
| **Person 1** | LangGraph Orchestrator | `src/orchestrator/` | `backend/app/orchestrator/` |
| **Person 2** | Market Research Agent | `agentic_ai_depi_person_two-main/` | `backend/app/agents/market_agent.py` |
| **Person 3** | Comparable Properties Agent | `comps_agent_project/` | `backend/app/agents/comps_agent_adapter.py` |
| **Person 4** | Financial & Risk Agent | `agent4/` | `backend/app/agents/financial_risk_agent.py` |
| **Person 5** | Final Decision Agent | Completed and integrated | `backend/app/agents/decision_agent.py` |

### Team Components

**Person 1 – LangGraph Orchestrator**

Responsible for coordinating the multi-agent workflow, managing shared state, controlling execution flow, and formatting the final outputs.

**Person 2 – Market Research Agent**

Responsible for analyzing real estate market information and providing market-related insights using the available dataset and optional external research integrations.

**Person 3 – Comparable Properties Agent**

Responsible for retrieving comparable properties, evaluating similarity between listings, and estimating property values using structured feature-based retrieval.

**Person 4 – Financial & Risk Agent**

Responsible for evaluating the financial performance and investment risks of properties using financial indicators and multiple investment scenarios.

**Person 5 – Final Decision Agent**

Responsible for combining analytical outputs and generating the final investment recommendation. It uses a four-pillar scoring approach and produces `BUY`, `HOLD`, or `SELL` decisions with comprehensive investment reports.

---

## LangGraph Execution Architecture

The system uses LangGraph to coordinate the execution of specialized agents through a structured workflow.

```text
START
  |
  v
Input Validation
  |
  +---- Invalid Input ----> END (ABORTED)
  |
  +---- Valid Input
          |
          v
     Parallel Analysis
          |
          +---- Market Research Agent
          |
          +---- Comparable Properties Agent
          |             |
          |             v
          |      Financial Analysis
          |
          +---- Risk Analysis
                       |
                       v
                Decision Synthesis
                       |
                       v
                      END
```

The orchestrator manages the execution process, collects the analytical results, and passes the relevant information to the final decision stage.

---

## Dataset Expansion & Data Provenance

The project uses an expanded dataset containing **7,139 cleaned property records**.

The dataset is divided into two main categories:

### 1. Real Asking-Price Listings

- **4,639 real property listings**.
- Includes Egyptian apartment listings and observed Aqarmap starter listings.
- Enriched with finishing levels and normalized Egyptian city information.
- Represents advertised asking prices rather than verified completed transactions.

### 2. Synthetic Benchmark Records

- **2,500 synthetic records**.
- Used for benchmark underwriting and financial/risk analysis.
- Paired with corresponding financial inputs and risk features.
- Clearly separated from real listings through the `is_synthetic` flag.

### Data Provenance

The project maintains explicit data provenance to distinguish real market observations from synthetic benchmark data.

- `is_synthetic`: Identifies synthetic records.
- `transaction_price_verified`: Indicates whether a transaction price has been verified.
- Asking prices are not treated as confirmed closed-sale prices.

### Dataset Files

The expanded dataset and its supporting reports are available under:

```text
data/
├── processed/
│   ├── properties_master_cleaned.csv
│   └── real_properties_cleaned.csv
└── reports/
    ├── data_quality_report.md
    ├── data_quality_report.json
    └── EDA Charts
```

To reproduce the cleaned dataset, quality report, and EDA charts:

```bash
python scripts/build_expanded_dataset.py
```

---

## Technology Stack

### Backend
- Python
- FastAPI
- LangGraph
- SQLite
- Pydantic

### Frontend
- React
- TypeScript
- Vite
- Tailwind CSS
- Recharts

### Data Processing & Analysis
- Pandas
- NumPy
- Matplotlib
- Scikit-learn

### AI & Agent Orchestration
- LangGraph
- Specialized AI agents
- Structured feature-based retrieval
- Optional LLM and external research integrations

---

## Financial Analysis & Investment Evaluation

The platform evaluates investment opportunities using several financial indicators, including:

- **Net Operating Income (NOI):** Measures the property's operating income after operating expenses.
- **Capitalization Rate (Cap Rate):** Evaluates the relationship between net operating income and property value.
- **Cash-on-Cash Return (CoC ROI):** Measures annual pre-tax cash flow relative to the cash invested.
- **Internal Rate of Return (IRR):** Provides an approximate measure of investment profitability over time.
- **Debt Service Coverage Ratio (DSCR):** Evaluates the property's ability to cover debt obligations.

The system also evaluates investment scenarios and risk dimensions to provide a broader view of each opportunity.

---

## Comparable Properties Analysis

The Comparable Properties Agent retrieves similar properties using structured property features.

The retrieval process considers relevant characteristics such as:

- Property type.
- Location.
- Property area.
- Asking price.
- Other available property attributes.

The system uses weighted feature vectors, distance-based similarity, and inverse-distance weighted median estimates to support property valuation.

---

## REST API Endpoints

The backend exposes RESTful API endpoints through FastAPI.

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/health` | Service status and dataset record counts |
| `GET` | `/api/properties` | Paginated and searchable property listings |
| `GET` | `/api/properties/{property_id}` | Detailed property information |
| `POST` | `/api/analyze` | Executes the multi-agent investment analysis pipeline |
| `GET` | `/api/analysis/{analysis_id}` | Retrieves a saved investment analysis |
| `GET` | `/api/analyses` | Lists previously executed analyses |
| `GET` | `/api/dashboard/summary` | Provides dashboard metrics and market insights |
| `GET` | `/api/reports/{analysis_id}/markdown` | Downloads an investment report in Markdown format |
| `GET` | `/api/data-quality` | Returns dataset quality and provenance information |

Interactive API documentation is available through FastAPI Swagger UI.

---

## Frontend Dashboard

The frontend provides an interactive interface for exploring properties and reviewing investment analysis results.

Main capabilities include:

- Property listing exploration.
- Market overview and analytical metrics.
- Investment analysis visualization.
- Financial and risk indicators.
- Final investment recommendations.
- Saved analysis reports.

---

## Project Setup & Installation

### Prerequisites

Make sure the following tools are installed:

- Python
- Node.js and npm
- Git

### 1. Clone the Repository

```bash
git clone git@github.com:Alzahraa-Gamal22/Real-State-Project.git
cd Real-State-Project
```

### 2. Backend Setup

Create and activate a Python virtual environment:

```powershell
python -m venv .venv_win
.\.venv_win\Scripts\Activate.ps1
```

Install the required dependencies:

```powershell
pip install -r requirements.txt
```

Create your local environment configuration:

```powershell
copy .env.example .env
```

Optional: Rebuild the expanded dataset:

```powershell
python scripts/build_expanded_dataset.py
```

Start the FastAPI server:

```powershell
uvicorn backend.app.main:app --reload --port 8000
```

Backend API:

`http://127.0.0.1:8000`

Swagger API Documentation:

`http://127.0.0.1:8000/docs`

### 3. Frontend Setup

Open another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open the application:

`http://localhost:5173`

The Vite development server proxies `/api` and `/health` requests to the backend running on port 8000.

---

## Testing & Evaluation

The project includes unit, integration, orchestrator, and API tests.

Run the backend test suite:

```powershell
.\.venv_win\Scripts\python.exe -m pytest tests agent4/tests comps_agent_project/tests backend/tests -v
```

Build the frontend for production:

```powershell
cd frontend
npm run build
```

### Evaluation Results

The project was evaluated using synthetic benchmark records and real asking-price listings.

| Evaluation Metric | Synthetic Benchmark | Real Listings |
| :--- | :---: | :---: |
| MAPE | 11.0% | 27.6% |
| MedAPE | 9.3% | 14.1% |
| Estimates Within 20% | 85.5% | 58.5% |

The results indicate stronger valuation performance on synthetic benchmark data than on real asking-price listings.

Real listing estimates should be interpreted with caution because advertised prices do not necessarily represent verified transaction prices.

---

## Important Notes & Limitations

- Real property listings contain asking prices, not verified closed-sale prices.
- Synthetic records are used for benchmark evaluation and are kept separate from real listings.
- Market coverage and city-level data quality vary across the dataset.
- External LLM integrations and web search are optional and depend on configuration.
- Financial estimates and risk assessments are analytical approximations, not guarantees of investment performance.
- The system is a research and demonstration prototype and should not be treated as a substitute for professional investment or legal advice.

---

## Future Improvements

Potential future enhancements include:

- Expanding verified Egyptian real estate transaction datasets.
- Improving location normalization and geographic coverage.
- Integrating more reliable market data sources.
- Enhancing valuation calibration and model evaluation.
- Improving financial scenario analysis.
- Expanding automated testing and deployment workflows.
- Adding more advanced investment risk indicators.

---

## Project Repository

**GitHub:** [Alzahraa-Gamal22/Real-State-Project](https://github.com/Alzahraa-Gamal22/Real-State-Project)

---

## Acknowledgment

This project represents a collaborative effort by five team members, combining backend development, frontend engineering, data analysis, financial evaluation, and multi-agent AI orchestration into one integrated real estate investment intelligence platform.

**All five specialized components have been completed and integrated into the final system.**
