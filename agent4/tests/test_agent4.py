import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from data_loader import load_data
from agent4_runner import build_output

def test_all_files_load_and_ids_match():
    data=load_data()
    ids=set(data["listings"].property_id)
    assert ids == set(data["financial"].property_id) == set(data["risk"].property_id)
    assert len(ids)==2500

def test_first_property_has_complete_output():
    data=load_data()
    pid=data["listings"].iloc[0].property_id
    out=build_output(pid,data)
    assert out["property_id"]==pid
    assert out["financial_metrics"]["noi_egp"] > 0
    assert len(out["scenario_analysis"])==3
    assert out["risk_assessment"]["overall_level"] in {"Low","Medium","High"}

def test_unknown_property_raises():
    data=load_data()
    try:
        build_output("NOT-A-REAL-ID",data)
    except KeyError:
        return
    assert False, "Expected KeyError for unknown property ID"

def test_all_properties_have_five_year_irr():
    data=load_data()
    assert data["financial"]["irr_5y_levered"].notna().all()
    assert data["financial"]["irr_5y_unlevered"].notna().all()
