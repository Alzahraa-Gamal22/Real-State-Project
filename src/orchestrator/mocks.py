"""High-Fidelity Mock Agents for Autonomous Real Estate Investment Intelligence.

These mocks strictly adhere to the contracts defined in contracts.py. They allow
Person 1 (The Orchestrator) to build, test, and benchmark the complete LangGraph
workflow without depending on teammates' completion timelines.
"""

from typing import Dict, Any, Optional
from orchestrator.contracts import (
    PropertyInput,
    MarketAnalysisOutput,
    ComparablePropertiesOutput,
    FinancialAnalysisOutput,
    RiskAnalysisOutput,
)


class MockMarketAgent:
    """Simulates Person 2 — Market Analysis Agent."""
    
    def __init__(self, failure_rate: float = 0.0, simulate_delay_sec: float = 0.0):
        self.failure_rate = failure_rate
        self.simulate_delay_sec = simulate_delay_sec

    def analyze(self, prop: PropertyInput) -> MarketAnalysisOutput:
        # Benchmark baseline for New Cairo / Greater Cairo
        is_new_cairo = "new cairo" in prop.location.lower() or "5th settlement" in prop.location.lower()
        baseline_price = 58250.0 if is_new_cairo else 28000.0
        growth_rate = 12.5 if is_new_cairo else 8.0
        
        return MarketAnalysisOutput(
            market_segment=f"{prop.property_type}s in {prop.location.split('/')[0].strip()}",
            avg_price_per_sqm_egp=baseline_price,
            market_trend="Appreciating",
            quarterly_growth_rate_pct=growth_rate,
            area_demand_level="High" if is_new_cairo else "Moderate",
            data_confidence=0.88,
            notes="Based on Aqarmap observed area benchmark for New Cairo / Greater Cairo segment."
        )


class MockComparableAgent:
    """Simulates Person 3 — Comparable Properties Agent."""

    def __init__(self, failure_rate: float = 0.0):
        self.failure_rate = failure_rate

    def find_comparables(self, prop: PropertyInput) -> ComparablePropertiesOutput:
        # Estimate fair market value based on area & finishing
        finishing_factor = 1.15 if "lux" in str(prop.finishing_level).lower() or "finished" in str(prop.finishing_level).lower() else 0.95
        est_sqm_price = (prop.asking_price_egp / prop.area_sqm) * finishing_factor * 0.96
        fair_market_value = round(est_sqm_price * prop.area_sqm, -3)
        discrepancy = round(((prop.asking_price_egp - fair_market_value) / fair_market_value) * 100, 2)

        comps = [
            {
                "comp_id": f"COMP-{prop.listing_id}-A",
                "area_sqm": prop.area_sqm,
                "price_egp": fair_market_value * 0.98,
                "price_per_sqm": round(fair_market_value * 0.98 / prop.area_sqm, 2),
                "similarity_score": 0.94,
            },
            {
                "comp_id": f"COMP-{prop.listing_id}-B",
                "area_sqm": prop.area_sqm + 10,
                "price_egp": fair_market_value * 1.05,
                "price_per_sqm": round((fair_market_value * 1.05) / (prop.area_sqm + 10), 2),
                "similarity_score": 0.89,
            },
        ]

        return ComparablePropertiesOutput(
            matched_comps_count=len(comps),
            estimated_fair_market_value_egp=fair_market_value,
            comp_avg_price_per_sqm_egp=round(est_sqm_price, 2),
            price_discrepancy_pct=discrepancy,
            comparables_summary=comps,
            confidence_score=0.85
        )


class MockFinancialAgent:
    """Simulates Person 4 — Financial Analysis Agent."""

    def __init__(self, failure_rate: float = 0.0):
        self.failure_rate = failure_rate

    def evaluate_returns(
        self,
        prop: PropertyInput,
        comps: Optional[ComparablePropertiesOutput] = None
    ) -> FinancialAnalysisOutput:
        # Typical residential rental yields in Egypt range around 5% - 8%
        valuation_base = comps.estimated_fair_market_value_egp if comps else prop.asking_price_egp
        annual_gross_rent = valuation_base * 0.065
        monthly_rent = round(annual_gross_rent / 12, -2)
        
        # Op expenses: 10% maintenance + 5% vacancy allowance
        operating_costs = annual_gross_rent * 0.15
        net_annual_cashflow = annual_gross_rent - operating_costs
        
        gross_yield = round((annual_gross_rent / prop.asking_price_egp) * 100, 2)
        net_yield = round((net_annual_cashflow / prop.asking_price_egp) * 100, 2)
        cap_rate = net_yield

        return FinancialAnalysisOutput(
            estimated_monthly_rent_egp=monthly_rent,
            annual_gross_rent_egp=annual_gross_rent,
            gross_rental_yield_pct=gross_yield,
            net_rental_yield_pct=net_yield,
            estimated_annual_cashflow_egp=net_annual_cashflow,
            cap_rate_pct=cap_rate,
            cash_on_cash_roi_pct=net_yield if not prop.advertised_down_payment_egp else round(
                (net_annual_cashflow / prop.advertised_down_payment_egp) * 100, 2
            ),
            assumptions_used={
                "gross_yield_basis": "6.5% standard Cairo residential tier",
                "operating_expense_ratio": "15% (maintenance, vacancy allowance)",
                "financing": "Full cash or advertised installment basis without secondary mortgage loan"
            }
        )


class MockRiskAgent:
    """Simulates Person 5 — Risk Analysis Agent."""

    def __init__(self, failure_rate: float = 0.0):
        self.failure_rate = failure_rate

    def assess_risk(self, prop: PropertyInput) -> RiskAnalysisOutput:
        risk_flags = []
        overall_score = 3.5  # default moderate-low

        if not prop.is_verified_transaction:
            risk_flags.append("Asking price listing is unverified against official registered deed.")
            overall_score += 1.0

        if "unfinished" in str(prop.finishing_level).lower():
            risk_flags.append("Unfinished unit carries fit-out inflation risk due to construction materials costs.")
            overall_score += 1.2

        if prop.advertised_installment_term and "8 years" in prop.advertised_installment_term:
            risk_flags.append("Long-term installment plan subject to developer delivery timeline variance.")
            overall_score += 0.8

        risk_level = "Low" if overall_score < 4.0 else ("Medium" if overall_score < 6.5 else "High")

        return RiskAnalysisOutput(
            overall_risk_score=round(min(overall_score, 10.0), 1),
            risk_level=risk_level,
            legal_risk_status="Preliminary check passed / Unverified deed" if not prop.is_verified_transaction else "Verified deed",
            developer_delivery_risk="Standard developer delivery track record",
            liquidity_risk="Medium (High transaction volume district)",
            risk_flags=risk_flags
        )
