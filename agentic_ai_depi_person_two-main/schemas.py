from typing import List
from pydantic import BaseModel, Field


class MarketAnalysisOutput(BaseModel):
  location: str = Field(description="Name of the real estate location or district")
  avg_price_per_meter: float = Field(
      description="Average price per square meter in local currency"
  )
  rental_yield_estimate: str = Field(
      description="Estimated rental yield percentage (e.g., 7-9%)"
  )
  market_demand: str = Field(
      description="Market demand level: High, Medium, or Low"
  )
  key_amenities: List[str] = Field(
      description="Top facilities and amenities available in the area"
  )
  market_trends_summary: str = Field(
      description="Brief summary of market trends and price movements"
  )
  confidence_level: float = Field(
      description="Confidence level of the analysis ranging from 0 to 1"
  )