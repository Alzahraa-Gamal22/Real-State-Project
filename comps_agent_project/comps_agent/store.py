"""Vector stores with one interface. NumpyStore always works; ChromaStore is used when `chromadb` is installed."""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd


class NumpyStore:
    """Exact brute-force L2 search. Fine for the ~2.5k-5k listings in this project."""

    name = "numpy"

    def __init__(self):
        self.vecs: Optional[np.ndarray] = None
        self.meta: Optional[pd.DataFrame] = None

    def add(self, ids: List[str], vecs: np.ndarray, meta: pd.DataFrame) -> None:
        self.vecs = vecs
        self.meta = meta.reset_index(drop=True)

    def query(self, vec: np.ndarray, n: int, where: Optional[Dict[str, str]] = None,
              exclude_id: Optional[str] = None) -> List[Tuple[int, float]]:
        d = np.sqrt(((self.vecs - vec[None, :]) ** 2).sum(axis=1))
        mask = np.ones(len(d), dtype=bool)
        if exclude_id is not None:
            mask &= (self.meta.property_id.to_numpy() != exclude_id)
        for k, v in (where or {}).items():
            col = self.meta[k].astype("string").str.strip().str.lower().fillna("").to_numpy(dtype=object)
            mask &= (col == str(v).strip().lower())
        idx = np.flatnonzero(mask)
        idx = idx[np.argsort(d[idx])[:n]]
        return [(int(i), float(d[i])) for i in idx]


class ChromaStore:
    """Same interface backed by ChromaDB (team spec). Only imported if chromadb exists."""

    name = "chromadb"

    def __init__(self, collection: str = "comps"):
        import chromadb  # noqa: WPS433 (optional dependency)

        self.client = chromadb.EphemeralClient()
        try:
            self.client.delete_collection(collection)
        except Exception:
            pass
        self.col = self.client.create_collection(collection, metadata={"hnsw:space": "l2"})
        self.meta: Optional[pd.DataFrame] = None

    def add(self, ids, vecs, meta):
        self.meta = meta.reset_index(drop=True)
        md = [{"location": str(r.location).lower() if pd.notna(r.location) else "",
               "city": str(r.city).lower() if pd.notna(r.city) else "",
               "row": int(i)} for i, r in enumerate(self.meta.itertuples())]
        for s in range(0, len(ids), 4000):
            self.col.add(ids=ids[s:s + 4000], embeddings=vecs[s:s + 4000].tolist(), metadatas=md[s:s + 4000])

    def query(self, vec, n, where=None, exclude_id=None):
        w = {k: str(v).lower() for k, v in (where or {}).items()}
        clauses = [{k: v} for k, v in w.items()]
        if exclude_id is not None:
            clauses.append({"row": {"$ne": int(self.meta.index[self.meta.property_id == exclude_id][0])}}) \
                if (self.meta.property_id == exclude_id).any() else None
        clauses = [c for c in clauses if c]
        flt = None if not clauses else (clauses[0] if len(clauses) == 1 else {"$and": clauses})
        r = self.col.query(query_embeddings=[vec.tolist()], n_results=n, where=flt)
        return [(int(m["row"]), float(np.sqrt(d))) for m, d in zip(r["metadatas"][0], r["distances"][0])]


def make_store(backend: str = "auto"):
    if backend in ("auto", "chroma"):
        try:
            import chromadb  # noqa: F401
            return ChromaStore()
        except ImportError:
            if backend == "chroma":
                raise
    return NumpyStore()
