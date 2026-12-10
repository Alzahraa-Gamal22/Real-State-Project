import argparse
import json
from pathlib import Path
import pandas as pd

from data_loader import load_data, get_property_bundle
from financial_model import calculate_financials, scenario_analysis
from risk_agent import assess_risk

def build_output(property_id, data):
    listing, fin, risk, market, index = get_property_bundle(property_id, data)
    metrics = calculate_financials(listing, fin)
    scenarios = scenario_analysis(metrics)
    risk_output = assess_risk(risk, market, index)
    warnings = []
    if str(listing.get("price_type", "")).startswith("asking_price") or not bool(listing.get("transaction_price_verified", False)):
        warnings.append("Listing price is an asking price and is not a verified transaction price.")
    if bool(listing.get("is_synthetic", False)) or str(fin.get("financial_data_type", "")).startswith("synthetic") or str(risk.get("risk_data_type", "")).startswith("synthetic"):
        warnings.append("Input records are synthetic/modelled assumptions, not verified real-world evidence.")
    if market is not None and str(market.get("market_data_type", "")).startswith("synthetic"):
        warnings.append("Market snapshot is synthetic; treat market indicators as illustrative.")
    return {
        "agent": "Agent 4 - Financial Analysis & Risk",
        "property_id": str(property_id),
        "property": {
            "property_type": str(listing.get("property_type")),
            "city": str(listing.get("city")),
            "location": str(listing.get("location")),
            "area_sqm": float(listing.get("area_sqm")),
            "asking_price_egp": float(listing.get("asking_price_egp")),
            "asking_price_per_sqm_egp": float(listing.get("asking_price_per_sqm_egp")),
            "transaction_price_verified": bool(listing.get("transaction_price_verified", False)),
        },
        "financial_metrics": metrics,
        "scenario_analysis": scenarios,
        "risk_assessment": risk_output,
        "data_quality": {
            "financial_data_type": metrics["financial_data_type"],
            "risk_data_type": risk_output["risk_data_type"],
            "market_snapshot_found": market is not None,
            "market_index_months": int(len(index)),
            "warnings": warnings,
        },
        "assumptions": [
            "Financial calculations use the supplied financial_inputs.csv values.",
            "Scenario analysis changes vacancy only; operating expenses and debt service are held constant.",
            "IRR values are read from the supplied five-year modelled fields; they are not recalculated without annual cash-flow schedules.",
            "Risk score and risk level are read from risk_features.csv; dimensions are passed through without recomputing the score.",
        ],
    }

def main():
    parser = argparse.ArgumentParser(description="Run Agent 4 for one property or all properties.")
    parser.add_argument("--property-id", default=None, help="Property ID, e.g. EGP-000001. Defaults to first row.")
    parser.add_argument("--all", action="store_true", help="Export a summary CSV for all 2,500 properties.")
    parser.add_argument("--data-dir", default=None, help="Optional folder containing the five CSV files.")
    args = parser.parse_args()
    data = load_data(args.data_dir) if args.data_dir else load_data()
    if args.all:
        rows=[]
        for pid in data["listings"]["property_id"]:
            out=build_output(pid, data)
            m=out["financial_metrics"]; r=out["risk_assessment"]
            rows.append({
                "property_id":pid, "city":out["property"]["city"], "location":out["property"]["location"],
                "noi_egp":m["noi_egp"], "cap_rate_pct":m["cap_rate_pct"],
                "cash_flow_after_debt_egp":m["annual_cash_flow_after_debt_egp"],
                "irr_5y_levered_pct":m["irr_5y_levered_pct"],
                "risk_level":r["overall_level"], "risk_score":r["risk_score"],
                "knockout_flag":r["knockout_flag"]
            })
        output_path=Path("agent4_all_properties.csv")
        pd.DataFrame(rows).to_csv(output_path,index=False)
        print(f"Exported {len(rows)} property results to {output_path.resolve()}")
        return
    property_id=args.property_id or str(data["listings"].iloc[0]["property_id"])
    output=build_output(property_id,data)
    print("=== AGENT 4 FINANCIAL & RISK OUTPUT ===")
    print(json.dumps(output, indent=2, ensure_ascii=False, allow_nan=False))
    print("\n=== UNDERWRITING SUMMARY ===")
    m=output["financial_metrics"]; r=output["risk_assessment"]
    print(f"Property: {output['property']['property_type']} - {output['property']['city']} / {output['property']['location']}")
    print(f"NOI: {m['noi_egp']:,.2f} EGP | Cap Rate: {m['cap_rate_pct']:.2f}%")
    print(f"Cash Flow After Debt: {m['annual_cash_flow_after_debt_egp']:,.2f} EGP")
    print(f"5Y Levered IRR: {m['irr_5y_levered_pct']:.2f}%" if m["irr_5y_levered_pct"] is not None else "5Y Levered IRR: unavailable")
    print(f"Risk: {r['overall_level']} ({r['risk_score']}/100) | Knockout: {r['knockout_flag']}")
    if output["data_quality"]["warnings"]:
        print("Warnings:")
        for warning in output["data_quality"]["warnings"]:
            print(f"- {warning}")

if __name__ == "__main__":
    main()
