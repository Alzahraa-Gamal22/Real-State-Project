"""FastAPI Request & Response Schemas."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class AnalyzePropertyRequest(BaseModel):
    """Input payload for POST /api/analyze.

    Either supply `listing_id` of an existing property in the dataset OR provide
    property attributes directly (or both, where explicit attributes override).
    """
    listing_id: Optional[str] = Field(None, description="Optional existing property_id (e.g. REAL-000001, EGP-000001, AQM-NC-001)")
    property_type: Optional[str] = Field("Apartment", description="Apartment, Studio, Villa, Duplex, Penthouse")
    city: Optional[str] = Field(None, description="Egyptian city (e.g. New Cairo, Sheikh Zayed, Maadi)")
    location: Optional[str] = Field(None, description="District or compound name")
    area_sqm: Optional[float] = Field(None, gt=0, description="Property area in square meters")
    bedrooms: Optional[int] = Field(None, ge=0, description="Number of bedrooms")
    bathrooms: Optional[int] = Field(None, ge=0, description="Number of bathrooms")
    asking_price_egp: Optional[float] = Field(None, gt=0, description="Asking price in EGP")
    finishing_level: Optional[str] = Field("Unspecified", description="Core & Shell, Semi-Finished, Finished, Lux, Super Lux")
    construction_status: Optional[str] = Field("ready", description="ready or under_construction")
    floor_level: Optional[float] = Field(None, ge=0)
    year_built: Optional[float] = Field(None)
    advertised_down_payment_egp: Optional[float] = Field(None, ge=0)
    advertised_installment_term: Optional[str] = Field(None)
    expected_monthly_rent_egp: Optional[float] = Field(None, ge=0, description="Optional user-expected monthly rent in EGP")
    down_payment_pct: Optional[float] = Field(None, ge=0.05, le=1.0)
    interest_rate: Optional[float] = Field(None, ge=0.0, le=0.50)
    loan_term_years: Optional[int] = Field(None, ge=0, le=30)


class PropertyListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    items: List[Dict[str, Any]]


class HealthResponse(BaseModel):
    status: str
    app_name: str
    version: str
    dataset_records: int
    real_records: int
    synthetic_records: int
