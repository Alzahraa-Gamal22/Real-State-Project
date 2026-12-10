# Data Quality & Provenance Report — Autonomous Real Estate Investment Intelligence

**Generated:** 2026-12-04T21:09:40.497003+00:00

## 1. Dataset Volume & Provenance Summary
- **Total Clean Usable Records:** `7,139`
- **Real Asking-Price Records (`is_synthetic=False`):** `4,639` (exceeds the 3,000-record target using real listings alone)
- **Synthetic Benchmark Records (`is_synthetic=True`):** `2,500` (paired 1:1 with `financial_inputs.csv` and `risk_features.csv`)
- **Duplicates Removed (Real Corpus):** `6`
- **Outliers Flagged (`is_price_outlier=True`):** `77` (bounds: 3,000 – 107,500 EGP/sqm)
- **Real Listings Mapped to Egyptian Cities:** `1,280` / `4,639` (27.59%)

## 2. Valuation & Price Summary (EGP)
- **Asking Price Range:** 600,000 – 51,000,000 EGP (Median: **4,960,000 EGP**)
- **Price/Sqm Range:** 8,000 – 145,122 EGP/m² (Median: **36,111 EGP/m²**)

## 3. Distribution by City
| City | Record Count |
| :--- | ---: |
| Greater Cairo / Other | 2,010 |
| Unspecified | 1,349 |
| New Cairo | 975 |
| 6th of October | 556 |
| Sheikh Zayed | 516 |
| Nasr City | 386 |
| Maadi | 337 |
| New Administrative Capital | 325 |
| Heliopolis | 297 |
| Mokattam | 190 |
| Hurghada | 80 |
| Giza | 71 |
| Alexandria | 15 |
| Suez | 12 |
| New Alamein | 9 |
| El Obour | 9 |
| El Shorouk | 2 |

## 4. Data Integrity & Provenance Rules
- **No Fabricated Transactions:** All rows carry `transaction_price_verified=False` and explicit `price_type`.
- **Strict Synthetic Separation:** `is_synthetic` and `data_origin` distinguish real scraped/observed listings from synthetic underwriting benchmarks.
- **No Silent Financial Fabrication:** Real listings without verified rent/expense records keep null financial columns in the CSV; runtime underwriting uses explicitly flagged assumptions.

## 5. Generated EDA Charts
- `city_median_price_per_sqm.png`
- `real_vs_synthetic_distribution.png`
- `property_type_and_finishing.png`
- `market_index_trends.png`