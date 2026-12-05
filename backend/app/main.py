"""FastAPI application entrypoint for HireTrack AI."""

from fastapi import FastAPI

from app.routers import health, match, resume

app = FastAPI(
    title="HireTrack AI API",
    version="0.1.0",
    description="Local-first career intelligence API.",
)

app.include_router(health.router)
app.include_router(match.router)
app.include_router(resume.router)
