"""FastAPI application entrypoint for HireTrack AI."""

from fastapi import FastAPI

from app.routers import advice, health, match, opportunities, resume

app = FastAPI(
    title="HireTrack AI API",
    version="0.1.0",
    description="Local-first career intelligence API.",
)

app.include_router(health.router)
app.include_router(match.router)
app.include_router(resume.router)
app.include_router(advice.router)
app.include_router(opportunities.router)
