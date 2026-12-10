"""Person 4 — Financial Analysis & Risk Assessment Agent Adapter.

Directly integrates `agent4/` (`data_loader.py`, `financial_model.py`, `risk_agent.py`):
- For `EGP-*` properties present in `financial_inputs.csv` and `risk_features.csv`,
  uses Person 4's exact `get_property_bundle`, `calculate_financials`, `scenario_analysis`,
  and `assess_risk` functions.
- For real (`REAL-*`, `AQM-*`) or user-submitted (`CUSTOM-*`) properties, constructs
  transparent benchmark inputs (respecting any user-supplied rent or financing parameters)
  and feeds them through Person 4's exact `calculate_financials`, `scenario_analysis`,
  and `assess_risk` formulas so all properties receive consistent institutional underwriting.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Any, Dict, Optional

import pandas as pd

from backend.app.core.config import settings
from backend.app.schemas.contracts import (
    ComparablePropertiesOutput,
    FinancialAnalysisOutput,
    MarketAnalysisOutput,
    PropertyInput,
    RiskAnalysisOutput,
)

logger = logging.getLogger(__name__)


def _ensure_agent4_imports():
    agent4_dir = settings.AGENT4_DIR
    if str(agent4_dir) not in sys.path:
        sys.path.insert(0, str(agent4_dir))
    import data_loader as a4_loader  # type: ignore
    import financial_model as a4_fin  # type: ignore
    import risk_agent as a4_risk  # type: ignore
    return a4_loader, a4_fin, a4_risk


class IntegratedFinancialRiskAgent:
    """Unified Person 4 adapter providing both `evaluate_returns` and `assess_risk`."""

    def __init__(self, data_dir: Optional[Path] = None):
        self.data_dir = Path(data_dir or settings.DATA_PROCESSED_DIR)
        a4_loader, a4_fin, a4_risk = _ensure_agent4_imports()
        self._a4_loader = a4_loader
        self._a4_fin = a4_fin
        self._a4_risk = a4_risk

        # Load Person 4's 5 relational CSVs (requires all 5 files including listings_master.csv)
        has_all_processed = all(
            (self.data_dir / fname).exists()
            for fname in ("listings_master.csv", "financial_inputs.csv", "risk_features.csv", "market_snapshot.csv", "market_index_monthly.csv")
        )
        load_dir = self.data_dir if has_all_processed else (settings.AGENT4_DIR / "data")
        self.data = a4_loader.load_data(load_dir)
        self._known_ids = set(self.data["listings"]["property_id"].astype(str))

    def _has_stored_bundle(self, prop: PropertyInput) -> bool:
        return (
            prop.listing_id in self._known_ids
            and prop.expected_monthly_rent_egp is None
            and prop.down_payment_pct is None
            and prop.interest_rate is None
        )

    def _estimate_dynamic_financial_row(
        self,
        prop: PropertyInput,
        comps: Optional[ComparablePropertiesOutput],
    ) -> Dict[str, Any]:
        purchase_price = prop.asking_price_egp
        valuation_basis = comps.estimated_fair_market_value_egp if (comps and comps.estimated_fair_market_value_egp > 0) else purchase_price

        # Monthly rent: user override takes priority; else market-calibrated yield tier
        if prop.expected_monthly_rent_egp and prop.expected_monthly_rent_egp > 0:
            monthly_rent = float(prop.expected_monthly_rent_egp)
            annual_rent = monthly_rent * 12.0
            rent_source = "user_supplied_monthly_rent"
        else:
            # Egyptian residential gross rental yield benchmarks (6.0% - 7.5%)
            city_low = (prop.city or prop.location).lower()
            base_gross_yield = 0.068 if any(c in city_low for c in ("new cairo", "sheikh zayed", "maadi", "madinaty")) else 0.063
            if prop.property_type.lower() == "studio":
                base_gross_yield += 0.007
            annual_rent = round(valuation_basis * base_gross_yield, 2)
            monthly_rent = round(annual_rent / 12.0, -1)
            rent_source = f"benchmark_yield_{base_gross_yield*100:.1f}pct_on_fair_value"

        vacancy_rate = 0.075
        effective_rent = annual_rent * (1.0 - vacancy_rate)

        # Operating expenses: maintenance (9%), management (3.5%), property tax & insurance (~4%), service charges
        annual_maintenance = annual_rent * 0.09
        annual_management = annual_rent * 0.035
        annual_tax_insurance = purchase_price * 0.0025
        annual_service_charges = prop.area_sqm * 120.0
        opex = round(annual_maintenance + annual_management + annual_tax_insurance + annual_service_charges, 2)
        noi = round(effective_rent - opex, 2)

        # Financing: respect user inputs or advertised installment plan
        down_pct = prop.down_payment_pct
        if down_pct is None and prop.advertised_down_payment_egp and purchase_price > 0:
            down_pct = min(max(prop.advertised_down_payment_egp / purchase_price, 0.10), 1.0)
        if down_pct is None:
            down_pct = 1.0

        finishing_capex = 0.0
        fin_low = (prop.finishing_level or "").lower()
        if "core" in fin_low or "without" in fin_low or "unfinished" in fin_low:
            finishing_capex = round(prop.area_sqm * 5500.0, 2)
        elif "semi" in fin_low:
            finishing_capex = round(prop.area_sqm * 3200.0, 2)

        acquisition_costs = round(purchase_price * 0.02, 2)
        down_payment = round(purchase_price * down_pct, 2)
        loan_amount = round(purchase_price - down_payment, 2)
        interest_rate = prop.interest_rate if prop.interest_rate is not None else (0.16 if loan_amount > 0 else 0.0)
        loan_term = prop.loan_term_years if prop.loan_term_years is not None else (7 if loan_amount > 0 else 0)

        if loan_amount > 0 and loan_term > 0:
            if interest_rate > 0:
                r = interest_rate
                n = loan_term
                annual_debt_service = round(loan_amount * (r * (1 + r) ** n) / ((1 + r) ** n - 1), 2)
            else:
                annual_debt_service = round(loan_amount / loan_term, 2)
            financing_type = "installment_or_financed"
        else:
            annual_debt_service = 0.0
            financing_type = "cash"

        cash_invested = round(down_payment + acquisition_costs + finishing_capex, 2)
        cash_flow = round(noi - annual_debt_service, 2)

        # Approximate 5-year unlevered / levered IRR using standard 9% long-run Cairo appreciation
        appreciation = 0.09
        rent_growth = 0.065
        exit_price = purchase_price * ((1 + appreciation) ** 5) * 0.95
        unlevered_cfs = [-(purchase_price + acquisition_costs + finishing_capex)]
        levered_cfs = [-cash_invested]
        for yr in range(1, 6):
            yr_noi = noi * ((1 + rent_growth) ** (yr - 1))
            unlevered_cfs.append(yr_noi + (exit_price if yr == 5 else 0.0))
            remaining_loan = max(0.0, loan_amount * max(0.0, (loan_term - yr) / max(loan_term, 1))) if loan_term else 0.0
            levered_cfs.append((yr_noi - annual_debt_service) + ((exit_price - remaining_loan) if yr == 5 else 0.0))

        irr_unlev = self._approx_irr(unlevered_cfs)
        irr_lev = self._approx_irr(levered_cfs)

        return {
            "purchase_price_egp": purchase_price,
            "monthly_rent_egp": monthly_rent,
            "annual_rent_egp": annual_rent,
            "vacancy_rate": vacancy_rate,
            "effective_rent_egp": round(effective_rent, 2),
            "annual_operating_expenses_egp": opex,
            "noi_egp": noi,
            "loan_amount_egp": loan_amount,
            "down_payment_egp": down_payment,
            "annual_debt_service_egp": annual_debt_service,
            "annual_cash_flow_after_debt_egp": cash_flow,
            "cash_invested_egp": cash_invested,
            "cap_rate": noi / purchase_price if purchase_price else 0.0,
            "gross_rental_yield": annual_rent / purchase_price if purchase_price else 0.0,
            "cash_on_cash_return": cash_flow / cash_invested if cash_invested else 0.0,
            "dscr": (noi / annual_debt_service) if annual_debt_service > 0 else None,
            "irr_5y_unlevered": irr_unlev,
            "irr_5y_levered": irr_lev,
            "irr_5y_unlevered_status": "modelled",
            "irr_5y_levered_status": "modelled",
            "financing_type": financing_type,
            "interest_rate": interest_rate,
            "loan_term_years": loan_term,
            "financial_data_type": "modelled_from_market_benchmarks",
            "_rent_source": rent_source,
            "_finishing_capex_egp": finishing_capex,
        }

    @staticmethod
    def _approx_irr(cashflows: list[float]) -> Optional[float]:
        # Bisection solver for IRR in [-0.5, 1.5]
        def npv(rate: float) -> float:
            return sum(cf / ((1 + rate) ** t) for t, cf in enumerate(cashflows))
        lo, hi = -0.49, 1.50
        if npv(lo) * npv(hi) > 0:
            return None
        for _ in range(40):
            mid = (lo + hi) / 2
            if npv(mid) > 0:
                lo = mid
            else:
                hi = mid
        return round((lo + hi) / 2, 4)

    def evaluate_returns(
        self,
        prop: PropertyInput,
        comps: Optional[ComparablePropertiesOutput] = None,
    ) -> FinancialAnalysisOutput:
        if self._has_stored_bundle(prop):
            listing, fin, _, _, _ = self._a4_loader.get_property_bundle(prop.listing_id, self.data)
            metrics = self._a4_fin.calculate_financials(listing, fin)
            assumptions = {
                "source": "agent4/financial_inputs.csv (precomputed synthetic underwriting)",
                "vacancy_rate": f"{metrics['vacancy_rate']*100:.2f}%",
                "financing_type": metrics["financing_type"],
                "finishing_capex_egp": float(fin.get("finishing_capex_egp", 0.0)),
            }
        else:
            listing = {"asking_price_egp": prop.asking_price_egp}
            fin = self._estimate_dynamic_financial_row(prop, comps)
            metrics = self._a4_fin.calculate_financials(listing, fin)
            assumptions = {
                "source": "Dynamic Person 4 underwriting engine",
                "rent_basis": fin["_rent_source"],
                "vacancy_rate": f"{metrics['vacancy_rate']*100:.1f}%",
                "operating_expenses": "9% maintenance + 3.5% management + 0.25% tax/ins + 120 EGP/m² service",
                "finishing_capex_egp": fin["_finishing_capex_egp"],
                "financing_type": metrics["financing_type"],
            }

        scenarios = self._a4_fin.scenario_analysis(metrics)
        purchase = metrics["purchase_price_egp"] or prop.asking_price_egp
        net_yield_pct = round((metrics["noi_egp"] / purchase) * 100, 2) if purchase else 0.0

        return FinancialAnalysisOutput(
            estimated_monthly_rent_egp=round(metrics["monthly_rent_egp"] or (metrics["annual_rent_egp"] / 12), 2),
            annual_gross_rent_egp=round(metrics["annual_rent_egp"], 2),
            vacancy_rate=round(metrics["vacancy_rate"], 4),
            effective_rent_egp=round(metrics["effective_rent_egp"], 2),
            annual_operating_expenses_egp=round(metrics["annual_operating_expenses_egp"], 2),
            noi_egp=round(metrics["noi_egp"], 2),
            gross_rental_yield_pct=round(metrics["gross_rental_yield_pct"] or 0.0, 2),
            net_rental_yield_pct=net_yield_pct,
            estimated_annual_cashflow_egp=round(metrics["annual_cash_flow_after_debt_egp"], 2),
            cap_rate_pct=round(metrics["cap_rate_pct"] or 0.0, 2),
            cash_on_cash_roi_pct=round(metrics["cash_on_cash_pct"], 2) if metrics["cash_on_cash_pct"] is not None else None,
            annual_debt_service_egp=round(metrics["annual_debt_service_egp"], 2),
            cash_invested_egp=round(metrics["cash_invested_egp"], 2) if metrics["cash_invested_egp"] is not None else None,
            dscr=round(metrics["dscr"], 2) if metrics["dscr"] is not None else None,
            irr_5y_unlevered_pct=round(metrics["irr_5y_unlevered_pct"], 2) if metrics["irr_5y_unlevered_pct"] is not None else None,
            irr_5y_levered_pct=round(metrics["irr_5y_levered_pct"], 2) if metrics["irr_5y_levered_pct"] is not None else None,
            financing_type=metrics["financing_type"],
            scenario_analysis=scenarios,
            financial_data_type=metrics["financial_data_type"],
            assumptions_used=assumptions,
        )

    def assess_risk(
        self,
        prop: PropertyInput,
        market: Optional[MarketAnalysisOutput] = None,
    ) -> RiskAnalysisOutput:
        if prop.listing_id in self._known_ids:
            _, _, risk_row, market_row, index_df = self._a4_loader.get_property_bundle(prop.listing_id, self.data)
            r_out = self._a4_risk.assess_risk(risk_row, market_row, index_df)
            score_100 = float(r_out["risk_score"] or 35.0)
            score_10 = round(max(1.0, min(10.0, score_100 / 10.0)), 2)
            return RiskAnalysisOutput(
                overall_risk_score=score_10,
                risk_score_0_100=round(score_100, 1),
                risk_level=r_out["overall_level"],
                knockout_flag=bool(r_out["knockout_flag"]),
                legal_risk_status=f"{r_out['legal_status']} ({r_out['legal_verification_status']})",
                developer_delivery_risk="Ready / Verified dataset profile" if prop.construction_status == "ready" else "Under construction — verify timeline",
                liquidity_risk="Low-Medium (Major Cairo submarket)" if (market and market.area_demand_level == "High") else "Medium",
                dimensions=r_out["dimensions"],
                risk_flags=r_out["key_drivers"],
                mitigations=r_out["mitigations"],
                risk_data_type=r_out["risk_data_type"],
            )

        # Dynamic risk assessment routed through Person 4's assess_risk()
        age = prop.property_age_years if prop.property_age_years is not None else (max(0.0, 2026 - prop.year_built) if prop.year_built else 5.0)
        is_under_const = (prop.construction_status or "").lower() == "under_construction" or (prop.year_built and prop.year_built > 2026)
        fin_low = (prop.finishing_level or "").lower()

        legal_risk = 20.0 if prop.is_verified_transaction else 52.0
        maintenance_risk = min(85.0, 12.0 + age * 1.4 + (15.0 if "core" in fin_low else 0.0))
        construction_risk = 62.0 if is_under_const else 10.0
        market_vol_risk = float(market.market_volatility_score_0_100 or 25.0) * 1.6 if market else 38.0
        vacancy_risk = 28.0 if (market and market.area_demand_level == "High") else 46.0
        location_risk = 25.0 if (prop.city and prop.city not in ("Unspecified", "Greater Cairo / Other")) else 52.0
        financial_risk = 55.0 if prop.advertised_installment_term else 22.0
        operational_risk = 32.0
        flood_risk = 18.0

        overall_100 = round(
            0.22 * legal_risk
            + 0.14 * construction_risk
            + 0.14 * market_vol_risk
            + 0.14 * vacancy_risk
            + 0.12 * location_risk
            + 0.10 * financial_risk
            + 0.08 * maintenance_risk
            + 0.06 * operational_risk,
            2,
        )
        level = "Low" if overall_100 < 33 else ("Medium" if overall_100 < 58 else "High")
        dyn_risk_row = {
            "overall_risk_score": overall_100,
            "risk_level": level,
            "knockout_flag": False,
            "legal_status": "verified_deed" if prop.is_verified_transaction else "unverified_asking_listing",
            "legal_verification_status": "verified" if prop.is_verified_transaction else "pending",
            "maintenance_risk": maintenance_risk,
            "legal_risk": legal_risk,
            "flood_risk": flood_risk,
            "construction_risk": construction_risk,
            "market_volatility_risk": market_vol_risk,
            "vacancy_risk": vacancy_risk,
            "location_risk": location_risk,
            "financial_risk": financial_risk,
            "operational_risk": operational_risk,
            "risk_data_type": "dynamic_modelled_risk",
        }
        r_out = self._a4_risk.assess_risk(dyn_risk_row, None, None)
        # Filter out synthetic snapshot warning if market analysis already ran
        drivers = [d for d in r_out["key_drivers"] if "market snapshot match" not in d]
        if "core" in fin_low or "unfinished" in fin_low:
            drivers.append("Unfinished/Core & Shell unit carries fit-out cost inflation exposure.")
        if prop.advertised_installment_term:
            drivers.append(f"Installment plan ({prop.advertised_installment_term}) introduces developer delivery / inflation exposure.")

        return RiskAnalysisOutput(
            overall_risk_score=round(max(1.0, min(10.0, overall_100 / 10.0)), 2),
            risk_score_0_100=overall_100,
            risk_level=level,
            knockout_flag=False,
            legal_risk_status="Verified Deed" if prop.is_verified_transaction else "Unverified Public Listing (Pending Title Check)",
            developer_delivery_risk="Under Construction — Verify Escrow & Permits" if is_under_const else "Ready / Completed Unit",
            liquidity_risk="Low-Medium (High-demand district)" if (market and market.area_demand_level == "High") else "Medium",
            dimensions=r_out["dimensions"],
            risk_flags=drivers,
            mitigations=r_out["mitigations"],
            risk_data_type="dynamic_modelled_risk",
        )
