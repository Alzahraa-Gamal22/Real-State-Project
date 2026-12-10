"""Database persistence layer (SQLite via SQLAlchemy) for analysis history."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import Column, DateTime, Float, Integer, String, Text, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from backend.app.core.config import settings

connect_args = {"check_same_thread": False} if settings.DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(settings.DATABASE_URL, connect_args=connect_args, future=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)
Base = declarative_base()


class AnalysisRecord(Base):
    __tablename__ = "analyses"

    id = Column(Integer, primary_key=True, autoincrement=True)
    analysis_id = Column(String(64), unique=True, index=True, nullable=False)
    listing_id = Column(String(64), index=True, nullable=False)
    city = Column(String(128), nullable=True)
    location = Column(String(256), nullable=False)
    property_type = Column(String(64), nullable=False)
    area_sqm = Column(Float, nullable=False)
    asking_price_egp = Column(Float, nullable=False)
    decision = Column(String(16), index=True, nullable=False)
    decision_score = Column(Float, nullable=False)
    confidence_score = Column(Float, nullable=False)
    risk_level = Column(String(32), nullable=False)
    estimated_fair_value_egp = Column(Float, nullable=True)
    net_rental_yield_pct = Column(Float, nullable=True)
    roi_pct = Column(Float, nullable=True)
    payload_json = Column(Text, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)


def init_db() -> None:
    Base.metadata.create_all(bind=engine)


def save_analysis(payload: Dict[str, Any]) -> str:
    init_db()
    analysis_id = payload["analysis_id"]
    prop = payload.get("property_summary", {})
    verdict = payload.get("investment_verdict", {})
    evidence = payload.get("analytical_evidence", {})
    comps = evidence.get("comparables_valuation") or {}
    fin = evidence.get("financial_returns") or {}

    record = AnalysisRecord(
        analysis_id=analysis_id,
        listing_id=str(payload.get("listing_id", "UNKNOWN")),
        city=prop.get("city"),
        location=str(prop.get("location") or "Unspecified"),
        property_type=str(prop.get("property_type") or "Apartment"),
        area_sqm=float(prop.get("area_sqm") or 0.0),
        asking_price_egp=float(prop.get("asking_price_egp") or 0.0),
        decision=str(verdict.get("decision") or "HOLD"),
        decision_score=float(verdict.get("decision_score_0_100") or 0.0),
        confidence_score=float(verdict.get("confidence_score") or 0.0),
        risk_level=str(verdict.get("risk_level") or "Medium"),
        estimated_fair_value_egp=comps.get("estimated_fair_market_value_egp"),
        net_rental_yield_pct=fin.get("net_rental_yield_pct"),
        roi_pct=fin.get("cash_on_cash_roi_pct"),
        payload_json=json.dumps(payload, ensure_ascii=False),
    )

    with SessionLocal() as db:
        db.add(record)
        db.commit()
    return analysis_id


def get_analysis_by_id(analysis_id: str) -> Optional[Dict[str, Any]]:
    init_db()
    with SessionLocal() as db:
        row = db.query(AnalysisRecord).filter(AnalysisRecord.analysis_id == analysis_id).first()
        if not row:
            return None
        return json.loads(row.payload_json)


def list_recent_analyses(limit: int = 25) -> List[Dict[str, Any]]:
    init_db()
    with SessionLocal() as db:
        rows = db.query(AnalysisRecord).order_by(AnalysisRecord.created_at.desc()).limit(limit).all()
        return [
            {
                "analysis_id": r.analysis_id,
                "listing_id": r.listing_id,
                "city": r.city,
                "location": r.location,
                "property_type": r.property_type,
                "area_sqm": r.area_sqm,
                "asking_price_egp": r.asking_price_egp,
                "decision": r.decision,
                "decision_score": r.decision_score,
                "confidence_score": r.confidence_score,
                "risk_level": r.risk_level,
                "estimated_fair_value_egp": r.estimated_fair_value_egp,
                "net_rental_yield_pct": r.net_rental_yield_pct,
                "roi_pct": r.roi_pct,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ]


def get_analysis_stats() -> Dict[str, Any]:
    init_db()
    with SessionLocal() as db:
        rows = db.query(AnalysisRecord).all()
        total = len(rows)
        decision_counts = {"BUY": 0, "HOLD": 0, "SELL": 0}
        risk_counts = {"Low": 0, "Medium": 0, "High": 0, "Critical": 0}
        for r in rows:
            decision_counts[r.decision] = decision_counts.get(r.decision, 0) + 1
            risk_counts[r.risk_level] = risk_counts.get(r.risk_level, 0) + 1
        return {
            "total_analyses_run": total,
            "decision_distribution": decision_counts,
            "risk_distribution": risk_counts,
        }
