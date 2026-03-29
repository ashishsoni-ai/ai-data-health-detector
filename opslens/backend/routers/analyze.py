"""
OpsLens AI — /analyze endpoint.
Orchestrates: CSV parse -> ML pre-analysis -> Groq LLM -> structured response.
API key lives in backend .env only — never sent from frontend.
"""

from __future__ import annotations

import uuid
from fastapi import APIRouter, File, HTTPException, UploadFile, status
from fastapi.responses import JSONResponse

from models.schemas import AnalysisResponse, Issue, Recommendation
from services.ml_service import load_csv, pre_analyze
from services.llm_service import call_groq
from services.session_store import save_session
from config import settings

router = APIRouter()

MAX_FILE_SIZE = 200 * 1024 * 1024   # 200 MB


@router.post("/analyze", response_model=AnalysisResponse)
async def analyze(file: UploadFile = File(...)):
    # ── Validate ──────────────────────────────────────────────────────────
    if not (file.filename or "").endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only .csv files are supported.")

    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail=f"File exceeds 200 MB limit.")

    # ── Parse CSV ──────────────────────────────────────────────────────────
    try:
        df = load_csv(content)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"CSV parse error: {exc}")

    if df.empty or len(df.columns) == 0:
        raise HTTPException(status_code=422, detail="CSV is empty or has no columns.")

    headers = df.columns.tolist()
    row_count = len(df)

    # ── ML Pre-analysis ────────────────────────────────────────────────────
    try:
        pre = await pre_analyze(df)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"ML analysis error: {exc}")

    # ── Groq LLM deep analysis ─────────────────────────────────────────────
    try:
        llm_result = await call_groq(
            api_key=settings.groq_api_key,
            filename=file.filename,
            row_count=row_count,
            headers=headers,
            pre=pre,
        )
    except ValueError as exc:
        raise HTTPException(status_code=502, detail=str(exc))

    # ── Session for exports ────────────────────────────────────────────────
    session_id = str(uuid.uuid4())
    save_session(session_id, df, pre, file.filename)

    # ── Build response ─────────────────────────────────────────────────────
    # Parse issues/recs leniently — LLM output may have extra/missing fields
    issues = []
    for raw in llm_result.get("issues", []):
        try:
            issues.append(Issue.model_validate(raw))
        except Exception:
            pass   # skip malformed issues rather than 500

    recs = []
    for raw in llm_result.get("recommendations", []):
        try:
            recs.append(Recommendation.model_validate(raw))
        except Exception:
            pass

    response = AnalysisResponse(
        filename=file.filename,
        row_count=row_count,
        col_count=len(headers),
        health_score=max(0, min(100, int(llm_result.get("health_score", 50)))),
        summary=llm_result.get("summary", ""),
        issues=issues,
        recommendations=recs,
        quick_wins=[str(w) for w in llm_result.get("quick_wins", [])],
        pre_analysis=pre,
        session_id=session_id,
    )
    return response
