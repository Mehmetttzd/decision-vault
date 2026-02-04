from __future__ import annotations

from fastapi import APIRouter, Query

from app.db.session import SessionLocal
from app.services.drift import compute_drift

router = APIRouter(prefix="/drift", tags=["drift"])


@router.get("/summary")
def drift_summary(
    domain: str = Query(..., min_length=2, max_length=50),
    limit_tags: int = 10,
):
    with SessionLocal() as db:
        return compute_drift(
            db,
            domain=domain,
            limit_tags=min(max(limit_tags, 1), 25),
        )


@router.get("/tags")
def drift_tags(
    domain: str = Query(..., min_length=2, max_length=50),
    limit_tags: int = 10,
):
    with SessionLocal() as db:
        drift = compute_drift(db, domain=domain, limit_tags=min(max(limit_tags, 1), 25))
        rows = []
        for item in drift["timeline"]:
            for t in (item.get("top_tags") or []):
                rows.append(
                    {
                        "period": item["period"],
                        "Tag": t.get("Tag"),
                        "Count": t.get("Count"),
                    }
                )
        return {"domain": drift["domain"], "period": drift["period"], "rows": rows}


@router.get("/outcomes")
def drift_outcomes(domain: str = Query(..., min_length=2, max_length=50)):
    with SessionLocal() as db:
        drift = compute_drift(db, domain=domain)
        rows = []
        for item in drift["timeline"]:
            rows.append(
                {
                    "period": item["period"],
                    "outcome_success_rate": item.get("outcome_success_rate"),
                    "outcomes_count": item.get("outcomes_count"),
                }
            )
        return {"domain": drift["domain"], "period": drift["period"], "rows": rows}


@router.get("/risk")
def drift_risk(domain: str = Query(..., min_length=2, max_length=50)):
    with SessionLocal() as db:
        drift = compute_drift(db, domain=domain)
        rows = []
        for item in drift["timeline"]:
            r = item.get("risk_distribution") or {}
            rows.append(
                {
                    "period": item["period"],
                    "low": r.get("low", 0),
                    "medium": r.get("medium", 0),
                    "high": r.get("high", 0),
                }
            )
        return {"domain": drift["domain"], "period": drift["period"], "rows": rows}
