"""Career advice router using Gemini with deterministic offline fallback."""

from __future__ import annotations

from fastapi import APIRouter

from app.schemas.advice import CareerAdviceRequest, CareerAdviceResponse
from app.services.advisor import generate_career_advice

router = APIRouter(tags=["advice"])


@router.post("/career-advice", response_model=CareerAdviceResponse)
def post_career_advice(payload: CareerAdviceRequest) -> CareerAdviceResponse:
    """Generate career recommendations and roadmap without altering deterministic scores."""
    return generate_career_advice(payload)
