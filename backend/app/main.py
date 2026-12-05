"""FastAPI entrypoint for HireTrack AI."""

from __future__ import annotations

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, File, HTTPException, UploadFile, status

from app.config import get_settings
from app.db import init_db
from app.schemas import (
    ApplicationCreate,
    ApplicationDetailResponse,
    ApplicationListResponse,
    ApplicationResponse,
    ApplicationUpdate,
    CareerAdviceRequest,
    CareerAdviceResponse,
    CopilotNotificationActionResponse,
    CopilotNotificationItem,
    CopilotScanRequest,
    CopilotScanResponse,
    DeleteResponse,
    EvaluationResponse,
    HealthResponse,
    InterviewPrepRequest,
    InterviewPrepResponse,
    MatchRequest,
    MatchResponse,
    MissionActionResolutionResponse,
    MissionCreateRequest,
    MissionResponse,
    OpportunityItem,
    OpportunityRankRequest,
    OpportunityRankResponse,
    PdfExtractResponse,
    QualificationProfileRequest,
    QualificationProfileResponse,
)
from app.services.advisor import generate_career_advice
from app.services.applications import (
    create_application,
    delete_application,
    list_applications,
    update_application,
)
from app.services.copilot import (
    generate_interview_prep,
    get_application_detail,
    get_qualification_profile,
    list_copilot_notifications,
    resolve_copilot_notification,
    run_copilot_scan,
    save_qualification_profile,
)
from app.services.evaluation import run_evaluation
from app.services.matcher import match_texts
from app.services.missions import get_mission, resolve_mission_action, run_mission
from app.services.opportunities import list_demo_opportunities, rank_opportunities
from app.services.pdf_extractor import PdfValidationError, extract_text_from_pdf_bytes

logger = logging.getLogger("hiretrack")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="HireTrack AI API",
    version="0.3.0",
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


@app.get("/applications/{app_id}/detail", response_model=ApplicationDetailResponse)
def get_application_detail_endpoint(app_id: int) -> ApplicationDetailResponse:
    detail = get_application_detail(app_id)
    if detail is None:
        raise HTTPException(status_code=404, detail="Application not found.")
    return detail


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


@app.post("/missions", response_model=MissionResponse)
def create_mission_endpoint(payload: MissionCreateRequest) -> MissionResponse:
    return run_mission(payload)


@app.get("/missions/{mission_id}", response_model=MissionResponse)
def get_mission_endpoint(mission_id: str) -> MissionResponse:
    mission = get_mission(mission_id)
    if mission is None:
        raise HTTPException(status_code=404, detail="Mission not found.")
    return mission


@app.post(
    "/missions/{mission_id}/actions/{action_id}/approve",
    response_model=MissionActionResolutionResponse,
)
def approve_mission_action_endpoint(
    mission_id: str,
    action_id: str,
) -> MissionActionResolutionResponse:
    try:
        result = resolve_mission_action(mission_id, action_id, decision="approve")
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if result is None:
        raise HTTPException(status_code=404, detail="Mission action not found.")
    return result


@app.post(
    "/missions/{mission_id}/actions/{action_id}/reject",
    response_model=MissionActionResolutionResponse,
)
def reject_mission_action_endpoint(
    mission_id: str,
    action_id: str,
) -> MissionActionResolutionResponse:
    try:
        result = resolve_mission_action(mission_id, action_id, decision="reject")
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if result is None:
        raise HTTPException(status_code=404, detail="Mission action not found.")
    return result


@app.get("/evaluation/results", response_model=EvaluationResponse)
def get_evaluation_results_endpoint() -> EvaluationResponse:
    return run_evaluation()


@app.get("/copilot/profile", response_model=QualificationProfileResponse | None)
def get_copilot_profile_endpoint() -> QualificationProfileResponse | None:
    return get_qualification_profile()


@app.put("/copilot/profile", response_model=QualificationProfileResponse)
def save_copilot_profile_endpoint(
    payload: QualificationProfileRequest,
) -> QualificationProfileResponse:
    return save_qualification_profile(payload)


@app.get("/copilot/notifications", response_model=list[CopilotNotificationItem])
def get_copilot_notifications_endpoint() -> list[CopilotNotificationItem]:
    return list_copilot_notifications()


@app.post("/copilot/scan", response_model=CopilotScanResponse)
def run_copilot_scan_endpoint(payload: CopilotScanRequest) -> CopilotScanResponse:
    try:
        return run_copilot_scan(payload)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post(
    "/copilot/notifications/{notification_id}/apply",
    response_model=CopilotNotificationActionResponse,
)
def apply_copilot_notification_endpoint(
    notification_id: int,
) -> CopilotNotificationActionResponse:
    try:
        result = resolve_copilot_notification(notification_id, decision="apply")
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if result is None:
        raise HTTPException(status_code=404, detail="Notification not found.")
    return result


@app.post(
    "/copilot/notifications/{notification_id}/dismiss",
    response_model=CopilotNotificationActionResponse,
)
def dismiss_copilot_notification_endpoint(
    notification_id: int,
) -> CopilotNotificationActionResponse:
    try:
        result = resolve_copilot_notification(notification_id, decision="dismiss")
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if result is None:
        raise HTTPException(status_code=404, detail="Notification not found.")
    return result


@app.post("/interview-prep", response_model=InterviewPrepResponse)
def interview_prep_endpoint(payload: InterviewPrepRequest) -> InterviewPrepResponse:
    return generate_interview_prep(payload)
