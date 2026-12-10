"""Comprehensive Integration & Validation Test Suite (Phase 7).

Covers:
1. Dataset integrity (>3000 real records, no duplicates, clear synthetic provenance)
2. Individual agents (Person 2 Market, Person 3 Comps, Person 4 Financial/Risk, Person 5 Decision)
3. LangGraph Orchestrator (parallel + sequential execution, missing/invalid inputs, agent retries/failures)
4. FastAPI REST API endpoints (/health, /api/properties, /api/analyze, /api/analysis/{id}, /api/dashboard/summary, /api/reports/{id}/markdown)
5. Multi-city, multi-property-type end-to-end workflows (Real, Aqarmap, Synthetic, and Custom properties)
"""

from __future__ import annotations

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from backend.app.agents.comps_agent_adapter import IntegratedCompsAgent
from backend.app.agents.decision_agent import FinalDecisionAgent
from backend.app.agents.financial_risk_agent import IntegratedFinancialRiskAgent
from backend.app.agents.market_agent import IntegratedMarketAgent
from backend.app.core.config import settings
from backend.app.main import app
from backend.app.orchestrator.graph import build_orchestrator_graph
from backend.app.orchestrator.nodes import AGENT_REGISTRY, NodeExecutionStatus
from backend.app.schemas.contracts import PropertyInput


@pytest.fixture(scope="module")
def sample_real_prop():
    return PropertyInput(
        listing_id="TEST-REAL-NC-01",
        property_type="Apartment",
        city="New Cairo",
        location="Fifth Settlement",
        area_sqm=165.0,
        bedrooms=3,
        bathrooms=2,
        asking_price_egp=7_500_000.0,
        finishing_level="Finished",
        is_verified_transaction=False,
        is_synthetic=False,
    )


# ---------------------------------------------------------------------------
# 1. Data Expansion & Quality Validation Tests
# ---------------------------------------------------------------------------
def test_expanded_dataset_meets_3000_target_and_provenance():
    master_path = settings.DATA_PROCESSED_DIR / "properties_master_cleaned.csv"
    assert master_path.exists(), "Cleaned master dataset missing"
    df = pd.read_csv(master_path, low_memory=False)

    assert len(df) >= 3000
    real_count = int((~df["is_synthetic"]).sum())
    syn_count = int(df["is_synthetic"].sum())
    assert real_count >= 3000, f"Expected >= 3000 real records, got {real_count}"
    assert syn_count == 2500
    assert df["property_id"].is_unique
    assert (df["asking_price_egp"] > 0).all()
    assert (df["area_sqm"] > 10).all()
    assert (df["transaction_price_verified"] == False).all()


# ---------------------------------------------------------------------------
# 2. Individual Agent Tests (Persons 2, 3, 4, 5)
# ---------------------------------------------------------------------------
def test_person2_market_agent(sample_real_prop):
    agent = IntegratedMarketAgent()
    out = agent.analyze(sample_real_prop)
    assert out.avg_price_per_sqm_egp > 10_000
    assert out.area_demand_level in ("High", "Moderate", "Low")
    assert 0.0 < out.data_confidence <= 1.0
    assert len(out.key_amenities) >= 3
    assert len(out.monthly_trend_series) >= 5


def test_person3_comps_agent_real_and_synthetic(sample_real_prop):
    agent = IntegratedCompsAgent()
    out_real = agent.find_comparables(sample_real_prop)
    assert out_real.status == "estimated"
    assert out_real.matched_comps_count >= 3
    assert out_real.estimated_fair_market_value_egp > 0
    assert out_real.corpus == "real"

    syn_prop = PropertyInput(
        listing_id="EGP-000001",
        property_type="Apartment",
        city="6th of October",
        location="October Gardens",
        area_sqm=170.5,
        bedrooms=4,
        bathrooms=4,
        asking_price_egp=3_660_000.0,
        is_synthetic=True,
    )
    out_syn = agent.find_comparables(syn_prop)
    assert out_syn.status == "estimated"
    assert out_syn.corpus == "synthetic"
    assert "EGP-000001" not in [c["comp_id"] for c in out_syn.comparables_summary]


def test_person4_financial_and_risk_agent(sample_real_prop):
    agent = IntegratedFinancialRiskAgent()
    # Dynamic real property
    fin = agent.evaluate_returns(sample_real_prop)
    assert fin.estimated_monthly_rent_egp > 0
    assert fin.noi_egp > 0
    assert len(fin.scenario_analysis) == 3

    risk = agent.assess_risk(sample_real_prop)
    assert 1.0 <= risk.overall_risk_score <= 10.0
    assert risk.risk_level in ("Low", "Medium", "High", "Critical")
    assert len(risk.dimensions) == 9

    # Stored EGP-* property
    syn_prop = PropertyInput(
        listing_id="EGP-000001",
        property_type="Apartment",
        city="6th of October",
        location="October Gardens",
        area_sqm=170.5,
        bedrooms=4,
        bathrooms=4,
        asking_price_egp=3_660_000.0,
        is_synthetic=True,
    )
    syn_fin = agent.evaluate_returns(syn_prop)
    assert syn_fin.financial_data_type == "synthetic_assumptions"
    assert syn_fin.irr_5y_levered_pct is not None


def test_person5_final_decision_agent_verdicts(sample_real_prop):
    mkt = IntegratedMarketAgent().analyze(sample_real_prop)
    cmp = IntegratedCompsAgent().find_comparables(sample_real_prop)
    fr = IntegratedFinancialRiskAgent()
    fin = fr.evaluate_returns(sample_real_prop, cmp)
    rsk = fr.assess_risk(sample_real_prop, mkt)

    dec_agent = FinalDecisionAgent()
    rec = dec_agent.evaluate(sample_real_prop, mkt, cmp, fin, rsk)
    assert rec.decision in ("BUY", "HOLD", "SELL")
    assert 0.0 <= rec.decision_score_0_100 <= 100.0
    assert rec.structured_report.get("verdict") == rec.decision

    # Knockout risk must force SELL
    knockout_risk = rsk.model_copy(update={"knockout_flag": True, "overall_risk_score": 8.5, "risk_level": "High"})
    rec_sell = dec_agent.evaluate(sample_real_prop, mkt, cmp, fin, knockout_risk)
    assert rec_sell.decision == "SELL"

    # Missing both comps and financials must safely reject (SELL, low confidence)
    rec_missing = dec_agent.evaluate(sample_real_prop, mkt, None, None, rsk)
    assert rec_missing.decision == "SELL"
    assert rec_missing.confidence_score <= 0.25


# ---------------------------------------------------------------------------
# 3. LangGraph Orchestrator Resilience & Retry Tests
# ---------------------------------------------------------------------------
def test_orchestrator_abort_on_missing_or_invalid_input():
    graph = build_orchestrator_graph()
    res = graph.invoke({})
    assert res.get("should_abort") is True
    assert res.get("final_recommendation") is None


def test_orchestrator_agent_failure_recovery(sample_real_prop, monkeypatch):
    class FailingMarket:
        def analyze(self, prop):
            raise TimeoutError("Simulated API timeout")

    monkeypatch.setitem(AGENT_REGISTRY, "market_agent", FailingMarket())
    graph = build_orchestrator_graph()
    res = graph.invoke({
        "property_input": sample_real_prop,
        "execution_status": {},
        "retry_counts": {},
        "errors": [],
        "data_quality_warnings": [],
    })

    assert res["execution_status"]["market_analysis"] == NodeExecutionStatus.FAILED.value
    assert res["execution_status"]["comparable_properties"] == NodeExecutionStatus.SUCCESS.value
    assert res["execution_status"]["financial_analysis"] == NodeExecutionStatus.SUCCESS.value
    assert res["execution_status"]["risk_analysis"] == NodeExecutionStatus.SUCCESS.value
    assert res["execution_status"]["decision_synthesis"] == NodeExecutionStatus.SUCCESS.value
    assert res["final_recommendation"].decision in ("BUY", "HOLD", "SELL")


# ---------------------------------------------------------------------------
# 4. FastAPI Endpoints & End-to-End Integration Tests
# ---------------------------------------------------------------------------
def test_fastapi_endpoints_end_to_end():
    with TestClient(app) as client:
        # Health
        h = client.get("/health")
        assert h.status_code == 200
        assert h.json()["real_records"] >= 3000

        # Paginated Properties & Search
        props = client.get("/api/properties?page=1&page_size=10&city=New%20Cairo")
        assert props.status_code == 200
        assert props.json()["total"] > 0

        # Detail
        detail = client.get("/api/properties/AQM-NC-001")
        assert detail.status_code == 200
        assert detail.json()["property_id"] == "AQM-NC-001"

        # 404 for nonexistent property
        missing = client.get("/api/properties/NON-EXISTENT-999")
        assert missing.status_code == 404

        # Analyze multiple cities & property types
        for payload in [
            {"listing_id": "REAL-000001"},
            {"listing_id": "AQM-NC-001"},
            {"listing_id": "EGP-000001"},
            {
                "property_type": "Duplex",
                "city": "Sheikh Zayed",
                "location": "Beverly Hills",
                "area_sqm": 240,
                "bedrooms": 4,
                "bathrooms": 4,
                "asking_price_egp": 11_500_000,
                "finishing_level": "Super Lux",
                "expected_monthly_rent_egp": 65000,
            },
        ]:
            resp = client.post("/api/analyze", json=payload)
            assert resp.status_code == 200
            body = resp.json()
            assert body["status"] == "COMPLETED"
            assert body["investment_verdict"]["decision"] in ("BUY", "HOLD", "SELL")
            aid = body["analysis_id"]

            # Retrieve persisted analysis & markdown report
            saved = client.get(f"/api/analysis/{aid}")
            assert saved.status_code == 200
            assert saved.json()["analysis_id"] == aid

            md = client.get(f"/api/reports/{aid}/markdown")
            assert md.status_code == 200
            assert "Investment Intelligence Report" in md.text

        # Invalid custom input rejected cleanly
        bad = client.post("/api/analyze", json={"location": "Maadi", "area_sqm": -10, "asking_price_egp": 1000000})
        assert bad.status_code == 422

        # Dashboard summary
        dash = client.get("/api/dashboard/summary")
        assert dash.status_code == 200
        assert len(dash.json()["city_statistics"]) >= 8
        assert len(dash.json()["market_trends"]) >= 10
        assert dash.json()["analyses_telemetry"]["total_analyses_run"] >= 4
