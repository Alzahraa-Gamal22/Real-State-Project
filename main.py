"""Main Execution Entry Point for Autonomous Real Estate Investment Intelligence.

Runs the Investment Orchestrator on actual Egyptian market listings from the
starter pack, prints detailed execution traces, and serializes the final
structured investment recommendation.
"""

import sys
import json
from pathlib import Path

# Add src to Python path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from orchestrator.data_loader import load_properties_from_csv
from orchestrator.graph import build_orchestrator_graph
from orchestrator.output_formatter import format_final_output


def run_pipeline_for_listing(csv_path: str, listing_index: int = 0):
    print("=" * 80)
    print("AUTONOMOUS REAL ESTATE INVESTMENT INTELLIGENCE")
    print("Person 1 — Investment Orchestrator Agent Pipeline")
    print("=" * 80)

    # 1. Load Listings
    print(f"\n[1/4] Ingesting properties from: {csv_path}")
    properties = load_properties_from_csv(csv_path)
    if not properties:
        print("Error: No properties found in CSV dataset.")
        return

    prop = properties[listing_index]
    print(f"Loaded {len(properties)} listings. Selected Listing #{listing_index + 1}:")
    print(f"  - Listing ID: {prop.listing_id}")
    print(f"  - Type: {prop.property_type}")
    print(f"  - Location: {prop.location}")
    print(f"  - Area: {prop.area_sqm} sqm ({prop.bedrooms} bed, {prop.bathrooms} bath)")
    print(f"  - Asking Price: {prop.asking_price_egp:,.0f} EGP ({prop.price_per_sqm_calculated_egp:,.0f} EGP/sqm)")
    print(f"  - Finishing: {prop.finishing_level}")
    print(f"  - Source: {prop.source_url}")

    # 2. Build LangGraph
    print("\n[2/4] Initializing LangGraph Multi-Agent Orchestrator...")
    graph = build_orchestrator_graph()

    # 3. Execute Workflow
    initial_state = {
        "property_input": prop,
        "execution_status": {},
        "retry_counts": {},
        "errors": [],
        "data_quality_warnings": []
    }

    print("\n[3/4] Executing Workflow Nodes (Input Validation -> Parallel Analysis -> Comps/Financial -> Decision Synthesis)...")
    final_state = graph.invoke(initial_state)

    # 4. Format and Display Output
    print("\n[4/4] Generating Standardized Frontend JSON Payload...")
    output = format_final_output(final_state)

    print("\n" + "=" * 80)
    print("INVESTMENT DECISION SUMMARY")
    print("=" * 80)
    verdict = output["investment_verdict"]
    print(f"DECISION:         [{verdict['decision']}] (Confidence: {verdict['confidence_score'] * 100:.1f}%)")
    if verdict.get("suggested_negotiation_target_egp"):
        print(f"TARGET OFFER:     {verdict['suggested_negotiation_target_egp']:,.0f} EGP")
    print(f"\nEXECUTIVE SUMMARY:")
    print(f"  {verdict['executive_summary']}")
    
    print("\nKEY POSITIVE DRIVERS:")
    for d in verdict["key_positive_drivers"]:
        print(f"  (+) {d}")

    print("\nKEY RISK DRIVERS:")
    for r in verdict["key_risk_drivers"]:
        print(f"  (!) {r}")

    print("\nDATA QUALITY & SOURCE AUDIT:")
    for w in output["transparency_and_audit"]["data_quality_warnings"]:
        print(f"  [WARN] {w}")

    print("\nEXECUTION STATUS BY NODE:")
    for node, st in output["transparency_and_audit"]["execution_status_by_agent"].items():
        retries = output["transparency_and_audit"]["retry_telemetry"].get(node, 0)
        print(f"  - {node:<25}: {st} (retries: {retries})")

    # Save to JSON artifact
    out_file = Path(__file__).parent / "sample_orchestrator_output.json"
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    print(f"\n[OK] Full JSON payload exported to: {out_file.name}")


if __name__ == "__main__":
    csv_file = Path(__file__).parent / "egypt_real_estate_csv_starter_pack (1)" / "properties_listings.csv"
    run_pipeline_for_listing(str(csv_file), listing_index=0)
