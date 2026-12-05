"""Skill matching router."""

from dataclasses import asdict

from fastapi import APIRouter

from app.core.matcher import compute_standard_match, compute_weighted_match
from app.schemas.match import MatchRequest, MatchResponse, SkillContributionSchema

router = APIRouter(tags=["matching"])


@router.post("/match", response_model=MatchResponse, response_model_exclude_unset=True)
def post_match(payload: MatchRequest) -> MatchResponse:
    """Calculate deterministic standard or weighted required-skill coverage."""
    if payload.mode == "weighted":
        result = compute_weighted_match(
            resume_text=payload.resume_text,
            job_description=payload.job_description,
            weights=payload.weights,
        )
        return MatchResponse(
            status=result.status,
            mode=result.mode,
            score=result.score,
            matched_skills=result.matched_skills,
            missing_skills=result.missing_skills,
            required_skills=result.required_skills,
            candidate_skills=result.candidate_skills,
            contributions=[SkillContributionSchema(**asdict(c)) for c in (result.contributions or [])],
            matched_weight=result.matched_weight,
            total_weight=result.total_weight,
            explanation=result.explanation,
        )

    result = compute_standard_match(
        resume_text=payload.resume_text,
        job_description=payload.job_description,
        include_contributions=payload.include_contributions,
    )
    if payload.include_contributions:
        return MatchResponse(
            status=result.status,
            mode=result.mode,
            score=result.score,
            matched_skills=result.matched_skills,
            missing_skills=result.missing_skills,
            required_skills=result.required_skills,
            candidate_skills=result.candidate_skills,
            contributions=[SkillContributionSchema(**asdict(c)) for c in (result.contributions or [])],
            matched_weight=result.matched_weight,
            total_weight=result.total_weight,
            explanation=result.explanation,
        )

    return MatchResponse(
        status=result.status,
        mode=result.mode,
        score=result.score,
        matched_skills=result.matched_skills,
        missing_skills=result.missing_skills,
        required_skills=result.required_skills,
        candidate_skills=result.candidate_skills,
    )
