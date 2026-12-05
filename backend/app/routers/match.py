"""Skill matching router."""

from dataclasses import asdict

from fastapi import APIRouter

from app.core.matcher import compute_standard_match
from app.schemas.match import MatchRequest, MatchResponse

router = APIRouter(tags=["matching"])


@router.post("/match", response_model=MatchResponse)
def post_match(payload: MatchRequest) -> MatchResponse:
    """Calculate deterministic required-skill coverage between resume and job description."""
    result = compute_standard_match(
        resume_text=payload.resume_text,
        job_description=payload.job_description,
    )
    return MatchResponse(**asdict(result))
