"""Fictional demo job catalog and deterministic opportunity ranking (M6)."""

from __future__ import annotations

from app.schemas import (
    OpportunityItem,
    OpportunityRankRequest,
    RankedOpportunity,
)
from app.services.matcher import compute_match
from app.services.skills import extract_skills

DEMO_OPPORTUNITIES: list[OpportunityItem] = [
    OpportunityItem(
        id="demo-01",
        is_demo=True,
        company="PulseGrid Analytics (Demo)",
        role="Junior Data Analyst",
        requirements=["python", "sql", "excel", "tableau", "statistics"],
        weights={"sql": 5, "python": 4, "excel": 3, "tableau": 2, "statistics": 2},
        experience_level="Entry Level",
        location="Remote",
        description="Build weekly product KPI dashboards, clean SQL datasets, and run cohort analyses.",
    ),
    OpportunityItem(
        id="demo-02",
        is_demo=True,
        company="VectorForge AI (Demo)",
        role="AI Engineer Intern",
        requirements=["python", "machine_learning", "sql", "llm", "docker"],
        weights={"python": 5, "machine_learning": 4, "llm": 4, "sql": 2, "docker": 2},
        experience_level="Intern",
        location="Bengaluru",
        description="Prototype retrieval pipelines, evaluate prompt reliability, and package FastAPI prototypes.",
    ),
    OpportunityItem(
        id="demo-03",
        is_demo=True,
        company="CloudHarbor Systems (Demo)",
        role="Junior Backend Engineer",
        requirements=["python", "fastapi", "postgresql", "docker", "rest_api"],
        weights={"python": 5, "fastapi": 4, "postgresql": 4, "rest_api": 3, "docker": 3},
        experience_level="Entry Level",
        location="Hyderabad",
        description="Develop typed REST services in FastAPI backed by PostgreSQL and containerized CI workflows.",
    ),
    OpportunityItem(
        id="demo-04",
        is_demo=True,
        company="BrightPixel Studio (Demo)",
        role="Frontend Developer Intern",
        requirements=["react", "typescript", "javascript", "html", "css"],
        weights={"react": 5, "typescript": 4, "javascript": 3, "html": 2, "css": 2},
        experience_level="Intern",
        location="Remote",
        description="Craft accessible React + TypeScript interfaces and reusable design tokens.",
    ),
    OpportunityItem(
        id="demo-05",
        is_demo=True,
        company="KiteStream Data (Demo)",
        role="Data Engineering Intern",
        requirements=["python", "sql", "spark", "airflow", "aws"],
        weights={"python": 5, "sql": 5, "spark": 3, "airflow": 3, "aws": 2},
        experience_level="Intern",
        location="Bengaluru",
        description="Maintain batch ETL pipelines with PySpark and Airflow on cloud object storage.",
    ),
    OpportunityItem(
        id="demo-06",
        is_demo=True,
        company="MetricMinds Health (Demo)",
        role="Associate BI Developer",
        requirements=["sql", "power_bi", "excel", "data_visualization", "python"],
        weights={"sql": 5, "power_bi": 4, "excel": 3, "data_visualization": 3, "python": 2},
        experience_level="Entry Level",
        location="Austin",
        description="Translate clinical operations datasets into interactive Power BI and Excel reports.",
    ),
    OpportunityItem(
        id="demo-07",
        is_demo=True,
        company="ScaleMesh Cloud (Demo)",
        role="Junior DevOps Engineer",
        requirements=["docker", "kubernetes", "linux", "aws", "ci/cd"],
        weights={"docker": 5, "kubernetes": 4, "linux": 4, "aws": 3, "ci/cd": 3},
        experience_level="Junior",
        location="Hyderabad",
        description="Automate build/test pipelines, container deployments, and cluster observability.",
    ),
    OpportunityItem(
        id="demo-08",
        is_demo=True,
        company="NovaCart Commerce (Demo)",
        role="Full-Stack Software Engineer (New Grad)",
        requirements=["react", "typescript", "node.js", "postgresql", "rest_api"],
        weights={"react": 4, "typescript": 4, "node.js": 4, "postgresql": 3, "rest_api": 3},
        experience_level="Entry Level",
        location="Bengaluru",
        description="Ship customer checkout features across TypeScript React UI and Node.js APIs.",
    ),
    OpportunityItem(
        id="demo-09",
        is_demo=True,
        company="DeepLeaf Research (Demo)",
        role="Junior ML Engineer",
        requirements=["python", "pytorch", "scikit-learn", "numpy", "pandas"],
        weights={"python": 5, "pytorch": 4, "scikit-learn": 4, "pandas": 3, "numpy": 2},
        experience_level="Junior",
        location="Remote",
        description="Train tabular and vision baselines, evaluate model calibration, and track experiments.",
    ),
    OpportunityItem(
        id="demo-10",
        is_demo=True,
        company="FinLedger Tech (Demo)",
        role="Python QA & Automation Engineer",
        requirements=["python", "pytest", "sql", "git", "ci/cd"],
        weights={"python": 5, "pytest": 5, "sql": 3, "git": 2, "ci/cd": 2},
        experience_level="Entry Level",
        location="Austin",
        description="Write deterministic API and regression suites in pytest for ledger services.",
    ),
    OpportunityItem(
        id="demo-11",
        is_demo=True,
        company="CivicGraph Insights (Demo)",
        role="NLP & LLM Applied Intern",
        requirements=["python", "nlp", "llm", "pandas", "fastapi"],
        weights={"python": 5, "nlp": 4, "llm": 4, "pandas": 2, "fastapi": 2},
        experience_level="Intern",
        location="Remote",
        description="Evaluate structured information extraction and build lightweight FastAPI endpoints.",
    ),
    OpportunityItem(
        id="demo-12",
        is_demo=True,
        company="OrbitPay Solutions (Demo)",
        role="Associate Backend Developer",
        requirements=["java", "sql", "docker", "rest_api", "git"],
        weights={"java": 5, "sql": 4, "rest_api": 4, "docker": 3, "git": 2},
        experience_level="Junior",
        location="Hyderabad",
        description="Build reliable payment settlement services and schema-validated REST APIs.",
    ),
    OpportunityItem(
        id="demo-13",
        is_demo=True,
        company="AetherViz Labs (Demo)",
        role="Product Analytics Intern",
        requirements=["sql", "python", "data_visualization", "tableau", "excel"],
        weights={"sql": 5, "data_visualization": 4, "python": 3, "tableau": 3, "excel": 2},
        experience_level="Intern",
        location="Remote",
        description="Measure funnel activation, build Tableau stories, and automate weekly reporting.",
    ),
]


def list_demo_opportunities(
    location: str | None = None,
    experience_level: str | None = None,
    search: str | None = None,
) -> list[OpportunityItem]:
    """Filter fictional demo opportunities cleanly without altering catalog entries."""
    items = DEMO_OPPORTUNITIES
    if location and location.strip().lower() != "all":
        loc = location.strip().lower()
        items = [job for job in items if job.location.lower() == loc]
    if experience_level and experience_level.strip().lower() != "all":
        exp = experience_level.strip().lower()
        items = [job for job in items if job.experience_level.lower() == exp]
    if search and search.strip():
        q = search.strip().lower()
        items = [
            job
            for job in items
            if q in job.company.lower()
            or q in job.role.lower()
            or q in job.description.lower()
            or any(q in req for req in job.requirements)
        ]
    return items


def rank_opportunities(payload: OpportunityRankRequest) -> list[RankedOpportunity]:
    """Rank filtered fictional demo jobs using the single deterministic matcher."""
    candidate_skills = extract_skills(payload.resume_text)
    filtered = list_demo_opportunities(
        location=payload.location,
        experience_level=payload.experience_level,
        search=payload.search,
    )

    ranked: list[RankedOpportunity] = []
    for job in filtered:
        weights_to_use: dict[str, float] | None = None
        if payload.mode == "weighted":
            merged = dict(job.weights)
            if payload.custom_weights:
                merged.update(payload.custom_weights)
            weights_to_use = merged

        match_result = compute_match(
            candidate_skills=candidate_skills,
            required_skills=job.requirements,
            weights=weights_to_use,
        )

        if payload.min_score is not None:
            if match_result.score is None or match_result.score < payload.min_score:
                continue

        ranked.append(
            RankedOpportunity(
                opportunity=job,
                match=match_result,
            )
        )

    ranked.sort(
        key=lambda item: (
            -(item.match.score if item.match.score is not None else -1.0),
            -len(item.match.matched_skills),
            item.opportunity.id,
        )
    )
    return ranked
