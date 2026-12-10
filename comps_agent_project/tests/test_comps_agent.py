import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from comps_agent import CompsAgent, CompsConfig, PropertyInput  # noqa: E402

CFG = CompsConfig(calibration_n=150)


@pytest.fixture(scope="module")
def agent():
    return CompsAgent(ROOT / "data", "synthetic", CFG)


@pytest.fixture(scope="module")
def real_agent():
    return CompsAgent(ROOT / "data", "real", CFG)


def test_estimates_by_property_id(agent):
    r = agent.run("EGP-000001")
    assert r.status == "estimated" and r.comps_count >= 3
    assert r.value_range_low_egp < r.estimated_market_value_egp < r.value_range_high_egp
    assert abs(sum(c.weight for c in r.comparables) - 1) < 0.02
    assert r.target_asking_price_used is False


def test_target_never_among_its_own_comps(agent):
    for pid in agent.df.property_id.head(40):
        assert pid not in [c.property_id for c in agent.run(pid).comparables]


def test_estimate_independent_of_target_price(agent):
    """No leakage: changing the target's own asking price must not change the estimate."""
    base = agent.run("EGP-000010")
    p = agent._resolve("EGP-000010").model_copy(update={"asking_price_egp": 99_000_000})
    p.property_id = "EGP-000010"
    changed = agent.run(p)
    assert base.estimated_market_value_egp == changed.estimated_market_value_egp
    assert changed.valuation_signal == "overvalued"


def test_new_property_without_id(agent):
    r = agent.run({"city": "New Cairo", "location": None, "area_sqm": 150, "bedrooms": 3, "property_type": "Apartment"})
    assert r.status == "estimated" and r.scope == "same_city"
    assert r.warnings


def test_insufficient_comps_is_safe(agent):
    r = agent.run({"area_sqm": 5000, "bedrooms": 3})
    assert r.status == "insufficient_comps" and r.estimated_market_value_egp is None and r.comps_count == 0


def test_output_keys_compatible_with_team_loader(agent):
    d = agent.run("EGP-000002").model_dump()
    for k in ["status", "comps_count", "comparables", "estimated_price_per_sqm_egp", "estimated_market_value_egp"]:
        assert k in d


def test_langgraph_node_contract(agent):
    out = agent.run_state({"property": {"area_sqm": 120, "bedrooms": 2, "city": "Maadi"}, "other": 1})
    assert out["other"] == 1 and out["comps"]["status"] == "estimated"


def test_unknown_id_raises(agent):
    with pytest.raises(KeyError):
        agent.run("NOPE")


def test_invalid_input_rejected(agent):
    with pytest.raises(Exception):
        PropertyInput(area_sqm=-5, bedrooms=2)


def test_real_corpus_dedup_and_junk_locations(real_agent):
    assert real_agent.df.property_id.is_unique
    assert not real_agent.df.location.isin(["al", "the heart of", "unknown"]).any()
    r = real_agent.run("REAL-000001")
    assert r.status == "estimated"


def test_real_global_scope_is_flagged_low_confidence(real_agent):
    r = real_agent.run({"area_sqm": 140, "bedrooms": 3})
    assert r.scope == "global" and r.confidence_label in ("low", "medium")
    assert any("wider scope" in w for w in r.warnings)
