"""FastAPI entrypoint for HireTrack AI."""

from __future__ import annotations

import logging

from fastapi import FastAPI, HTTPException

from app.config import get_settings
from app.schemas import HealthResponse, MatchRequest, MatchResponse
from app.services.matcher import match_texts

logger = logging.getLogger("hiretrack")

app = FastAPI(
    title="HireTrack AI API",
    version="0.1.0",
    description="Local-first career intelligence backend.",
)


@app.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        status="ok",
        service=settings.service_name,
        ai_enabled=settings.ai_enabled,
    )


@app.post("/match", response_model=MatchResponse)
def match_resume_to_job(payload: MatchRequest) -> MatchResponse:
    try:
        return match_texts(
            resume_text=payload.resume_text,
            job_description=payload.job_description,
            weights=payload.weights,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
