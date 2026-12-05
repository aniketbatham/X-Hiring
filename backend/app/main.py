"""FastAPI entrypoint for HireTrack AI."""

from __future__ import annotations

from contextlib import asynccontextmanager
import logging
from pathlib import Path

from fastapi import Depends, FastAPI, File, Header, HTTPException, UploadFile, status
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.db import init_db
from app.schemas import (
    ApplicationCreate,
    ApplicationDetailResponse,
    ApplicationListResponse,
    ApplicationResponse,
    ApplicationUpdate,
    AuthLoginRequest,
    AuthRegisterRequest,
    AuthResponse,
    CareerAdviceRequest,
    CareerAdviceResponse,
    ChatRequest,
    ChatResponse,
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
    ProfileUpdateRequest,
    QualificationProfileRequest,
    QualificationProfileResponse,
    UserProfileResponse,
)
from app.services.advisor import generate_career_advice
from app.services.chatbot import generate_chat_reply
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
from app.services.profiles import (
    AuthError,
    authenticate_user,
    get_or_create_demo_user,
    get_or_rehydrate_user_profile,
    get_user_profile,
    register_user,
    update_user_profile,
    verify_access_token,
    verify_access_token_claims,
)

logger = logging.getLogger("hiretrack")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="X Hiring API",
    version="0.3.0",
    description="Local-first career intelligence backend.",
    lifespan=lifespan,
)


class _ApiPrefixStripMiddleware:
    """Strip '/api' prefix when UI and API are served together on one port."""

    def __init__(self, asgi_app) -> None:
        self.asgi_app = asgi_app

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] in {"http", "websocket"}:
            path = scope.get("path", "")
            if path == "/api" or path.startswith("/api/"):
                stripped = path[4:] or "/"
                scope = dict(scope)
                scope["path"] = stripped
                raw_path = scope.get("raw_path")
                if isinstance(raw_path, (bytes, bytearray)) and raw_path.startswith(b"/api"):
                    scope["raw_path"] = raw_path[4:] or b"/"
        await self.asgi_app(scope, receive, send)


app.add_middleware(_ApiPrefixStripMiddleware)

FRONTEND_DIST_DIR = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if (FRONTEND_DIST_DIR / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIST_DIR / "assets")), name="frontend-assets")


def _extract_bearer_token(authorization: str | None) -> str | None:
    if not authorization:
        return None
    parts = authorization.strip().split(" ", 1)
    if len(parts) == 2 and parts[0].lower() == "bearer" and parts[1].strip():
        return parts[1].strip()
    return None


def get_optional_user_id(authorization: str | None = Header(default=None)) -> int:
    token = _extract_bearer_token(authorization)
    if not token:
        return 1
    try:
        claims = verify_access_token_claims(token)
        email = str(claims.get("email", ""))
        uid = int(claims["user_id"])
        if email:
            profile = get_or_rehydrate_user_profile(
                user_id=uid,
                email=email,
                full_name=str(claims.get("name", "")),
            )
            if profile is not None:
                return profile.id
        return uid
    except AuthError:
        return 1


def require_user_claims(authorization: str | None = Header(default=None)) -> dict[str, object]:
    token = _extract_bearer_token(authorization)
    if not token:
        raise HTTPException(status_code=401, detail="Authentication required.")
    try:
        return verify_access_token_claims(token)
    except AuthError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc


def require_user_id(authorization: str | None = Header(default=None)) -> int:
    return int(require_user_claims(authorization)["user_id"])


@app.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        status="ok",
        service=settings.service_name,
        ai_enabled=settings.ai_enabled,
    )


@app.post("/auth/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register_endpoint(payload: AuthRegisterRequest) -> AuthResponse:
    try:
        return register_user(payload)
    except AuthError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.post("/auth/login", response_model=AuthResponse)
def login_endpoint(payload: AuthLoginRequest) -> AuthResponse:
    try:
        return authenticate_user(payload)
    except AuthError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc


@app.post("/auth/demo", response_model=AuthResponse)
def demo_login_endpoint() -> AuthResponse:
    return get_or_create_demo_user()


@app.get("/profile", response_model=UserProfileResponse)
def get_profile_endpoint(
    claims: dict[str, object] = Depends(require_user_claims),
) -> UserProfileResponse:
    profile = get_or_rehydrate_user_profile(
        user_id=int(claims["user_id"]),
        email=str(claims.get("email", "")),
        full_name=str(claims.get("name", "")),
    )
    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not found.")
    return profile


@app.put("/profile", response_model=UserProfileResponse)
def update_profile_endpoint(
    payload: ProfileUpdateRequest,
    claims: dict[str, object] = Depends(require_user_claims),
) -> UserProfileResponse:
    updated = update_user_profile(
        int(claims["user_id"]),
        payload,
        fallback_email=str(claims.get("email", "")),
    )
    if updated is None:
        raise HTTPException(status_code=404, detail="Profile not found.")
    return updated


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
def get_applications_endpoint(
    user_id: int = Depends(get_optional_user_id),
) -> ApplicationListResponse:
    return list_applications(user_id=user_id)


@app.post(
    "/applications",
    response_model=ApplicationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_application_endpoint(
    payload: ApplicationCreate,
    user_id: int = Depends(get_optional_user_id),
) -> ApplicationResponse:
    return create_application(payload, user_id=user_id)


@app.patch("/applications/{app_id}", response_model=ApplicationResponse)
def update_application_endpoint(
    app_id: int,
    payload: ApplicationUpdate,
    user_id: int = Depends(get_optional_user_id),
) -> ApplicationResponse:
    updated = update_application(app_id, payload, user_id=user_id)
    if updated is None:
        raise HTTPException(status_code=404, detail="Application not found.")
    return updated


@app.delete("/applications/{app_id}", response_model=DeleteResponse)
def delete_application_endpoint(
    app_id: int,
    user_id: int = Depends(get_optional_user_id),
) -> DeleteResponse:
    deleted = delete_application(app_id, user_id=user_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Application not found.")
    return DeleteResponse(deleted=True, id=app_id)


@app.get("/applications/{app_id}/detail", response_model=ApplicationDetailResponse)
def get_application_detail_endpoint(
    app_id: int,
    user_id: int = Depends(get_optional_user_id),
) -> ApplicationDetailResponse:
    detail = get_application_detail(app_id, user_id=user_id)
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
def create_mission_endpoint(
    payload: MissionCreateRequest,
    user_id: int = Depends(get_optional_user_id),
) -> MissionResponse:
    return run_mission(payload, user_id=user_id)


@app.get("/missions/{mission_id}", response_model=MissionResponse)
def get_mission_endpoint(
    mission_id: str,
    user_id: int = Depends(get_optional_user_id),
) -> MissionResponse:
    mission = get_mission(mission_id, user_id=user_id)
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
    user_id: int = Depends(get_optional_user_id),
) -> MissionActionResolutionResponse:
    try:
        result = resolve_mission_action(mission_id, action_id, decision="approve", user_id=user_id)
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
    user_id: int = Depends(get_optional_user_id),
) -> MissionActionResolutionResponse:
    try:
        result = resolve_mission_action(mission_id, action_id, decision="reject", user_id=user_id)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if result is None:
        raise HTTPException(status_code=404, detail="Mission action not found.")
    return result


@app.get("/evaluation/results", response_model=EvaluationResponse)
def get_evaluation_results_endpoint() -> EvaluationResponse:
    return run_evaluation()


@app.get("/copilot/profile", response_model=QualificationProfileResponse | None)
def get_copilot_profile_endpoint(
    user_id: int = Depends(get_optional_user_id),
) -> QualificationProfileResponse | None:
    return get_qualification_profile(user_id=user_id)


@app.put("/copilot/profile", response_model=QualificationProfileResponse)
def save_copilot_profile_endpoint(
    payload: QualificationProfileRequest,
    user_id: int = Depends(get_optional_user_id),
) -> QualificationProfileResponse:
    return save_qualification_profile(payload, user_id=user_id)


@app.get("/copilot/notifications", response_model=list[CopilotNotificationItem])
def get_copilot_notifications_endpoint(
    user_id: int = Depends(get_optional_user_id),
) -> list[CopilotNotificationItem]:
    return list_copilot_notifications(user_id=user_id)


@app.post("/copilot/scan", response_model=CopilotScanResponse)
def run_copilot_scan_endpoint(
    payload: CopilotScanRequest,
    user_id: int = Depends(get_optional_user_id),
) -> CopilotScanResponse:
    try:
        return run_copilot_scan(payload, user_id=user_id)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post(
    "/copilot/notifications/{notification_id}/apply",
    response_model=CopilotNotificationActionResponse,
)
def apply_copilot_notification_endpoint(
    notification_id: int,
    user_id: int = Depends(get_optional_user_id),
) -> CopilotNotificationActionResponse:
    try:
        result = resolve_copilot_notification(notification_id, decision="apply", user_id=user_id)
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
    user_id: int = Depends(get_optional_user_id),
) -> CopilotNotificationActionResponse:
    try:
        result = resolve_copilot_notification(notification_id, decision="dismiss", user_id=user_id)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if result is None:
        raise HTTPException(status_code=404, detail="Notification not found.")
    return result


@app.post("/interview-prep", response_model=InterviewPrepResponse)
def interview_prep_endpoint(payload: InterviewPrepRequest) -> InterviewPrepResponse:
    return generate_interview_prep(payload)


@app.post("/chat", response_model=ChatResponse)
def chat_endpoint(
    payload: ChatRequest,
    user_id: int = Depends(get_optional_user_id),
) -> ChatResponse:
    profile = get_user_profile(user_id)
    return generate_chat_reply(payload, user_profile=profile)


def _dist_file_response(relative_path: str, media_type: str | None = None):
    target = FRONTEND_DIST_DIR / relative_path
    if target.is_file():
        return FileResponse(target, media_type=media_type)
    return None


@app.get("/", include_in_schema=False)
def serve_frontend_root():
    resp = _dist_file_response("index.html", media_type="text/html")
    if resp is not None:
        return resp
    return JSONResponse(
        {
            "status": "ok",
            "service": "hiretrack-ai",
            "message": "X Hiring API is running. Build frontend with 'npm run build' to serve the app on /.",
        }
    )


@app.get("/manifest.webmanifest", include_in_schema=False)
def serve_manifest():
    resp = _dist_file_response("manifest.webmanifest", media_type="application/manifest+json")
    if resp is None:
        raise HTTPException(status_code=404, detail="Manifest not found.")
    return resp


@app.get("/sw.js", include_in_schema=False)
def serve_service_worker():
    resp = _dist_file_response("sw.js", media_type="application/javascript")
    if resp is None:
        raise HTTPException(status_code=404, detail="Service worker not found.")
    return resp


@app.get("/icon.svg", include_in_schema=False)
def serve_icon_svg():
    resp = _dist_file_response("icon.svg", media_type="image/svg+xml")
    if resp is None:
        raise HTTPException(status_code=404, detail="Icon not found.")
    return resp


@app.get("/icon-192.png", include_in_schema=False)
def serve_icon_192():
    resp = _dist_file_response("icon-192.png", media_type="image/png")
    if resp is None:
        raise HTTPException(status_code=404, detail="Icon not found.")
    return resp


@app.get("/icon-512.png", include_in_schema=False)
def serve_icon_512():
    resp = _dist_file_response("icon-512.png", media_type="image/png")
    if resp is None:
        raise HTTPException(status_code=404, detail="Icon not found.")
    return resp
