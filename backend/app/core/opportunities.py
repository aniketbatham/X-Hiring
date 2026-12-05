"""Clearly labeled fictional demo opportunities for Opportunity Explorer and Mission Control."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DemoOpportunity:
    """Fictional demo job listing (never a scraped live vacancy)."""

    id: str
    company: str
    role: str
    requirements: tuple[str, ...]
    weights: dict[str, float]
    experience: str
    location: str
    description: str
    is_demo: bool = True
    demo_label: str = "Fictional Demo Opportunity (Synthetic)"


DEMO_OPPORTUNITIES: tuple[DemoOpportunity, ...] = (
    DemoOpportunity(
        id="demo-job-01",
        company="Northstar Analytics (Demo)",
        role="Junior Data Analyst",
        requirements=("python", "sql", "excel", "tableau", "statistics"),
        weights={"sql": 5.0, "python": 4.0, "excel": 3.0, "tableau": 2.0, "statistics": 2.0},
        experience="Entry Level (0-1 yrs)",
        location="Remote",
        description=(
            "Fictional demo role: Analyze student engagement datasets using SQL, Python, "
            "Excel, Tableau, and Statistics."
        ),
    ),
    DemoOpportunity(
        id="demo-job-02",
        company="VectorPulse AI (Demo)",
        role="AI Engineer Intern",
        requirements=("python", "machine learning", "pytorch", "llm", "sql", "docker"),
        weights={
            "python": 5.0,
            "machine learning": 5.0,
            "llm": 4.0,
            "pytorch": 3.0,
            "sql": 2.0,
            "docker": 2.0,
        },
        experience="Intern",
        location="Bengaluru",
        description=(
            "Fictional demo role: Build and evaluate LLM workflows in Python using "
            "Machine Learning, PyTorch, SQL, and Docker."
        ),
    ),
    DemoOpportunity(
        id="demo-job-03",
        company="CloudForge Labs (Demo)",
        role="Backend Engineer (Entry)",
        requirements=("python", "fastapi", "postgresql", "docker", "rest api", "git"),
        weights={
            "python": 5.0,
            "fastapi": 4.0,
            "postgresql": 4.0,
            "rest api": 3.0,
            "docker": 2.0,
            "git": 1.0,
        },
        experience="Entry Level (0-1 yrs)",
        location="Remote",
        description=(
            "Fictional demo role: Develop REST API services with Python, FastAPI, "
            "PostgreSQL, Docker, and Git."
        ),
    ),
    DemoOpportunity(
        id="demo-job-04",
        company="PixelCraft Studio (Demo)",
        role="Frontend React Developer Intern",
        requirements=("react", "typescript", "javascript", "html", "css", "vitest", "git"),
        weights={
            "react": 5.0,
            "typescript": 4.0,
            "javascript": 4.0,
            "css": 2.0,
            "html": 2.0,
            "vitest": 2.0,
            "git": 1.0,
        },
        experience="Intern",
        location="Hyderabad",
        description=(
            "Fictional demo role: Build accessible interfaces with React, TypeScript, "
            "JavaScript, HTML, CSS, Vitest, and Git."
        ),
    ),
    DemoOpportunity(
        id="demo-job-05",
        company="DataHarbor Systems (Demo)",
        role="Junior Data Engineer",
        requirements=("python", "sql", "spark", "aws", "docker", "postgresql"),
        weights={"sql": 5.0, "python": 4.0, "spark": 4.0, "aws": 3.0, "postgresql": 3.0, "docker": 2.0},
        experience="Junior (1-2 yrs)",
        location="Bengaluru",
        description=(
            "Fictional demo role: Maintain batch pipelines with Python, SQL, Spark, "
            "PostgreSQL, AWS, and Docker."
        ),
    ),
    DemoOpportunity(
        id="demo-job-06",
        company="Skyline Cloud Ops (Demo)",
        role="Cloud & DevOps Associate",
        requirements=("aws", "docker", "kubernetes", "terraform", "linux", "ci/cd"),
        weights={
            "aws": 5.0,
            "docker": 4.0,
            "kubernetes": 4.0,
            "terraform": 3.0,
            "linux": 3.0,
            "ci/cd": 2.0,
        },
        experience="Entry Level (0-1 yrs)",
        location="Pune",
        description=(
            "Fictional demo role: Automate deployments on AWS with Docker, Kubernetes, "
            "Terraform, Linux, and CI/CD."
        ),
    ),
    DemoOpportunity(
        id="demo-job-07",
        company="InsightGrid BI (Demo)",
        role="Business Intelligence Intern",
        requirements=("sql", "excel", "power bi", "tableau", "data visualization"),
        weights={"sql": 5.0, "excel": 4.0, "power bi": 3.0, "tableau": 3.0, "data visualization": 3.0},
        experience="Intern",
        location="Remote",
        description=(
            "Fictional demo role: Create executive dashboards using SQL, Excel, "
            "Power BI, Tableau, and Data Visualization."
        ),
    ),
    DemoOpportunity(
        id="demo-job-08",
        company="Lumina ML Research (Demo)",
        role="Applied ML Associate",
        requirements=("python", "machine learning", "scikit-learn", "pandas", "numpy", "data visualization"),
        weights={
            "python": 5.0,
            "machine learning": 5.0,
            "scikit-learn": 4.0,
            "pandas": 3.0,
            "numpy": 3.0,
            "data visualization": 2.0,
        },
        experience="Entry Level (0-1 yrs)",
        location="Bengaluru",
        description=(
            "Fictional demo role: Train tabular models with Python, Machine Learning, "
            "Scikit-Learn, Pandas, NumPy, and Data Visualization."
        ),
    ),
    DemoOpportunity(
        id="demo-job-09",
        company="StackWave Commerce (Demo)",
        role="Full-Stack Software Engineer",
        requirements=("typescript", "react", "node.js", "postgresql", "rest api", "docker"),
        weights={
            "typescript": 4.0,
            "react": 4.0,
            "node.js": 4.0,
            "postgresql": 3.0,
            "rest api": 3.0,
            "docker": 2.0,
        },
        experience="Junior (1-2 yrs)",
        location="Hybrid - Bengaluru",
        description=(
            "Fictional demo role: Ship full-stack web features with TypeScript, React, "
            "Node.js, PostgreSQL, REST API, and Docker."
        ),
    ),
    DemoOpportunity(
        id="demo-job-10",
        company="FinLedger Tech (Demo)",
        role="Backend Java Developer",
        requirements=("java", "sql", "postgresql", "rest api", "docker", "git"),
        weights={"java": 5.0, "sql": 4.0, "postgresql": 3.0, "rest api": 3.0, "docker": 2.0, "git": 1.0},
        experience="Entry Level (0-1 yrs)",
        location="Mumbai",
        description=(
            "Fictional demo role: Build payment ledger APIs using Java, SQL, "
            "PostgreSQL, REST API, Docker, and Git."
        ),
    ),
    DemoOpportunity(
        id="demo-job-11",
        company="PromptCraft Systems (Demo)",
        role="NLP & LLM Applications Intern",
        requirements=("python", "nlp", "llm", "langchain", "fastapi", "git"),
        weights={"python": 5.0, "nlp": 4.0, "llm": 4.0, "langchain": 3.0, "fastapi": 2.0, "git": 1.0},
        experience="Intern",
        location="Remote",
        description=(
            "Fictional demo role: Prototype retrieval pipelines in Python with NLP, "
            "LLM, LangChain, FastAPI, and Git."
        ),
    ),
    DemoOpportunity(
        id="demo-job-12",
        company="MetricFlow Health (Demo)",
        role="Product Data Scientist (Junior)",
        requirements=("python", "sql", "r", "statistics", "tableau", "machine learning"),
        weights={
            "sql": 5.0,
            "python": 4.0,
            "statistics": 4.0,
            "machine learning": 3.0,
            "tableau": 2.0,
            "r": 2.0,
        },
        experience="Junior (1-2 yrs)",
        location="Hyderabad",
        description=(
            "Fictional demo role: Run product experiments using Python, SQL, R, "
            "Statistics, Tableau, and Machine Learning."
        ),
    ),
    DemoOpportunity(
        id="demo-job-13",
        company="CoreCompute Systems (Demo)",
        role="Systems & Reliability Intern",
        requirements=("go", "linux", "docker", "kubernetes", "git", "ci/cd"),
        weights={"go": 5.0, "linux": 4.0, "docker": 4.0, "kubernetes": 3.0, "ci/cd": 2.0, "git": 1.0},
        experience="Intern",
        location="Pune",
        description=(
            "Fictional demo role: Build telemetry daemons in Go on Linux with Docker, "
            "Kubernetes, CI/CD, and Git."
        ),
    ),
    DemoOpportunity(
        id="demo-job-14",
        company="BrightPath EdTech (Demo)",
        role="Python Web Developer",
        requirements=("python", "django", "sqlite", "html", "css", "pytest", "git"),
        weights={
            "python": 5.0,
            "django": 4.0,
            "sqlite": 3.0,
            "pytest": 3.0,
            "html": 2.0,
            "css": 2.0,
            "git": 1.0,
        },
        experience="Entry Level (0-1 yrs)",
        location="Remote",
        description=(
            "Fictional demo role: Maintain learning platform endpoints with Python, "
            "Django, SQLite, Pytest, HTML, CSS, and Git."
        ),
    ),
)


def list_demo_opportunities(
    location: str | None = None,
    experience: str | None = None,
    search: str | None = None,
) -> list[DemoOpportunity]:
    """Filter clearly labeled fictional demo jobs without scraping."""
    loc_q = (location or "").strip().lower()
    exp_q = (experience or "").strip().lower()
    search_q = (search or "").strip().lower()

    results: list[DemoOpportunity] = []
    for job in DEMO_OPPORTUNITIES:
        if loc_q and loc_q not in job.location.lower():
            continue
        if exp_q and exp_q not in job.experience.lower():
            continue
        if search_q:
            haystack = " ".join(
                [job.company, job.role, job.description, job.location, job.experience, *job.requirements]
            ).lower()
            if search_q not in haystack:
                continue
        results.append(job)
    return results
