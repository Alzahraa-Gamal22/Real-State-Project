import math

def safe_float(row, key, default=None):
    value = row.get(key, default)
    try:
        if value is None or (isinstance(value, float) and math.isnan(value)):
            return default
        return float(value)
    except (TypeError, ValueError):
        return default

def calculate_financials(listing, fin):
    purchase = safe_float(fin, "purchase_price_egp", safe_float(listing, "asking_price_egp", 0.0))
    annual_rent = safe_float(fin, "annual_rent_egp", 0.0)
    vacancy = safe_float(fin, "vacancy_rate", 0.0)
    effective_rent = safe_float(fin, "effective_rent_egp", annual_rent * (1-vacancy))
    opex = safe_float(fin, "annual_operating_expenses_egp", 0.0)
    noi = safe_float(fin, "noi_egp", effective_rent - opex)
    debt_service = safe_float(fin, "annual_debt_service_egp", 0.0)
    cash_flow = safe_float(fin, "annual_cash_flow_after_debt_egp", noi-debt_service)
    cash_invested = safe_float(fin, "cash_invested_egp", None)
    cap_rate = safe_float(fin, "cap_rate", (noi/purchase if purchase else None))
    gross_yield = safe_float(fin, "gross_rental_yield", (annual_rent/purchase if purchase else None))
    coc = safe_float(fin, "cash_on_cash_return", (cash_flow/cash_invested if cash_invested else None))
    dscr = safe_float(fin, "dscr", (noi/debt_service if debt_service else None))
    return {
        "purchase_price_egp": purchase,
        "monthly_rent_egp": safe_float(fin, "monthly_rent_egp"),
        "annual_rent_egp": annual_rent,
        "vacancy_rate": vacancy,
        "effective_rent_egp": effective_rent,
        "annual_operating_expenses_egp": opex,
        "noi_egp": noi,
        "gross_rental_yield_pct": gross_yield*100 if gross_yield is not None else None,
        "cap_rate_pct": cap_rate*100 if cap_rate is not None else None,
        "loan_amount_egp": safe_float(fin, "loan_amount_egp", 0.0),
        "down_payment_egp": safe_float(fin, "down_payment_egp", 0.0),
        "annual_debt_service_egp": debt_service,
        "annual_cash_flow_after_debt_egp": cash_flow,
        "cash_invested_egp": cash_invested,
        "annual_roi_pct": (cash_flow/purchase*100) if purchase else None,
        "cash_on_cash_pct": coc*100 if coc is not None else None,
        "dscr": dscr,
        "irr_5y_unlevered_pct": (safe_float(fin, "irr_5y_unlevered")*100
                                  if safe_float(fin, "irr_5y_unlevered") is not None else None),
        "irr_5y_levered_pct": (safe_float(fin, "irr_5y_levered")*100
                                if safe_float(fin, "irr_5y_levered") is not None else None),
        "irr_5y_unlevered_status": str(fin.get("irr_5y_unlevered_status", "unknown")),
        "irr_5y_levered_status": str(fin.get("irr_5y_levered_status", "unknown")),
        "financing_type": str(fin.get("financing_type", "unknown")),
        "interest_rate": safe_float(fin, "interest_rate"),
        "loan_term_years": safe_float(fin, "loan_term_years"),
        "financial_data_type": str(fin.get("financial_data_type", "unspecified")),
    }

def scenario_analysis(metrics):
    rent = metrics["annual_rent_egp"]
    base_vacancy = metrics["vacancy_rate"]
    opex = metrics["annual_operating_expenses_egp"]
    debt = metrics["annual_debt_service_egp"]
    invested = metrics["cash_invested_egp"] or 0.0
    purchase = metrics["purchase_price_egp"]
    cases = [
        ("Optimistic", max(0.0, base_vacancy-0.03)),
        ("Base", base_vacancy),
        ("Downside", min(0.50, base_vacancy+0.10)),
    ]
    results=[]
    for name, vacancy in cases:
        egi=rent*(1-vacancy)
        noi=egi-opex
        cf=noi-debt
        results.append({
            "name": name, "vacancy_rate": vacancy,
            "effective_gross_income_egp": egi, "noi_egp": noi,
            "annual_cash_flow_after_debt_egp": cf,
            "cap_rate_pct": noi/purchase*100 if purchase else None,
            "cash_on_cash_pct": cf/invested*100 if invested else None
        })
    return results
