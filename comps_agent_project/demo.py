"""Quick demo: python demo.py [PROPERTY_ID] [synthetic|real]"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from comps_agent import CompsAgent

pid = sys.argv[1] if len(sys.argv) > 1 else "EGP-000001"
corpus = sys.argv[2] if len(sys.argv) > 2 else ("real" if pid.startswith("REAL") else "synthetic")
res = CompsAgent(Path(__file__).parent / "data", corpus).run(pid)
print(res.explanation, "\n")
for c in res.comparables:
    print(f"  {c.property_id}  {c.area_sqm:>5.0f}m2  {c.bedrooms}BR  {c.asking_price_per_sqm_egp:>9,.0f}/m2  w={c.weight:.2f}  ({c.why})")
print("\nWarnings:", *res.warnings, sep="\n  - ")
Path(__file__).with_name("sample_output.json").write_text(json.dumps(res.model_dump(), indent=2, ensure_ascii=False))
