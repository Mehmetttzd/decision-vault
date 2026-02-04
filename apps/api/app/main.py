from fastapi import FastAPI
from app.routes.health import router as health_router
from app.routes.db_health import router as db_health_router
from app.routes.decisions import router as decisions_router
from app.routes.query import router as query_router
from app.routes.outcomes import router as outcomes_router
from app.routes.drift import router as drift_router
from app.routes.similar import router as similar_router
from app.routes.audit import router as audit_router

app = FastAPI(title="DecisionVault API", version="0.1.0")

app.include_router(health_router)
app.include_router(db_health_router)
app.include_router(decisions_router)
app.include_router(query_router)
app.include_router(outcomes_router)
app.include_router(drift_router)
app.include_router(similar_router)
app.include_router(audit_router)