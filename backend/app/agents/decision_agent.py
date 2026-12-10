"""Person 5 — Final Decision Agent (Completed Missing Teammate Component).

Synthesizes outputs from:
- Person 2: Market Research Agent
- Person 3: Comparable Properties Agent
- Person 4: Financial Analysis & Risk Assessment Agent

Produces a transparent, evidence-backed BUY | HOLD | SELL investment verdict,
multi-pillar reasoning, expected returns summary, understandable risk level,
and a complete structured investment report.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from backend.app.schemas.contracts import (
    ComparablePropertiesOutput,
    FinalRecommendationOutput,
    FinancialAnalysisOutput,
    MarketAnalysisOutput,
    PropertyInput,
    RiskAnalysisOutput,
)

logger = logging.getLogger(__name__)


class FinalDecisionAgent:
    """Person 5: Multi-criteria Investment Decision & Report Synthesis Agent."""

    def evaluate(
        self,
        prop: PropertyInput,
        market: Optional[MarketAnalysisOutput],
        comps: Optional[ComparablePropertiesOutput],
        financials: Optional[FinancialAnalysisOutput],
        risk: Optional[RiskAnalysisOutput],
        data_quality_warnings: Optional[List[str]] = None,
    ) -> FinalRecommendationOutput:
        warnings = list(data_quality_warnings or [])

        # Gatekeeper: Cannot issue a BUY/HOLD verdict if both valuation & financial modeling failed
        if not financials and not comps:
            return FinalRecommendationOutput(
                listing_id=prop.listing_id,
                decision="SELL",
                decision_score_0_100=15.0,
                confidence_score=0.20,
                risk_level="High",
                executive_summary=(
                    "Insufficient analytical evidence to support capital deployment. Both comparable "
                    "valuation and financial underwriting failed to produce verified metrics."
                ),
                detailed_reasoning={"gatekeeper": "Aborted due to missing comps and financial models."},
                expected_returns={},
                suggested_negotiation_target_egp=None,
                key_positive_drivers=[],
                key_risk_drivers=["Critical analytical outputs missing (comps & financial modeling unavailable)."],
                mitigation_steps=["Verify property parameters and re-run analysis once market data is available."],
                data_quality_warnings=warnings,
                structured_report={"status": "INSUFFICIENT_EVIDENCE", "listing_id": prop.listing_id},
                timestamp=datetime.now(timezone.utc).isoformat(),
            )

        positive_drivers: List[str] = []
        risk_drivers: List[str] = []
        mitigations: List[str] = list(risk.mitigations if risk else [])

        # ------------------------------------------------------------------
        # Pillar 1: Valuation Attractiveness (0-100, Weight: 30%)
        # ------------------------------------------------------------------
        discrepancy = comps.price_discrepancy_pct if comps else 0.0
        fair_value = (
            comps.estimated_fair_market_value_egp
            if (comps and comps.estimated_fair_market_value_egp > 0)
            else prop.asking_price_egp
        )
        # Discrepancy <= -10% => 95; 0% => 72; +10% => 45; +25% => 15
        valuation_score = max(10.0, min(98.0, 72.0 - discrepancy * 2.4))
        if comps and comps.status == "insufficient_comps":
            valuation_score = 48.0
            warnings.append("Comparable listings count was insufficient; valuation score defaulted to neutral.")

        if discrepancy <= -5.0:
            positive_drivers.append(
                f"Priced {abs(discrepancy):.1f}% below comps fair market value ({fair_value:,.0f} EGP)."
            )
        elif discrepancy <= 5.0:
            positive_drivers.append(
                f"Asking price aligns within {abs(discrepancy):.1f}% of fair market comps ({fair_value:,.0f} EGP)."
            )
        else:
            risk_drivers.append(
                f"Asking price is {discrepancy:.1f}% above comps fair market estimate ({fair_value:,.0f} EGP)."
            )

        # ------------------------------------------------------------------
        # Pillar 2: Financial Return & Cashflow (0-100, Weight: 30%)
        # ------------------------------------------------------------------
        net_yield = financials.net_rental_yield_pct if financials else 0.0
        gross_yield = financials.gross_rental_yield_pct if financials else 0.0
        cap_rate = financials.cap_rate_pct if financials else 0.0
        annual_cf = financials.estimated_annual_cashflow_egp if financials else 0.0
        coc_roi = financials.cash_on_cash_roi_pct if (financials and financials.cash_on_cash_roi_pct is not None) else net_yield
        irr_lev = financials.irr_5y_levered_pct if financials else None

        # Score net yield & cashflow
        yield_pts = max(10.0, min(95.0, (net_yield / 7.5) * 80.0))
        cf_bonus = 10.0 if annual_cf > 0 else -15.0
        irr_bonus = 8.0 if (irr_lev is not None and irr_lev >= 12.0) else 0.0
        financial_score = max(10.0, min(98.0, yield_pts + cf_bonus + irr_bonus))

        if net_yield >= 6.0:
            positive_drivers.append(f"Strong net rental yield of {net_yield:.2f}% (Cap Rate {cap_rate:.2f}%).")
        elif net_yield >= 4.5:
            positive_drivers.append(f"Moderate net rental yield of {net_yield:.2f}% (Annual Cashflow {annual_cf:,.0f} EGP).")
        else:
            risk_drivers.append(f"Compressed net rental yield ({net_yield:.2f}%) below Cairo 5.0% benchmark.")

        if annual_cf < 0:
            risk_drivers.append(f"Negative annual cash flow after debt service ({annual_cf:,.0f} EGP/yr).")

        # ------------------------------------------------------------------
        # Pillar 3: Market Fundamentals (0-100, Weight: 20%)
        # ------------------------------------------------------------------
        demand_score = float(market.demand_score_0_100 or 70.0) if market else 60.0
        growth_12m = float(market.price_growth_12m_pct or (market.quarterly_growth_rate_pct * 4) or 8.0) if market else 6.0
        market_score = max(15.0, min(98.0, 0.65 * demand_score + 0.35 * min(100.0, growth_12m * 7.5)))

        if market:
            if market.area_demand_level == "High":
                positive_drivers.append(
                    f"High market demand in {market.location or market.market_segment} ({growth_12m:.1f}% 12m growth)."
                )
            elif market.area_demand_level == "Low":
                risk_drivers.append(f"Low area demand signal in {market.location or market.market_segment}.")

        # ------------------------------------------------------------------
        # Pillar 4: Risk & Legal Guardrails (0-100, Weight: 20%)
        # ------------------------------------------------------------------
        overall_risk_10 = risk.overall_risk_score if risk else 5.0
        knockout = risk.knockout_flag if risk else False
        risk_safety_score = max(5.0, min(98.0, 100.0 - overall_risk_10 * 9.0))
        if knockout:
            risk_safety_score = min(risk_safety_score, 15.0)
            risk_drivers.insert(0, "KNOCKOUT FLAG: Severe legal, structural, or compliance risk detected.")

        if risk:
            for rf in risk.risk_flags[:4]:
                if rf not in risk_drivers:
                    risk_drivers.append(rf)

        # ------------------------------------------------------------------
        # Composite Weighted Score & Final Verdict (BUY | HOLD | SELL)
        # ------------------------------------------------------------------
        composite_score = round(
            0.30 * valuation_score
            + 0.30 * financial_score
            + 0.20 * market_score
            + 0.20 * risk_safety_score,
            1,
        )

        target_price: Optional[float] = None
        if knockout or overall_risk_10 >= 7.0 or (discrepancy > 18.0 and net_yield < 4.5) or composite_score < 42.0:
            decision = "SELL"
            summary = (
                f"SELL / AVOID recommendation for {prop.listing_id} (Score: {composite_score}/100, "
                f"Risk: {risk.risk_level if risk else 'High'}). "
                f"{'A critical knockout condition was flagged. ' if knockout else ''}"
                f"The combination of {overall_risk_10:.1f}/10 risk, {discrepancy:+.1f}% price variance vs comps, "
                f"and {net_yield:.2f}% net yield makes capital deployment unattractive at {prop.asking_price_egp:,.0f} EGP."
            )
        elif composite_score >= 66.0 and overall_risk_10 <= 5.5 and discrepancy <= 6.0 and net_yield >= 4.8:
            decision = "BUY"
            summary = (
                f"BUY recommendation for {prop.listing_id} (Score: {composite_score}/100). "
                f"Asking price ({prop.asking_price_egp:,.0f} EGP) is well-aligned ({discrepancy:+.1f}% vs "
                f"fair value {fair_value:,.0f} EGP), backed by {net_yield:.2f}% net rental yield, "
                f"{market.area_demand_level if market else 'Moderate'} market demand, and "
                f"{risk.risk_level if risk else 'Medium'} risk ({overall_risk_10:.1f}/10)."
            )
        else:
            decision = "HOLD"
            if discrepancy > 5.0:
                target_price = round(fair_value * 0.98, -3)
                summary = (
                    f"HOLD / NEGOTIATE recommendation for {prop.listing_id} (Score: {composite_score}/100). "
                    f"Underlying location fundamentals are viable, but the asking price ({prop.asking_price_egp:,.0f} EGP) "
                    f"is {discrepancy:.1f}% above fair market comps ({fair_value:,.0f} EGP). "
                    f"Hold capital or negotiate down toward {target_price:,.0f} EGP before committing."
                )
            else:
                target_price = round(prop.asking_price_egp * 0.93, -3)
                summary = (
                    f"HOLD recommendation for {prop.listing_id} (Score: {composite_score}/100). "
                    f"Returns ({net_yield:.2f}% net yield) and risk ({overall_risk_10:.1f}/10) are borderline. "
                    f"Await stronger cashflow terms or a target discount around {target_price:,.0f} EGP."
                )

        # Confidence combines comps + market + presence of financial/risk evidence
        comps_conf = comps.confidence_score if comps else 0.40
        market_conf = market.data_confidence if market else 0.50
        completeness_bonus = 0.05 if (financials and risk) else -0.10
        confidence = round(max(0.15, min(0.97, (comps_conf + market_conf) / 2.0 + completeness_bonus)), 2)

        expected_returns = {
            "estimated_monthly_rent_egp": financials.estimated_monthly_rent_egp if financials else None,
            "annual_gross_rent_egp": financials.annual_gross_rent_egp if financials else None,
            "gross_rental_yield_pct": gross_yield,
            "net_rental_yield_pct": net_yield,
            "cap_rate_pct": cap_rate,
            "estimated_annual_cashflow_egp": annual_cf,
            "cash_on_cash_roi_pct": coc_roi,
            "irr_5y_levered_pct": irr_lev,
        }

        risk_summary = {
            "overall_risk_score_1_to_10": overall_risk_10,
            "risk_score_0_100": risk.risk_score_0_100 if risk else overall_risk_10 * 10,
            "risk_level": risk.risk_level if risk else "Medium",
            "knockout_flag": knockout,
            "legal_risk_status": risk.legal_risk_status if risk else "Unverified",
            "liquidity_risk": risk.liquidity_risk if risk else "Medium",
        }

        detailed_reasoning = {
            "pillar_scores": {
                "valuation_attractiveness": round(valuation_score, 1),
                "financial_return_quality": round(financial_score, 1),
                "market_fundamentals": round(market_score, 1),
                "risk_and_legal_safety": round(risk_safety_score, 1),
                "composite_weighted_score": composite_score,
            },
            "weights": {"valuation": 0.30, "financial": 0.30, "market": 0.20, "risk": 0.20},
            "valuation_rationale": comps.explanation if comps else "No comparables retrieved.",
            "market_rationale": market.notes if market else "No market benchmark available.",
        }

        ts = datetime.now(timezone.utc).isoformat()
        structured_report = {
            "report_title": f"Investment Intelligence Report — {prop.listing_id}",
            "generated_at_utc": ts,
            "property_profile": prop.model_dump(),
            "verdict": decision,
            "composite_score": composite_score,
            "confidence_score": confidence,
            "executive_summary": summary,
            "suggested_negotiation_target_egp": target_price,
            "expected_returns": expected_returns,
            "risk_summary": risk_summary,
            "pillar_breakdown": detailed_reasoning,
            "positive_drivers": positive_drivers,
            "risk_drivers": risk_drivers,
            "recommended_mitigations": mitigations,
            "data_quality_warnings": warnings,
        }

        return FinalRecommendationOutput(
            listing_id=prop.listing_id,
            decision=decision,
            decision_score_0_100=composite_score,
            confidence_score=confidence,
            risk_level=risk.risk_level if risk else "Medium",
            executive_summary=summary,
            detailed_reasoning=detailed_reasoning,
            expected_returns=expected_returns,
            suggested_negotiation_target_egp=target_price,
            key_positive_drivers=positive_drivers,
            key_risk_drivers=risk_drivers,
            mitigation_steps=mitigations,
            data_quality_warnings=warnings,
            structured_report=structured_report,
            timestamp=ts,
        )
