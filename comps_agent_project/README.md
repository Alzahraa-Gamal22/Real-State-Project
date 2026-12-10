# Comps Agent (Person 3)

Finds similar listings for a property and estimates its fair value + range + confidence, with an explanation.

## Run
```bash
pip install pandas numpy pydantic pytest      # chromadb optional (auto-used if installed)
python demo.py EGP-000001                     # synthetic corpus (listings_master.csv)
python demo.py REAL-000001                    # real asking-price corpus (comps_real_clean.csv)
python evaluate.py                            # leave-one-out backtest vs comps_engine.py baseline
python -m pytest tests
```

## Use from the orchestrator (Person 1)
```python
from comps_agent import CompsAgent
agent = CompsAgent("data", corpus="synthetic")      # build once
result = agent.run("EGP-000123")                    # property_id OR dict OR PropertyInput
result.model_dump()                                 # JSON-safe dict for shared state

# LangGraph node: reads state["property"], writes state["comps"]
graph.add_node("comps", agent.run_state)
```
Output keys match `agent_data_loader.synthetic_comps`: `status, comps_count, comparables,
estimated_price_per_sqm_egp, estimated_market_value_egp`, plus `value_range_low_egp / high_egp`,
`confidence_score / label`, `valuation_signal` (undervalued/fair/overvalued, withheld if confidence is low),
`price_gap_pct`, `explanation`, `warnings`.

## Method
1. Embed property (weighted numeric + one-hot features) -> vector store (NumpyStore, or ChromaDB if installed).
2. Retrieve neighbours, scope ladder: same location -> same city -> whole market. Hard filters: area +-35%, bedrooms +-1, same property type.
3. Target is excluded by id and its own price is never used.
4. Similarity-weighted median of price/sqm x target area. Range width is calibrated by leave-one-out so it holds ~80% of true prices.

## Known limits
* Prices are asking prices (synthetic or scraped), not transactions.
* Real corpus has no city column and messy Arabic/English location text, so ~3/4 of queries fall back to the whole market (low confidence, wide range).
* Embeddings are structured-feature vectors (no HuggingFace text model: not installable offline). Plug one into `embedding.py` for location text.

## Submission notes (important)
- This implementation currently uses **structured-feature vector retrieval** (numeric normalization + categorical one-hot features). It is a vector-retrieval / RAG-style pipeline, but it is **not yet semantic text retrieval** using a HuggingFace sentence-transformer model.
- The supplied real corpus contains **asking/listing prices**, not verified historic transaction prices. The output labels these prices accordingly; do not describe the estimate as being based on confirmed sale transactions.
- The real corpus has no populated city field. Location-specific retrieval is attempted when a cleaned location is available; otherwise the search broadens and the result includes a warning / lower confidence.
- The confidence range is calibrated against held-out-style leave-one-out listing predictions from the same corpus. This is an internal calibration, not proof of accuracy against completed market sales.

## Install
```bash
pip install -r requirements.txt
```
If ChromaDB is unavailable, the agent uses its NumPy exact-search backend automatically.
