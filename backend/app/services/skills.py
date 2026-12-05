"""Canonical skill vocabulary, alias normalization, and boundary-aware extraction."""

from __future__ import annotations

import re
from dataclasses import dataclass

# Canonical skill name -> display label & search aliases (all lowercase for matching).
SKILL_CATALOG: dict[str, tuple[str, ...]] = {
    "python": ("python", "python3", "py"),
    "sql": ("sql", "structured query language"),
    "excel": ("excel", "ms excel", "microsoft excel"),
    "tableau": ("tableau",),
    "power_bi": ("power bi", "power_bi", "powerbi"),
    "aws": ("aws", "amazon web services"),
    "gcp": ("gcp", "google cloud", "google cloud platform"),
    "azure": ("azure", "microsoft azure"),
    "docker": ("docker", "containers"),
    "kubernetes": ("kubernetes", "k8s"),
    "react": ("react", "reactjs", "react.js"),
    "typescript": ("typescript", "ts"),
    "javascript": ("javascript", "js"),
    "html": ("html", "html5"),
    "css": ("css", "css3"),
    "tailwind": ("tailwind", "tailwind css", "tailwindcss"),
    "fastapi": ("fastapi",),
    "django": ("django",),
    "flask": ("flask",),
    "node.js": ("node.js", "nodejs", "node js"),
    "postgresql": ("postgresql", "postgres", "psql"),
    "sqlite": ("sqlite", "sqlite3"),
    "mongodb": ("mongodb", "mongo"),
    "redis": ("redis",),
    "git": ("git",),
    "github": ("github",),
    "linux": ("linux", "bash", "shell scripting"),
    "machine_learning": ("machine learning", "machine_learning", "ml"),
    "deep_learning": ("deep learning", "deep_learning", "dl"),
    "nlp": ("nlp", "natural language processing"),
    "llm": ("llm", "llms", "large language models", "generative ai", "genai"),
    "pandas": ("pandas",),
    "numpy": ("numpy",),
    "scikit-learn": ("scikit-learn", "scikit learn", "sklearn"),
    "pytorch": ("pytorch", "torch"),
    "tensorflow": ("tensorflow", "tf"),
    "java": ("java",),
    "c++": ("c++", "cpp"),
    "c#": ("c#", "csharp"),
    "go": ("golang",),
    "spark": ("spark", "apache spark", "pyspark"),
    "airflow": ("airflow", "apache airflow"),
    "ci/cd": ("ci/cd", "ci cd", "github actions"),
    "rest_api": ("rest api", "rest apis", "restful api", "rest_api"),
    "graphql": ("graphql",),
    "pytest": ("pytest",),
    "vitest": ("vitest",),
    "data_visualization": ("data visualization", "data_visualization", "data viz"),
    "statistics": ("statistics", "statistical analysis"),
    "agile": ("agile", "scrum"),
}

# Build reverse lookup from normalized alias -> canonical skill key.
ALIAS_TO_CANONICAL: dict[str, str] = {}
for _canonical, _aliases in SKILL_CATALOG.items():
    ALIAS_TO_CANONICAL[_canonical] = _canonical
    for _alias in _aliases:
        ALIAS_TO_CANONICAL[_alias] = _canonical


@dataclass(frozen=True)
class SkillHit:
    skill: str
    start: int
    end: int
    matched_text: str


# Sort terms longest-first so multi-word or specific aliases match before shorter ones.
_SORTED_ALIASES: list[str] = sorted(ALIAS_TO_CANONICAL.keys(), key=len, reverse=True)


def _compile_alias_pattern(alias: str) -> re.Pattern[str]:
    escaped = re.escape(alias)
    # Allow flexible whitespace inside multi-word aliases.
    escaped = escaped.replace(r"\ ", r"\s+")
    # Boundary-aware around alphanumeric/symbol tokens like c++, c#, node.js, ci/cd,
    # while allowing sentence-ending periods (e.g., "Docker." or "K8s.").
    pattern = rf"(?<![A-Za-z0-9_+#-]){escaped}(?![A-Za-z0-9_+#-]|\.[A-Za-z0-9_])"
    return re.compile(pattern, re.IGNORECASE)


_COMPILED_PATTERNS: list[tuple[str, str, re.Pattern[str]]] = [
    (alias, ALIAS_TO_CANONICAL[alias], _compile_alias_pattern(alias))
    for alias in _SORTED_ALIASES
]


def normalize_skill_name(raw_skill: str) -> str:
    """Normalize an external skill name or alias into its canonical key if known."""
    cleaned = re.sub(r"\s+", " ", raw_skill.strip().lower())
    return ALIAS_TO_CANONICAL.get(cleaned, cleaned)


def extract_skill_hits(text: str) -> list[SkillHit]:
    """Find boundary-aware skill mentions in text without overlapping double counts."""
    if not text or not text.strip():
        return []

    occupied: list[tuple[int, int]] = []
    hits: list[SkillHit] = []

    for _alias, canonical, pattern in _COMPILED_PATTERNS:
        for match in pattern.finditer(text):
            start, end = match.span()
            if any(not (end <= o_start or start >= o_end) for o_start, o_end in occupied):
                continue
            occupied.append((start, end))
            hits.append(
                SkillHit(
                    skill=canonical,
                    start=start,
                    end=end,
                    matched_text=match.group(0),
                )
            )

    hits.sort(key=lambda h: h.start)
    return hits


def extract_skills(text: str) -> list[str]:
    """Extract unique canonical skills in deterministic first-appearance order."""
    seen: set[str] = set()
    ordered: list[str] = []
    for hit in extract_skill_hits(text):
        if hit.skill not in seen:
            seen.add(hit.skill)
            ordered.append(hit.skill)
    return ordered
