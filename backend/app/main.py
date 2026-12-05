"""FastAPI entrypoint for HireTrack AI."""

from __future__ import annotations

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, File, HTTPException, UploadFile, status

from app.config import get_settings
from app.db import init_db
from app.schemas import (
    ApplicationCreate,
    ApplicationListResponse,
    ApplicationResponse,
    ApplicationUpdate,
    CareerAdviceRequest,
    CareerAdviceResponse,
    DeleteResponse,
    HealthResponse,
    MatchRequest,
    MatchResponse,
    OpportunityItem,
    OpportunityRankRequest,
    OpportunityRankResponse,
    PdfExtractResponse,
)
from app.services.advisor import generate_career_advice
from app.services.applications import (
    create_application,
    delete_application,
    list_applications,
    update_application,
)
from app.services.matcher import match_texts
from app.services.opportunities import list_demo_opportunities, rank_opportunities
from app.services.pdf_extractor import PdfValidationError, extract_text_from_pdf_bytes

logger = logging.getLogger("hiretrack")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="HireTrack AI API",
    version="0.2.0",
    description="Local-first career intelligence backend.",
    lifespan=lifespan,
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


@app.get("/applications", response_model=ApplicationListResponse)
def get_applications_endpoint() -> ApplicationListResponse:
    return list_applications()


@app.post(
    "/applications",
    response_model=ApplicationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_application_endpoint(payload: ApplicationCreate) -> ApplicationResponse:
    return create_application(payload)


@app.patch("/applications/{app_id}", response_model=ApplicationResponse)
def update_application_endpoint(
    app_id: int,
    payload: ApplicationUpdate,
) -> ApplicationResponse:
    updated = update_application(app_id, payload)
    if updated is None:
        raise HTTPException(status_code=404, detail="Application not found.")
    return updated


@app.delete("/applications/{app_id}", response_model=DeleteResponse)
def delete_application_endpoint(app_id: int) -> DeleteResponse:
    deleted = delete_application(app_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Application not found.")
    return DeleteResponse(deleted=True, id=app_id)


@app.post("/resume/extract", response_model=PdfExtractResponse)
async def extract_resume_pdf_endpoint(
    file: UploadFile = File(...),
) -> PdfExtractResponse:
    content = await file.read()
    try:
        return extract_text_from_pdf_bytes(
            content=content,
            filename=file.filename or "resume.pdf",
            content_type=file.content_type,
        )
    except PdfValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/career-advice", response_model=CareerAdviceResponse)
def career_advice_endpoint(payload: CareerAdviceRequest) -> CareerAdviceResponse:
    return generate_career_advice(payload)


@app.get("/opportunities", response_model=list[OpportunityItem])
def get_opportunities_endpoint(
    location: str | None = None,
    experience_level: str | None = None,
    search: str | None = None,
) -> list[OpportunityItem]:
    return list_demo_opportunities(
        location=location,
        experience_level=experience_level,
        search=search,
    )


@app.post("/opportunities/rank", response_model=OpportunityRankResponse)
def rank_opportunities_endpoint(
    payload: OpportunityRankRequest,
) -> OpportunityRankResponse:
    items = rank_opportunities(payload)
    return OpportunityRankResponse(
        mode=payload.mode,
        total=len(items),
        items=items,
    )
