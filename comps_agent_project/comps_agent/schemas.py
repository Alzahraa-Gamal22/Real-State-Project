"""Shared data contracts for the Comps Agent (Person 3).

Output key names intentionally match the existing `agent_data_loader.Dataset.synthetic_comps`
(`status`, `comps_count`, `comparables`, `estimated_price_per_sqm_egp`,
`estimated_market_value_egp`) so other agents can consume them without changes.
"""
from __future__ import annotations

from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class PropertyInput(BaseModel):
    """Minimum info needed to find comparables. Everything except area/bedrooms is optional."""

    property_id: Optional[str] = None  # if it exists in the corpus it is excluded (no leakage)
    city: Optional[str] = None
    location: Optional[str] = None
    property_type: Optional[str] = None
    area_sqm: float = Field(gt=0)
    bedrooms: int = Field(ge=0)
    bathrooms: Optional[float] = None
    floor_level: Optional[float] = None
    property_age_years: Optional[float] = None
    finishing_level: Optional[str] = None
    view: Optional[str] = None
    seller_type: Optional[str] = None
    asking_price_egp: Optional[float] = None  # only used for the over/under-priced signal, never for the estimate


class Comparable(BaseModel):
    property_id: str
    location: Optional[str] = None
    city: Optional[str] = None
    area_sqm: float
    bedrooms: int
    asking_price_egp: float
    asking_price_per_sqm_egp: float
    similarity: float = Field(description="0-1, higher = more similar")
    weight: float = Field(description="share of the estimate (sums to 1 across comps)")
    why: str = Field(description="short human-readable reason this property was picked")


class CompsResult(BaseModel):
    status: Literal["estimated", "insufficient_comps"]
    target_property_id: Optional[str] = None
    corpus: str
    scope: str = Field(description="same_location | same_city | global | none")
    comps_count: int
    estimated_price_per_sqm_egp: Optional[float] = None
    estimated_market_value_egp: Optional[float] = None
    value_range_low_egp: Optional[float] = None
    value_range_high_egp: Optional[float] = None
    confidence_score: float = 0.0  # 0-1
    confidence_label: Literal["high", "medium", "low", "none"] = "none"
    asking_price_egp: Optional[float] = None
    price_gap_pct: Optional[float] = Field(None, description="(asking - estimate)/estimate; >0 means asking is above comps")
    valuation_signal: Optional[Literal["undervalued", "fair", "overvalued"]] = None
    comparables: List[Comparable] = []
    explanation: str = ""
    warnings: List[str] = []
    valuation_method: str = "similarity_weighted_median_ppsm"
    price_type: str = "asking_price_not_verified_transaction"
    target_asking_price_used: bool = False
