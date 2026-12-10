from pathlib import Path
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent / "data"

FILES = {
    "listings": "listings_master.csv",
    "financial": "financial_inputs.csv",
    "risk": "risk_features.csv",
    "snapshot": "market_snapshot.csv",
    "market_index": "market_index_monthly.csv",
}

def load_data(data_dir=DATA_DIR):
    data_dir = Path(data_dir)
    data = {key: pd.read_csv(data_dir / filename) for key, filename in FILES.items()}
    required = {
        "listings": {"property_id", "property_type", "city", "location", "area_sqm", "asking_price_egp"},
        "financial": {"property_id", "purchase_price_egp", "annual_rent_egp", "vacancy_rate",
                      "effective_rent_egp", "annual_operating_expenses_egp", "noi_egp",
                      "annual_debt_service_egp", "annual_cash_flow_after_debt_egp",
                      "cash_invested_egp", "irr_5y_unlevered", "irr_5y_levered"},
        "risk": {"property_id", "overall_risk_score", "risk_level", "knockout_flag",
                 "legal_status", "legal_verification_status"},
        "snapshot": {"city", "location", "demand_score_0_100", "market_volatility_score_0_100"},
        "market_index": {"market_month", "city", "location", "price_index_base_100",
                         "monthly_change_pct", "demand_index_base_100", "supply_index_base_100"},
    }
    for key, columns in required.items():
        missing = columns - set(data[key].columns)
        if missing:
            raise ValueError(f"{FILES[key]} is missing required columns: {sorted(missing)}")
    for key in ("listings", "financial", "risk"):
        if data[key]["property_id"].duplicated().any():
            raise ValueError(f"{FILES[key]} contains duplicate property_id values.")
    return data

def get_property_bundle(property_id, data):
    listing = data["listings"].loc[data["listings"].property_id.astype(str) == str(property_id)]
    financial = data["financial"].loc[data["financial"].property_id.astype(str) == str(property_id)]
    risk = data["risk"].loc[data["risk"].property_id.astype(str) == str(property_id)]
    if listing.empty:
        raise KeyError(f"property_id '{property_id}' was not found in listings_master.csv")
    if financial.empty or risk.empty:
        raise ValueError(f"Missing financial or risk record for property_id '{property_id}'")
    listing, financial, risk = listing.iloc[0], financial.iloc[0], risk.iloc[0]
    market = data["snapshot"]
    market = market[(market.city.astype(str).str.casefold() == str(listing.city).casefold()) &
                    (market.location.astype(str).str.casefold() == str(listing.location).casefold())]
    market_row = market.iloc[0] if not market.empty else None
    index = data["market_index"]
    index = index[(index.city.astype(str).str.casefold() == str(listing.city).casefold()) &
                  (index.location.astype(str).str.casefold() == str(listing.location).casefold())].copy()
    if not index.empty:
        index["market_month"] = pd.to_datetime(index["market_month"], errors="coerce")
        index = index.sort_values("market_month")
    return listing, financial, risk, market_row, index
