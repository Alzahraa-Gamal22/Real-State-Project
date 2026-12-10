from financial_model import safe_float

def assess_risk(risk, market_row=None, market_index=None):
    score = safe_float(risk, "overall_risk_score", None)
    level = str(risk.get("risk_level", "Unknown"))
    drivers = []
    mitigations = []
    legal_status = str(risk.get("legal_status", "unknown"))
    legal_verification = str(risk.get("legal_verification_status", "unknown"))
    if legal_verification.casefold() != "verified":
        drivers.append(f"Legal verification status: {legal_verification}.")
        mitigations.append("Obtain independent legal due diligence and verify ownership/title documents.")
    if bool(risk.get("knockout_flag", False)):
        drivers.append("The supplied risk dataset marks this property as a knockout case.")
        mitigations.append("Do not proceed until the knockout condition is investigated and cleared.")
    for col, label, action in [
        ("maintenance_risk","Maintenance risk","Inspect the property and obtain a professional maintenance estimate."),
        ("flood_risk","Flood risk","Verify flood exposure using reliable local records and a site assessment."),
        ("construction_risk","Construction risk","Verify construction status, permits, delivery and developer obligations."),
        ("market_volatility_risk","Market volatility risk","Review comparable transaction data and longer-term market history."),
        ("vacancy_risk","Vacancy risk","Validate achievable rent, tenant demand and expected vacancy."),
        ("financial_risk","Financial risk","Stress-test financing, debt service and liquidity."),
        ("operational_risk","Operational risk","Review service charges, management arrangements and operating costs."),
    ]:
        value = safe_float(risk, col, None)
        if value is not None and value >= 50:
            drivers.append(f"{label} is elevated ({value:.1f}/100).")
            mitigations.append(action)
    market = {}
    if market_row is not None:
        market = {
            "demand_score_0_100": safe_float(market_row, "demand_score_0_100"),
            "market_volatility_score_0_100": safe_float(market_row, "market_volatility_score_0_100"),
            "price_growth_12m_pct": (safe_float(market_row, "price_growth_12m_pct") or 0)*100,
            "price_cagr_3y_pct": (safe_float(market_row, "price_cagr_3y_pct") or 0)*100,
            "realized_volatility_24m_annualized_pct": (safe_float(market_row, "realized_volatility_24m_annualized") or 0)*100,
        }
    else:
        drivers.append("No exact city/location market snapshot match was found.")
        mitigations.append("Add a market snapshot for this exact city and location.")
    if market_index is not None and not market_index.empty:
        market["monthly_index_observations"] = int(len(market_index))
        market["market_index_start"] = str(market_index.iloc[0]["market_month"].date())
        market["market_index_end"] = str(market_index.iloc[-1]["market_month"].date())
    return {
        "overall_level": level,
        "risk_score": score,
        "knockout_flag": bool(risk.get("knockout_flag", False)),
        "legal_status": legal_status,
        "legal_verification_status": legal_verification,
        "dimensions": {
            "maintenance": safe_float(risk, "maintenance_risk"),
            "legal": safe_float(risk, "legal_risk"),
            "flood": safe_float(risk, "flood_risk"),
            "construction": safe_float(risk, "construction_risk"),
            "market_volatility": safe_float(risk, "market_volatility_risk"),
            "vacancy": safe_float(risk, "vacancy_risk"),
            "location": safe_float(risk, "location_risk"),
            "financial": safe_float(risk, "financial_risk"),
            "operational": safe_float(risk, "operational_risk"),
        },
        "market_context": market,
        "key_drivers": drivers,
        "mitigations": mitigations,
        "risk_data_type": str(risk.get("risk_data_type", "unspecified")),
    }
