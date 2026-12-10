"""Unified Data Contracts (Schemas) for Autonomous Real Estate Investment Intelligence.

Preserves all original Person 1 contracts while integrating rich outputs from:
- Person 2: Market Research Agent (market_agent.py)
- Person 3: Comparable Properties Agent (CompsAgent)
- Person 4: Financial Analysis & Risk Agent (agent4)
- Person 5: Final Decision Agent (BUY | HOLD | SELL)
"""

from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field, model_validator


class PropertyInput(BaseModel):
    """Normalized input representing a single property listing under evaluation."""
    listing_id: str = Field(default="CUSTOM-001", description="Unique listing identifier (e.g., REAL-000001, EGP-000001, AQM-NC-001)")
    property_type: str = Field(default="Apartment", description="Apartment, Studio, Villa, Duplex, etc.")
    city: Optional[str] = Field(default=None, description="Standardized Egyptian city/district (e.g., New Cairo, Sheikh Zayed)")
    location: str = Field(..., description="District, compound, or area (e.g., Fifth Settlement)")
    area_sqm: float = Field(..., gt=0, description="Gross unit area in square meters")
    bedrooms: int = Field(..., ge=0, description="Number of bedrooms")
    bathrooms: int = Field(..., ge=0, description="Number of bathrooms")
    asking_price_egp: float = Field(..., gt=0, description="Asking price in Egyptian Pounds (EGP)")

    # Optional / Market-specific fields
    finishing_level: Optional[str] = Field("Unspecified", description="Core & Shell, Semi-Finished, Finished, Lux, Super Lux")
    floor_level: Optional[float] = Field(None, ge=0, description="Floor level")
    year_built: Optional[float] = Field(None, description="Year built or expected delivery year")
    property_age_years: Optional[float] = Field(None, ge=0, description="Age of property in years")
    construction_status: Optional[str] = Field("ready", description="ready or under_construction")
    view: Optional[str] = Field(None, description="Garden, Main Street, Club, Nile, etc.")
    seller_type: Optional[str] = Field(None, description="Developer, Broker, Individual")
    advertised_down_payment_egp: Optional[float] = Field(None, ge=0, description="Down payment if on installment plan")
    advertised_installment_term: Optional[str] = Field(None, description="e.g., 'Up to 5 years'")
    source_url: Optional[str] = Field(None, description="Original listing URL")
    price_per_sqm_calculated_egp: Optional[float] = Field(None, description="asking_price / area_sqm")
    is_verified_transaction: bool = Field(False, description="True if verified deed; False if asking listing")
    is_synthetic: bool = Field(False, description="True if synthetic benchmark record")
    data_type: str = Field("Observed asking-price listing", description="Source classification")

    # Optional user-provided financial underwriting overrides
    expected_monthly_rent_egp: Optional[float] = Field(None, ge=0, description="Optional user-supplied expected monthly rent")
    down_payment_pct: Optional[float] = Field(None, ge=0.05, le=1.0, description="Optional down payment fraction (0.10 to 1.0)")
    interest_rate: Optional[float] = Field(None, ge=0.0, le=0.50, description="Optional annual financing rate (e.g., 0.18)")
    loan_term_years: Optional[int] = Field(None, ge=0, le=30, description="Optional financing term in years")

    @model_validator(mode="after")
    def compute_price_per_sqm(self):
        if self.price_per_sqm_calculated_egp is None and self.area_sqm > 0:
            self.price_per_sqm_calculated_egp = round(self.asking_price_egp / self.area_sqm, 2)
        return self


class MarketAnalysisOutput(BaseModel):
    """Unified output contract for Person 2 — Market Research Agent."""
    market_segment: str = Field(..., description="Evaluated segment (e.g., Apartments in New Cairo)")
    location: Optional[str] = Field(None, description="Evaluated city or district")
    avg_price_per_sqm_egp: float = Field(..., gt=0, description="District benchmark average price per sqm")
    market_trend: str = Field(..., description="Appreciating, Stable, or Cooling")
    quarterly_growth_rate_pct: float = Field(..., description="Recent quarterly price appreciation percentage")
    price_growth_12m_pct: Optional[float] = Field(None, description="12-month price growth percentage")
    price_cagr_3y_pct: Optional[float] = Field(None, description="3-year CAGR percentage")
    area_demand_level: str = Field(..., description="High, Moderate, or Low")
    demand_score_0_100: Optional[float] = Field(None, description="0-100 demand score")
    market_volatility_score_0_100: Optional[float] = Field(None, description="0-100 volatility score")
    rental_yield_estimate: Optional[str] = Field(None, description="Estimated rental yield range (e.g. '6.0% - 7.5%')")
    key_amenities: List[str] = Field(default_factory=list, description="Top local amenities and infrastructure")
    monthly_trend_series: List[Dict[str, Any]] = Field(default_factory=list, description="Historical monthly price index points")
    data_confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence in market data coverage")
    data_origin: str = Field("market_benchmark", description="Source provenance of market metrics")
    notes: Optional[str] = Field(None, description="Contextual market trends summary")


class ComparablePropertiesOutput(BaseModel):
    """Unified output contract for Person 3 — Comparable Properties Agent."""
    status: str = Field("estimated", description="estimated or insufficient_comps")
    corpus: str = Field("real", description="real or synthetic")
    scope: str = Field("same_location", description="same_location | same_city | global | none")
    matched_comps_count: int = Field(..., ge=0, description="Number of matched comparable listings")
    estimated_fair_market_value_egp: float = Field(..., ge=0, description="Comps-derived fair market value in EGP")
    comp_avg_price_per_sqm_egp: float = Field(..., ge=0, description="Weighted median/avg price/sqm of matched comps")
    value_range_low_egp: Optional[float] = Field(None, description="Calibrated lower bound of fair value")
    value_range_high_egp: Optional[float] = Field(None, description="Calibrated upper bound of fair value")
    price_discrepancy_pct: float = Field(..., description="((Asking Price - Fair Value) / Fair Value) * 100")
    valuation_signal: Optional[str] = Field(None, description="undervalued | fair | overvalued | None")
    comparables_summary: List[Dict[str, Any]] = Field(default_factory=list, description="Matched comparable properties")
    confidence_score: float = Field(..., ge=0.0, le=1.0, description="Reliability score of the comp match")
    confidence_label: str = Field("medium", description="high | medium | low | none")
    explanation: Optional[str] = Field(None, description="Human-readable valuation explanation")
    warnings: List[str] = Field(default_factory=list)


class FinancialAnalysisOutput(BaseModel):
    """Unified output contract for Person 4 — Financial Analysis Agent."""
    estimated_monthly_rent_egp: float = Field(..., ge=0, description="Projected monthly rental income in EGP")
    annual_gross_rent_egp: float = Field(..., ge=0, description="Projected annual gross rental income")
    vacancy_rate: float = Field(0.07, ge=0.0, le=1.0, description="Expected annual vacancy rate")
    effective_rent_egp: float = Field(0.0, ge=0, description="Effective gross rental income after vacancy")
    annual_operating_expenses_egp: float = Field(0.0, ge=0, description="Total annual opex")
    noi_egp: float = Field(0.0, description="Net Operating Income (EGP/year)")
    gross_rental_yield_pct: float = Field(..., ge=0, description="Gross rental yield percentage")
    net_rental_yield_pct: float = Field(..., description="Net rental yield accounting for op-costs and vacancy")
    estimated_annual_cashflow_egp: float = Field(..., description="Net annual cashflow after debt service in EGP")
    cap_rate_pct: float = Field(..., description="Capitalization rate percentage")
    cash_on_cash_roi_pct: Optional[float] = Field(None, description="Cash-on-cash ROI percentage")
    annual_debt_service_egp: float = Field(0.0, ge=0, description="Annual loan/installment service")
    cash_invested_egp: Optional[float] = Field(None, description="Upfront cash invested (down payment + closing + finishing)")
    dscr: Optional[float] = Field(None, description="Debt Service Coverage Ratio")
    irr_5y_unlevered_pct: Optional[float] = Field(None, description="5-year unlevered IRR %")
    irr_5y_levered_pct: Optional[float] = Field(None, description="5-year levered IRR %")
    financing_type: str = Field("cash", description="cash or financed/installment")
    scenario_analysis: List[Dict[str, Any]] = Field(default_factory=list, description="Optimistic, Base, Downside vacancy scenarios")
    financial_data_type: str = Field("modelled_from_market_benchmarks", description="synthetic_assumptions or modelled_from_market_benchmarks")
    assumptions_used: Dict[str, Any] = Field(default_factory=dict, description="Explicit underwriting assumptions")


class RiskAnalysisOutput(BaseModel):
    """Unified output contract for Person 4 — Risk Assessment Module."""
    overall_risk_score: float = Field(..., ge=1.0, le=10.0, description="1.0 (Low Risk) to 10.0 (High Risk)")
    risk_score_0_100: float = Field(35.0, ge=0.0, le=100.0, description="0-100 granular risk score")
    risk_level: str = Field(..., description="'Low', 'Medium', 'High', or 'Critical'")
    knockout_flag: bool = Field(False, description="True if severe legal/delivery knockout detected")
    legal_risk_status: str = Field(..., description="Legal title / verification status")
    developer_delivery_risk: str = Field(..., description="Delivery risk assessment")
    liquidity_risk: str = Field(..., description="Resale liquidity risk")
    dimensions: Dict[str, Optional[float]] = Field(default_factory=dict, description="9-dimension risk scores (0-100)")
    risk_flags: List[str] = Field(default_factory=list, description="Specific risk drivers identified")
    mitigations: List[str] = Field(default_factory=list, description="Recommended due-diligence actions")
    risk_data_type: str = Field("modelled_risk_assessment", description="synthetic_modelled or modelled_risk_assessment")


class FinalRecommendationOutput(BaseModel):
    """Synthesized final decision generated by Person 5 — Final Decision Agent."""
    listing_id: str
    decision: Literal["BUY", "HOLD", "SELL"] = Field(..., description="Final investment recommendation: BUY | HOLD | SELL")
    decision_score_0_100: float = Field(50.0, ge=0.0, le=100.0, description="Composite multi-agent score")
    confidence_score: float = Field(..., ge=0.0, le=1.0)
    risk_level: str = Field("Medium", description="Low | Medium | High | Critical")
    executive_summary: str = Field(..., description="Clear explanation of the rationale")
    detailed_reasoning: Dict[str, Any] = Field(default_factory=dict, description="Pillar-by-pillar reasoning breakdown")
    expected_returns: Dict[str, Any] = Field(default_factory=dict, description="Expected yields, cashflow, IRR")
    suggested_negotiation_target_egp: Optional[float] = Field(None, description="Target entry price if HOLD/overpriced")
    key_positive_drivers: List[str] = Field(default_factory=list)
    key_risk_drivers: List[str] = Field(default_factory=list)
    mitigation_steps: List[str] = Field(default_factory=list)
    data_quality_warnings: List[str] = Field(default_factory=list)
    structured_report: Dict[str, Any] = Field(default_factory=dict, description="Full structured investment report")
    timestamp: str
