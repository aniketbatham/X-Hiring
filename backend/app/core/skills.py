"""Deterministic skill vocabulary, aliases, and boundary-aware extraction."""

from __future__ import annotations

import re

CANONICAL_SKILLS: tuple[str, ...] = (
    "agile",
    "aws",
    "azure",
    "c",
    "c#",
    "c++",
    "ci/cd",
    "css",
    "data visualization",
    "deep learning",
    "django",
    "docker",
    "excel",
    "fastapi",
    "flask",
    "git",
    "go",
    "google cloud",
    "graphql",
    "html",
    "java",
    "javascript",
    "kubernetes",
    "langchain",
    "linux",
    "llm",
    "machine learning",
    "mongodb",
    "nlp",
    "node.js",
    "numpy",
    "pandas",
    "postgresql",
    "power bi",
    "pytest",
    "python",
    "pytorch",
    "r",
    "react",
    "redis",
    "rest api",
    "rust",
    "scikit-learn",
    "spark",
    "sql",
    "sqlite",
    "statistics",
    "tableau",
    "tensorflow",
    "terraform",
    "typescript",
    "vitest",
)

ALIAS_TO_CANONICAL: dict[str, str] = {
    "amazon web services": "aws",
    "c sharp": "c#",
    "cicd": "ci/cd",
    "cpp": "c++",
    "csharp": "c#",
    "data viz": "data visualization",
    "dl": "deep learning",
    "gcp": "google cloud",
    "golang": "go",
    "google cloud platform": "google cloud",
    "js": "javascript",
    "k8s": "kubernetes",
    "large language model": "llm",
    "large language models": "llm",
    "llms": "llm",
    "microsoft excel": "excel",
    "ml": "machine learning",
    "ms excel": "excel",
    "natural language processing": "nlp",
    "node": "node.js",
    "nodejs": "node.js",
    "postgres": "postgresql",
    "powerbi": "power bi",
    "py": "python",
    "reactjs": "react",
    "rest": "rest api",
    "restful api": "rest api",
    "restful apis": "rest api",
    "sklearn": "scikit-learn",
    "ts": "typescript",
}


def _build_skill_patterns() -> list[tuple[re.Pattern[str], str]]:
    """Compile boundary-aware regex patterns ordered longest-first."""
    term_to_canonical: dict[str, str] = {skill: skill for skill in CANONICAL_SKILLS}
    term_to_canonical.update(ALIAS_TO_CANONICAL)

    # Sort longest-first so multi-word or compound skills match cleanly.
    sorted_terms = sorted(term_to_canonical.items(), key=lambda item: len(item[0]), reverse=True)
    patterns: list[tuple[re.Pattern[str], str]] = []
    for term, canonical in sorted_terms:
        escaped = re.escape(term)
        pattern = re.compile(rf"(?<![a-z0-9_+#.]){escaped}(?![a-z0-9_+#])(?!\.[a-z0-9_+#])")
        patterns.append((pattern, canonical))
    return patterns


_SKILL_PATTERNS: list[tuple[re.Pattern[str], str]] = _build_skill_patterns()


def normalize_text(text: str) -> str:
    """Normalize text for deterministic skill matching."""
    return " ".join(text.lower().split())


def canonicalize_skill(skill: str) -> str:
    """Normalize a skill name or alias to its canonical vocabulary key when known."""
    normalized = normalize_text(skill)
    return ALIAS_TO_CANONICAL.get(normalized, normalized)


def extract_skills(text: str) -> list[str]:
    """Extract sorted unique canonical skills from text using boundary-aware matching."""
    normalized = normalize_text(text)
    if not normalized:
        return []

    found: set[str] = set()
    for pattern, canonical in _SKILL_PATTERNS:
        if pattern.search(normalized):
            found.add(canonical)
    return sorted(found)
