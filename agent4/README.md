# Agent 4 — Financial Analysis & Risk

## Purpose
Runs financial underwriting, vacancy scenarios, and risk reporting for a selected Egyptian real-estate listing using the five supplied CSV datasets.

## Files
- `data/listings_master.csv`: listing/property details.
- `data/financial_inputs.csv`: rent, vacancy, expenses, financing, cash flow, and precomputed 5-year IRR fields.
- `data/risk_features.csv`: property-level risk indicators and risk score.
- `data/market_snapshot.csv`: current market summary by city/location.
- `data/market_index_monthly.csv`: monthly market index series.
- `agent4_runner.py`: command-line runner.
- `data_loader.py`: validates and joins datasets by `property_id`.
- `financial_model.py`: financial metrics and vacancy scenarios.
- `risk_agent.py`: risk output and market context.
- `visualization.py`: optional scenario chart.
- `tests/test_agent4.py`: integration-oriented tests.

## Setup (Windows PowerShell)
```powershell
cd path\to\agent4_integrated
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest -q
python agent4_runner.py --property-id EGP-000001
```

Default run uses the first property. Choose any of the 2,500 IDs:
```powershell
python agent4_runner.py --property-id EGP-000125
```

Export a summary for all properties:
```powershell
python agent4_runner.py --all
```
Creates `agent4_all_properties.csv` in the current project directory.

## Important data limitations
All 2,500 financial rows are tagged `synthetic_assumptions`; risk rows are `synthetic_modelled`; market snapshot and monthly index are synthetic. Listing records are marked synthetic and not verified transactions. Outputs are suitable for software integration, pipeline testing, and demonstration, **not investment decisions or claims about actual Egyptian market performance**.

The five-year IRR values are precomputed fields supplied by the dataset. This agent reports them as supplied and does not independently recalculate them because a year-by-year cash-flow schedule is not included in the provided files.

Scenario analysis changes vacancy relative to the property's base vacancy. Operating expenses and annual debt service are held constant across scenarios. Risk scores and labels are passed through from `risk_features.csv`, not retrained or recalculated.

## Integration contract
Call:
```python
from data_loader import load_data
from agent4_runner import build_output

data = load_data()
result = build_output("EGP-000001", data)
```
`result` is a JSON-serializable dictionary with:
- `property_id`, `property`
- `financial_metrics`
- `scenario_analysis`
- `risk_assessment`
- `data_quality`
- `assumptions`

The integration owner should map upstream property IDs to this agent's `property_id`. The output is per property.
