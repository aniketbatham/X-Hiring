"""Pydantic request and response schemas for HireTrack AI."""

from __future__ import annotations

import math
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class HealthResponse(BaseModel):
    status: Literal["ok"]
    service: str
    ai_enabled: bool


class MatchRequest(BaseModel):
    resume_text: str = Field(..., min_length=1, max_length=30000)
    job_description: str = Field(..., min_length=1, max_length=30000)
    weights: dict[str, float] | None = None

    @field_validator("resume_text", "job_description")
    @classmethod
    def _non_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Text input must not be blank.")
        return stripped

    @field_validator("weights")
    @classmethod
    def _valid_weights(cls, value: dict[str, float] | None) -> dict[str, float] | None:
        if value is None:
            return None
        cleaned: dict[str, float] = {}
        for key, weight in value.items():
            norm_key = key.strip().lower()
            if not norm_key:
                raise ValueError("Weight skill key must not be blank.")
            if not math.isfinite(weight) or weight <= 0:
                raise ValueError(f"Weight for '{key}' must be a positive finite number.")
            cleaned[norm_key] = float(weight)
        return cleaned


class SkillContribution(BaseModel):
    skill: str
    matched: bool
    weight: float
    contribution: float


class MatchResponse(BaseModel):
    score: float | None
    status: Literal["matched", "insufficient_information"]
    mode: Literal["standard", "weighted"]
    matched_skills: list[str]
    missing_skills: list[str]
    required_skills: list[str]
    candidate_skills: list[str]
    contributions: list[SkillContribution]
    explanation: str


ApplicationStatus = Literal["Saved", "Applied", "Interviewing", "Offer", "Rejected"]


class ApplicationCreate(BaseModel):
    company: str = Field(..., min_length=1, max_length=160)
    role: str = Field(..., min_length=1, max_length=160)
    status: ApplicationStatus = "Saved"
    match_score: float | None = Field(default=None, ge=0.0, le=100.0)
    notes: str = Field(default="", max_length=2000)

    @field_validator("company", "role")
    @classmethod
    def _strip_required_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field must not be blank.")
        return cleaned

    @field_validator("notes")
    @classmethod
    def _strip_notes(cls, value: str) -> str:
        return value.strip()


class ApplicationUpdate(BaseModel):
    company: str | None = Field(default=None, min_length=1, max_length=160)
    role: str | None = Field(default=None, min_length=1, max_length=160)
    status: ApplicationStatus | None = None
    match_score: float | None = Field(default=None, ge=0.0, le=100.0)
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("company", "role")
    @classmethod
    def _strip_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field must not be blank.")
        return cleaned

    @field_validator("notes")
    @classmethod
    def _strip_optional_notes(cls, value: str | None) -> str | None:
        return value.strip() if value is not None else None


class ApplicationResponse(BaseModel):
    id: int
    company: str
    role: str
    status: ApplicationStatus
    match_score: float | None
    notes: str
    created_at: str
    updated_at: str


class ApplicationAnalytics(BaseModel):
    total: int
    by_status: dict[str, int]


class ApplicationListResponse(BaseModel):
    items: list[ApplicationResponse]
    analytics: ApplicationAnalytics


class DeleteResponse(BaseModel):
    deleted: bool
    id: int


class PdfExtractResponse(BaseModel):
    filename: str
    page_count: int
    char_count: int
    extracted_text: str


class RoadmapStep(BaseModel):
    phase: str
    focus: str
    actions: list[str]


class CareerAdviceRequest(BaseModel):
    objective: str = Field(..., min_length=1, max_length=600)
    score: float | None = Field(default=None, ge=0.0, le=100.0)
    matched_skills: list[str] = Field(default_factory=list, max_length=60)
    missing_skills: list[str] = Field(default_factory=list, max_length=60)
    candidate_context: str = Field(default="", max_length=600)

    @field_validator("objective")
    @classmethod
    def _clean_objective(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Objective must not be blank.")
        return cleaned


class CareerAdviceResponse(BaseModel):
    mode: Literal["gemini", "offline_fallback"]
    model: str | None
    summary: str
    recommendations: list[str]
    priorities: list[str]
    roadmap: list[RoadmapStep]
    disclaimer: str


class OpportunityItem(BaseModel):
    id: str
    is_demo: Literal[True] = True
    company: str
    role: str
    requirements: list[str]
    weights: dict[str, float]
    experience_level: str
    location: str
    description: str
    company_overview: str = ""
    hiring_focus: str = ""


class OpportunityRankRequest(BaseModel):
    resume_text: str = Field(..., min_length=1, max_length=30000)
    mode: Literal["standard", "weighted"] = "weighted"
    custom_weights: dict[str, float] | None = None
    location: str | None = None
    experience_level: str | None = None
    search: str | None = None
    min_score: float | None = Field(default=None, ge=0.0, le=100.0)

    @field_validator("resume_text")
    @classmethod
    def _clean_resume(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Resume text must not be blank.")
        return stripped

    @field_validator("custom_weights")
    @classmethod
    def _valid_custom_weights(cls, value: dict[str, float] | None) -> dict[str, float] | None:
        if value is None:
            return None
        cleaned: dict[str, float] = {}
        for key, weight in value.items():
            norm_key = key.strip().lower()
            if not norm_key:
                raise ValueError("Weight skill key must not be blank.")
            if not math.isfinite(weight) or weight <= 0:
                raise ValueError(f"Weight for '{key}' must be a positive finite number.")
            cleaned[norm_key] = float(weight)
        return cleaned


class RankedOpportunity(BaseModel):
    opportunity: OpportunityItem
    match: MatchResponse


class OpportunityRankResponse(BaseModel):
    mode: Literal["standard", "weighted"]
    total: int
    items: list[RankedOpportunity]


AgentRole = Literal[
    "Orchestrator",
    "Profile Analyst",
    "Opportunity Scout",
    "Skill Strategist",
    "Critic",
]
ActionStatus = Literal["pending", "approved", "rejected"]


class MissionPreferences(BaseModel):
    location: str | None = None
    experience_level: str | None = None
    mode: Literal["standard", "weighted"] = "weighted"


class MissionCreateRequest(BaseModel):
    profile_text: str = Field(..., min_length=1, max_length=30000)
    objective: str = Field(..., min_length=1, max_length=600)
    preferences: MissionPreferences = Field(default_factory=MissionPreferences)

    @field_validator("profile_text", "objective")
    @classmethod
    def _clean_text(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Input must not be blank.")
        return stripped


class MissionProfileSummary(BaseModel):
    recognized_skills: list[str]
    skill_count: int


class MissionActivityEvent(BaseModel):
    step: int
    role: AgentRole
    tool_name: str
    status: Literal["ok", "denied", "error", "skipped"]
    summary: str
    duration_ms: float


class PendingMissionAction(BaseModel):
    action_id: str
    mission_id: str
    tool_name: Literal["save_application"]
    company: str
    role: str
    match_score: float | None
    notes: str
    status: ActionStatus
    application_id: int | None = None


class MissionLimits(BaseModel):
    max_model_calls: int
    used_model_calls: int
    max_tool_calls: int
    used_tool_calls: int
    per_tool_cap: int
    per_call_timeout_seconds: float
    overall_deadline_seconds: float
    elapsed_seconds: float


class MissionResponse(BaseModel):
    mission_id: str
    objective: str
    execution_mode: Literal["gemini_assisted", "offline_deterministic"]
    model: str | None
    profile: MissionProfileSummary
    ranked_opportunities: list[RankedOpportunity]
    skill_gaps: list[str]
    roadmap: list[RoadmapStep]
    critic_findings: list[str]
    activity: list[MissionActivityEvent]
    pending_actions: list[PendingMissionAction]
    limits: MissionLimits


class MissionActionResolutionResponse(BaseModel):
    action: PendingMissionAction
    already_processed: bool
    application: ApplicationResponse | None = None


EvidenceLabel = Literal[
    "practical_experience",
    "mention_only",
    "negated",
    "ambiguous",
]


class SkillEvidenceItem(BaseModel):
    skill: str
    label: EvidenceLabel
    excerpt: str
    supported: bool


class EvaluationMethodMetrics(BaseModel):
    method: Literal["keyword_baseline", "context_aware"]
    tp: int
    fp: int
    fn: int
    precision: float
    recall: float
    f1: float


class EvaluationExampleResult(BaseModel):
    example_id: str
    split: Literal["development", "held_out"]
    category: str
    text: str
    expected_skills: list[str]
    baseline_predicted: list[str]
    context_predicted: list[str]
    baseline_fp: list[str]
    baseline_fn: list[str]
    context_fp: list[str]
    context_fn: list[str]
    evidence: list[SkillEvidenceItem]
    context_is_exact_match: bool


class EvaluationSplitSummary(BaseModel):
    split: Literal["overall", "development", "held_out"]
    example_count: int
    baseline: EvaluationMethodMetrics
    context_aware: EvaluationMethodMetrics


class EvaluationResponse(BaseModel):
    dataset_version: str
    total_examples: int
    development_count: int
    held_out_count: int
    splits: list[EvaluationSplitSummary]
    examples: list[EvaluationExampleResult]
    failure_cases: list[EvaluationExampleResult]
    limitations: list[str]
    proficiency_note: str


AutomationMode = Literal["full_autopilot", "review_first"]


class QualificationProfileRequest(BaseModel):
    full_name: str = Field(..., min_length=1, max_length=120)
    degree: str = Field(..., min_length=1, max_length=160)
    graduation_year: str = Field(..., min_length=2, max_length=20)
    skills_input: str = Field(..., min_length=1, max_length=10000)
    projects_summary: str = Field(default="", max_length=2000)
    target_roles: str = Field(default="", max_length=300)
    preferred_location: str = Field(default="All", max_length=80)
    preferred_experience_level: str = Field(default="All", max_length=60)
    priority_companies: str = Field(default="", max_length=300)
    min_match_score: float = Field(default=50.0, ge=0.0, le=100.0)
    automation_mode: AutomationMode = "review_first"

    @field_validator("full_name", "degree", "graduation_year", "skills_input")
    @classmethod
    def _clean_required(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field must not be blank.")
        return cleaned


class QualificationProfileResponse(BaseModel):
    full_name: str
    degree: str
    graduation_year: str
    recognized_skills: list[str]
    projects_summary: str
    target_roles: str
    preferred_location: str
    preferred_experience_level: str = "All"
    priority_companies: str = ""
    min_match_score: float
    automation_mode: AutomationMode
    updated_at: str


class SimulatedOpportunityInput(BaseModel):
    company: str = Field(..., min_length=1, max_length=160)
    role: str = Field(..., min_length=1, max_length=160)
    location: str = Field(default="Remote", max_length=80)
    experience_level: str = Field(default="Intern", max_length=80)
    description: str = Field(..., min_length=1, max_length=2000)


class CopilotScanRequest(BaseModel):
    simulated_opportunity: SimulatedOpportunityInput | None = None


CopilotNotificationStatus = Literal["unread_pending", "applied", "dismissed"]


class CopilotNotificationItem(BaseModel):
    id: int
    opportunity_id: str
    company: str
    role: str
    match_score: float
    matched_skills: list[str]
    missing_skills: list[str]
    tailored_resume_md: str
    message: str
    status: CopilotNotificationStatus
    is_priority_company: bool = False
    application_id: int | None
    created_at: str
    updated_at: str


class CopilotScanResponse(BaseModel):
    new_notifications: int
    auto_applied_count: int
    unread_count: int
    notifications: list[CopilotNotificationItem]
    mode: Literal["gemini", "offline_fallback"]


class CopilotNotificationActionResponse(BaseModel):
    notification: CopilotNotificationItem
    already_processed: bool
    application: ApplicationResponse | None = None


class InterviewPrepRequest(BaseModel):
    company: str = Field(..., min_length=1, max_length=160)
    role: str = Field(..., min_length=1, max_length=160)
    matched_skills: list[str] = Field(default_factory=list, max_length=40)
    missing_skills: list[str] = Field(default_factory=list, max_length=40)
    projects_summary: str = Field(default="", max_length=1500)

    @field_validator("company", "role")
    @classmethod
    def _clean_company_role(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Company and role must not be blank.")
        return cleaned


class TechnicalQuestionItem(BaseModel):
    topic: str
    question: str
    why_asked: str
    key_points: list[str]


class KnowledgeBoosterItem(BaseModel):
    concept: str
    summary: str
    quick_example: str


class CommunicationTipItem(BaseModel):
    title: str
    tip: str
    sample_phrase: str


class InterviewPrepResponse(BaseModel):
    company: str
    role: str
    company_overview: str = ""
    hiring_focus: str = ""
    mode: Literal["gemini", "offline_fallback"]
    model: str | None
    technical_questions: list[TechnicalQuestionItem]
    knowledge_boosters: list[KnowledgeBoosterItem]
    communication_tips: list[CommunicationTipItem]
    confidence_checklist: list[str]
    disclaimer: str


class AuthRegisterRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=160)
    password: str = Field(..., min_length=6, max_length=128)
    full_name: str = Field(..., min_length=1, max_length=120)
    headline: str = Field(default="", max_length=160)
    degree: str = Field(default="", max_length=160)
    graduation_year: str = Field(default="", max_length=20)
    location: str = Field(default="All", max_length=80)
    skills: list[str] = Field(default_factory=list, max_length=60)
    target_roles: str = Field(default="", max_length=300)

    @field_validator("email", "full_name")
    @classmethod
    def _clean_auth_required(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field must not be blank.")
        return cleaned

    @field_validator("email")
    @classmethod
    def _validate_email_basic(cls, value: str) -> str:
        lowered = value.strip().lower()
        if "@" not in lowered or "." not in lowered.split("@", 1)[-1]:
            raise ValueError("Please enter a valid email address.")
        return lowered


class AuthLoginRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=160)
    password: str = Field(..., min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def _clean_login_email(cls, value: str) -> str:
        return value.strip().lower()


class ProfileStats(BaseModel):
    applications_count: int = 0
    interviewing_count: int = 0
    offers_count: int = 0
    missions_count: int = 0
    unread_notifications: int = 0


class UserProfileResponse(BaseModel):
    id: int
    email: str
    full_name: str
    headline: str
    degree: str
    graduation_year: str
    location: str
    bio: str
    skills: list[str]
    target_roles: str
    projects_summary: str
    min_match_score: float
    automation_mode: AutomationMode
    portfolio_url: str
    github_url: str
    linkedin_url: str
    avatar_color: str
    created_at: str
    updated_at: str
    stats: ProfileStats = Field(default_factory=ProfileStats)


class AuthResponse(BaseModel):
    token: str
    user: UserProfileResponse


class ProfileUpdateRequest(BaseModel):
    full_name: str = Field(..., min_length=1, max_length=120)
    headline: str = Field(default="", max_length=160)
    degree: str = Field(default="", max_length=160)
    graduation_year: str = Field(default="", max_length=20)
    location: str = Field(default="All", max_length=80)
    bio: str = Field(default="", max_length=1200)
    skills: list[str] = Field(default_factory=list, max_length=60)
    target_roles: str = Field(default="", max_length=300)
    projects_summary: str = Field(default="", max_length=2000)
    min_match_score: float = Field(default=50.0, ge=0.0, le=100.0)
    automation_mode: AutomationMode = "review_first"
    portfolio_url: str = Field(default="", max_length=300)
    github_url: str = Field(default="", max_length=300)
    linkedin_url: str = Field(default="", max_length=300)
    avatar_color: str = Field(default="#6d28d9", max_length=24)

    @field_validator("full_name")
    @classmethod
    def _clean_profile_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Full name must not be blank.")
        return cleaned


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1, max_length=4000)


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    history: list[ChatMessage] = Field(default_factory=list, max_length=20)
    context_tab: str | None = Field(default=None, max_length=40)

    @field_validator("message")
    @classmethod
    def _clean_chat_message(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Message must not be blank.")
        return cleaned


class ChatResponse(BaseModel):
    reply: str
    mode: Literal["gemini", "offline_fallback"]
    model: str | None = None
    suggested_tab: str | None = None


class ApplicationDetailResponse(BaseModel):
    application: ApplicationResponse
    company_overview: str
    hiring_focus: str
    location: str
    experience_level: str
    matched_skills: list[str]
    missing_skills: list[str]
    tailored_resume_md: str | None = None
