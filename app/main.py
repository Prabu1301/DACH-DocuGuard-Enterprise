from typing import Literal, Optional

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from app.audit import compute_metrics
from app.engine import DEPT_POLICY_FILES, DocuGuardEnterpriseEngine

app = FastAPI(
    title="DACH-DocuGuard Enterprise API (v1)",
    description=(
        "AI-assisted reference architecture for governed multi-department RAG "
        "with RBAC isolation, shadow/live pilot mode, token budgets, and audit logging."
    ),
    version="1.0.0",
)

engine = DocuGuardEnterpriseEngine()

ALLOWED_DEPARTMENTS = set(DEPT_POLICY_FILES.keys())


class QueryRequest(BaseModel):
    query: str = Field(..., min_length=3, examples=["How many vacation days do DACH employees get?"])
    mode: Literal["live", "shadow"] = Field(
        default="live",
        description="Use 'shadow' to evaluate and log silently without surfacing auto-answers.",
    )


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "service": "DACH-DocuGuard-Enterprise",
        "departments": sorted(ALLOWED_DEPARTMENTS),
    }


@app.post("/query")
def query_policy(
    body: QueryRequest,
    x_department: str = Header(..., alias="X-Department"),
    x_user_role: str = Header(default="employee", alias="X-User-Role"),
):
    dept = x_department.strip().lower()
    role = x_user_role.strip().lower()

    if dept not in ALLOWED_DEPARTMENTS:
        raise HTTPException(
            status_code=403,
            detail=f"Access denied: department '{dept}' is not authorized or does not exist.",
        )

    return engine.run_query(
        query=body.query,
        department=dept,
        user_role=role,
        mode=body.mode,
    )


@app.post("/ingest")
def reindex_policies(
    x_user_role: str = Header(default="employee", alias="X-User-Role"),
):
    if x_user_role.strip().lower() != "admin":
        raise HTTPException(
            status_code=403,
            detail="Access denied: only 'admin' role can trigger live policy re-indexing.",
        )
    counts = engine.ingest_all()
    return {
        "status": "reindexed",
        "chunks_per_department": counts,
    }


@app.get("/metrics")
def get_metrics(
    department: Optional[str] = None,
    x_user_role: str = Header(default="employee", alias="X-User-Role"),
):
    if department and department != "all" and department not in ALLOWED_DEPARTMENTS:
        raise HTTPException(status_code=400, detail=f"Unknown department: '{department}'")
    if (department is None or department == "all") and x_user_role.strip().lower() != "admin":
        raise HTTPException(
            status_code=403,
            detail="Access denied: specify a single department or use 'admin' role for global metrics.",
        )
    return compute_metrics(department=department)