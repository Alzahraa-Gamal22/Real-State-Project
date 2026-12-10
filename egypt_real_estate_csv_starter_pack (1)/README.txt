Egypt Real Estate Intelligence — starter CSV package
Snapshot date: 2026-10-15

Files
- properties_listings.csv: 25 observed asking-price examples surfaced in Aqarmap search results. The asking prices are not verified transaction prices. Price per sqm shown by the source is retained separately from a calculated value.
- market_snapshot.csv: high-level market metrics reported on Aqarmap category pages. Market segments differ; do not compare them as if they describe the same property mix.
- financial_inputs_template.csv: empty schema for rents, operating costs, vacancy and financing. These values were not invented.
- risk_features_template.csv: empty schema for risk-related features requiring separate evidence and verification.

Primary sources
- New Cairo apartments: https://aqarmap.com.eg/en/for-sale/apartment/cairo/new-cairo/
- Greater Cairo apartments: https://aqarmap.com.eg/en/for-sale/apartment/cairo/
- New Cairo all-property listings: https://aqarmap.com.eg/en/for-sale/property-type/cairo/new-cairo/
- New Administrative Capital apartments: https://aqarmap.com.eg/en/for-sale/apartment/cairo/new-administrative-capital/
- Specific Fifth Square listing: https://aqarmap.com.eg/en/listing/6725988-for-sale-cairo-new-cairo-compounds-fifth-square/

Important limitations
1. This is a small seed dataset compiled from visible listing snippets, not a bulk export of the marketplace.
2. Listings can change, be duplicated, be removed, or contain installment pricing. Preserve source URLs and refresh before making decisions.
3. Asking prices are not actual closed-sale prices.
4. Rental yields, ROI, cap rate, cash flow, vacancy and risk scores cannot be reliably computed until verified rent, expense, financing and risk inputs are collected.
5. Check the source website's terms and permissions before automated collection or redistribution.
6. Blank template files are intentionally empty to prevent fabricated data.
