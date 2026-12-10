"""Data Contracts (Schemas) for Autonomous Real Estate Investment Intelligence.

Defines Pydantic models for all agent inputs and outputs, establishing strict
communication boundaries between the Orchestrator and specialized sub-agents.
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, model_validator


class PropertyInput(BaseModel):
    """Normalized input representing a single property listing under evaluation."""
    listing_id: str = Field(..., description="Unique listing identifier (e.g. AQM-NC-001)")
    property_type: str = Field(..., description="Apartment, Studio, Villa, Duplex, etc.")
    location: str = Field(..., description="District, compound, or area (e.g. New Cairo - 5th Settlement)")
    area_sqm: float = Field(..., gt=0, description="Gross unit area in square meters")
    bedrooms: int = Field(..., ge=0, description="Number of bedrooms")
    bathrooms: int = Field(..., ge=0, description="Number of bathrooms")
    asking_price_egp: float = Field(..., gt=0, description="Asking price in Egyptian Pounds (EGP)")
    
    # Optional / Market-specific fields (frequent in Egyptian real estate listings)
    finishing_level: Optional[str] = Field("Unspecified", description="Core & Shell, Semi-finished, Finished, Lux")
    advertised_down_payment_egp: Optional[float] = Field(None, ge=0, description="Down payment if on installment plan")
    advertised_installment_term: Optional[str] = Field(None, description="e.g. 'Up to 5 years', 'Up to 8 years'")
    source_url: Optional[str] = Field(None, description="Original Aqarmap or portal listing URL")
    price_per_sqm_calculated_egp: Optional[float] = Field(None, description="asking_price / area_sqm")
    is_verified_transaction: bool = Field(False, description="True if verified sale deed; False if asking listing")
    data_type: str = Field("Observed asking-price listing", description="Source classification")

    @model_validator(mode="after")
    def compute_price_per_sqm(self):
        if self.price_per_sqm_calculated_egp is None and self.area_sqm > 0:
            self.price_per_sqm_calculated_egp = round(self.asking_price_egp / self.area_sqm, 2)
        return self


class MarketAnalysisOutput(BaseModel):
    """Output contract for Person 2 — Market Analysis Agent."""
    market_segment: str = Field(..., description="Evaluated segment (e.g., New Cairo Apartments)")
    avg_price_per_sqm_egp: float = Field(..., gt=0, description="District benchmark average price per sqm")
    market_trend: str = Field(..., description="Appreciating, Stable, or Cooling")
    quarterly_growth_rate_pct: float = Field(..., description="Recent price appreciation percentage")
    area_demand_level: str = Field(..., description="High, Moderate, or Low")
    data_confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence in market data coverage")
    notes: Optional[str] = Field(None, description="Contextual market observations")


class ComparablePropertiesOutput(BaseModel):
    """Output contract for Person 3 — Comparable Properties Agent."""
    matched_comps_count: int = Field(..., ge=0, description="Number of matched comparable listings")
    estimated_fair_market_value_egp: float = Field(..., gt=0, description="Comps-derived fair market value in EGP")
    comp_avg_price_per_sqm_egp: float = Field(..., gt=0, description="Average price/sqm of matched comps")
    price_discrepancy_pct: float = Field(
        ...,
        description="Percentage difference: ((Asking Price - Fair Value) / Fair Value) * 100"
    )
    comparables_summary: List[Dict[str, Any]] = Field(default_factory=list, description="Top 3-5 matched listings")
    confidence_score: float = Field(..., ge=0.0, le=1.0, description="Reliability score of the comp match")


class FinancialAnalysisOutput(BaseModel):
    """Output contract for Person 4 — Financial Analysis Agent."""
    estimated_monthly_rent_egp: float = Field(..., ge=0, description="Projected monthly rental income in EGP")
    annual_gross_rent_egp: float = Field(..., ge=0, description="Projected annual gross rental income")
    gross_rental_yield_pct: float = Field(..., ge=0, description="Gross rental yield percentage")
    net_rental_yield_pct: float = Field(..., description="Net rental yield accounting for op-costs and vacancy")
    estimated_annual_cashflow_egp: float = Field(..., description="Net annual cashflow in EGP")
    cap_rate_pct: float = Field(..., description="Capitalization rate percentage")
    cash_on_cash_roi_pct: Optional[float] = Field(None, description="ROI if installment or leverage details exist")
    assumptions_used: Dict[str, Any] = Field(
        default_factory=dict,
        description="Explicit assumptions: maintenance%, vacancy rate, tax deduction, etc."
    )


class RiskAnalysisOutput(BaseModel):
    """Output contract for Person 5 — Risk Analysis Agent."""
    overall_risk_score: float = Field(..., ge=1.0, le=10.0, description="1.0 (Low Risk) to 10.0 (High Risk)")
    risk_level: str = Field(..., description="'Low', 'Medium', 'High', 'Critical'")
    legal_risk_status: str = Field(..., description="Verified deed, Unregistered, Licensed, or Unverified")
    developer_delivery_risk: str = Field(..., description="Reputable on-time, moderate delay history, or unrated")
    liquidity_risk: str = Field(..., description="High, Medium, or Low resale liquidity")
    risk_flags: List[str] = Field(default_factory=list, description="Specific warning flags identified")


class FinalRecommendationOutput(BaseModel):
    """Synthesized final decision prepared by the Orchestrator for the UI/API."""
    listing_id: str
    decision: str = Field(..., description="BUY | NEGOTIATE | AVOID")
    confidence_score: float = Field(..., ge=0.0, le=1.0)
    executive_summary: str = Field(..., description="Clear explanation of the rationale")
    suggested_negotiation_target_egp: Optional[float] = Field(None, description="Target price if NEGOTIATE")
    key_positive_drivers: List[str] = Field(default_factory=list)
    key_risk_drivers: List[str] = Field(default_factory=list)
    data_quality_warnings: List[str] = Field(default_factory=list)
    timestamp: str
