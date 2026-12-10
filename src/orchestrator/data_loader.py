"""Data Ingestion & Normalization Layer for the Investment Orchestrator.

Decouples data acquisition from orchestration. Translates raw CSV listings or
frontend JSON payloads into validated PropertyInput contracts.
"""

import csv
from pathlib import Path
from typing import Dict, Any, List, Optional
from orchestrator.contracts import PropertyInput


def load_property_from_dict(data: Dict[str, Any]) -> PropertyInput:
    """Validates and converts an in-memory dictionary (from API or Streamlit) into a PropertyInput."""
    # Handle possible string number conversions if incoming from web form
    clean_data = dict(data)
    if "area_sqm" in clean_data and isinstance(clean_data["area_sqm"], str):
        clean_data["area_sqm"] = float(clean_data["area_sqm"].replace(",", ""))
    if "asking_price_egp" in clean_data and isinstance(clean_data["asking_price_egp"], str):
        clean_data["asking_price_egp"] = float(clean_data["asking_price_egp"].replace(",", ""))
    if "bedrooms" in clean_data and isinstance(clean_data["bedrooms"], str):
        clean_data["bedrooms"] = int(clean_data["bedrooms"])
    if "bathrooms" in clean_data and isinstance(clean_data["bathrooms"], str):
        clean_data["bathrooms"] = int(clean_data["bathrooms"])
    if "advertised_down_payment_egp" in clean_data and isinstance(clean_data["advertised_down_payment_egp"], str):
        val = clean_data["advertised_down_payment_egp"].strip()
        clean_data["advertised_down_payment_egp"] = float(val) if val else None

    return PropertyInput(**clean_data)


def load_properties_from_csv(csv_path: str | Path) -> List[PropertyInput]:
    """Reads the Egyptian starter pack properties_listings.csv and parses each row."""
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"Listing dataset not found at: {path}")

    properties = []
    with open(path, mode="r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                # Map CSV column headers into PropertyInput fields
                down_payment = row.get("advertised_down_payment_egp")
                down_payment_val = float(down_payment) if down_payment and down_payment.strip() else None

                calc_price_sqm = row.get("price_per_sqm_calculated_egp")
                calc_val = float(calc_price_sqm) if calc_price_sqm and calc_price_sqm.strip() else None

                prop = PropertyInput(
                    listing_id=row["listing_id"].strip(),
                    property_type=row.get("property_type", "Apartment").strip(),
                    location=row.get("location", "New Cairo").strip(),
                    area_sqm=float(row["area_sqm"]),
                    bedrooms=int(float(row.get("bedrooms", 0))),
                    bathrooms=int(float(row.get("bathrooms", 0))),
                    asking_price_egp=float(row["asking_price_egp"]),
                    finishing_level=row.get("finishing_level", "Unspecified"),
                    advertised_down_payment_egp=down_payment_val,
                    advertised_installment_term=row.get("advertised_installment_term") or None,
                    source_url=row.get("source_url") or None,
                    price_per_sqm_calculated_egp=calc_val,
                    is_verified_transaction=str(row.get("transaction_price_verified", "False")).lower() in ["true", "1"],
                    data_type=row.get("data_type", "Observed asking-price listing")
                )
                properties.append(prop)
            except Exception as e:
                # Log invalid row and continue
                print(f"Warning: Skipping malformed row {row.get('listing_id')}: {e}")

    return properties
