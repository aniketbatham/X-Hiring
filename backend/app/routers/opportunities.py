"""Opportunity Explorer and ranking router."""

from __future__ import annotations

from dataclasses import asdict

from fastapi import APIRouter, Query

from app.core.opportunities import DemoOpportunity, list_demo_opportunities
from app.core.ranking import rank_opportunities
from app.schemas.match import SkillContributionSchema
from app.schemas.opportunities import (
    OpportunitiesListResponse,
    OpportunityItem,
    RankedOpportunityItem,
    RankOpportunitiesRequest,
    RankOpportunitiesResponse,
)

router = APIRouter(tags=["opportunities"])


def _to_opportunity_item(job: DemoOpportunity) -> OpportunityItem:
    return OpportunityItem(
        id=job.id,
        company=job.company,
        role=job.role,
        requirements=list(job.requirements),
        weights=dict(job.weights),
        experience=job.experience,
        location=job.location,
        description=job.description,
        is_demo=job.is_demo,
        demo_label=job.demo_label,
    )


@router.get("/opportunities", response_model=OpportunitiesListResponse)
def get_opportunities(
    location: str | None = Query(default=None, max_length=120),
    experience: str | None = Query(default=None, max_length=120),
    search: str | None = Query(default=None, max_length=120),
) -> OpportunitiesListResponse:
    """Return clearly labeled fictional demo opportunities with optional filters."""
    jobs = list_demo_opportunities(location=location, experience=experience, search=search)
    items = [_to_opportunity_item(job) for job in jobs]
    return OpportunitiesListResponse(
        total=len(items),
        is_demo_dataset=True,
        opportunities=items,
    )


@router.post("/opportunities/rank", response_model=RankOpportunitiesResponse)
def post_rank_opportunities(payload: RankOpportunitiesRequest) -> RankOpportunitiesResponse:
    """Rank fictional demo opportunities deterministically against resume_text."""
    ranked = rank_opportunities(
        resume_text=payload.resume_text,
        mode=payload.mode,
        custom_weights=payload.weights,
        location=payload.location,
        experience=payload.experience,
        search=payload.search,
        min_score=payload.min_score,
    )
    items = [
        RankedOpportunityItem(
            rank=entry.rank,
            opportunity=_to_opportunity_item(entry.opportunity),
            mode=entry.mode,
            status=entry.status,
            score=entry.score,
            matched_skills=entry.matched_skills,
            missing_skills=entry.missing_skills,
            required_skills=entry.required_skills,
            contributions=[SkillContributionSchema(**asdict(c)) for c in entry.contributions],
            matched_weight=entry.matched_weight,
            total_weight=entry.total_weight,
            explanation=entry.explanation,
        )
        for entry in ranked
    ]
    return RankOpportunitiesResponse(
        total=len(items),
        mode=payload.mode,
        is_demo_dataset=True,
        ranked_opportunities=items,
    )
