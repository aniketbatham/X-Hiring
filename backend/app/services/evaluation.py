"""Intelligence Lab evaluation dataset, context-aware extractor, and micro P/R/F1 metrics (M8)."""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.schemas import (
    EvaluationExampleResult,
    EvaluationMethodMetrics,
    EvaluationResponse,
    EvaluationSplitSummary,
    EvidenceLabel,
    SkillEvidenceItem,
)
from app.services.skills import extract_skill_hits, extract_skills

DATASET_VERSION = "hiretrack-synth-eval-v1.0"

_CLAUSE_SPLIT_RE = re.compile(
    r"(?:[.!?\n;]+|\b(?:but|however|although|whereas|except)\b|,\s*(?=(?:experienced|proficient|skilled|strong|built|used|worked|professional|interested|planning|plan|want|aiming|looking|no\s+experience|never)\b))",
    re.IGNORECASE,
)

_NEGATION_RE = re.compile(
    r"\b(?:never\s+(?:worked\s+with|used|touched)|no\s+(?:prior\s+)?experience\s+(?:with|in)|not\s+familiar\s+with|haven'?t\s+(?:worked\s+with|used)|did\s+not\s+use|without|lacks?|no\s+background\s+in|don'?t\s+know|do\s+not\s+know|not\s+proficient\s+in|not)\b",
    re.IGNORECASE,
)

_FUTURE_INTENT_RE = re.compile(
    r"\b(?:interested\s+in\s+learning|planning\s+to\s+learn|plan\s+to\s+learn|want\s+to\s+learn|hope\s+to\s+learn|aiming\s+to\s+learn|looking\s+to\s+learn|eager\s+to\s+learn|will\s+learn|next\s+year|next\s+semester)\b",
    re.IGNORECASE,
)

_AMBIGUOUS_RE = re.compile(
    r"\b(?:basic\s+exposure|heard\s+of|briefly\s+read|passingly\s+saw|might\s+try)\b",
    re.IGNORECASE,
)

_PRACTICAL_RE = re.compile(
    r"\b(?:experience|experienced|worked|built|developed|implemented|deployed|proficient|skilled|strong|years|project|projects|created|designed|analyzed|using|wrote|automated|maintained|production)\b",
    re.IGNORECASE,
)


def extract_context_evidence(text: str) -> tuple[list[str], list[SkillEvidenceItem]]:
    """Apply deterministic clause-level rules for negation/future-intent/ambiguity."""
    if not text or not text.strip():
        return [], []

    clauses = [c.strip() for c in _CLAUSE_SPLIT_RE.split(text) if c and c.strip()]
    supported_skills: list[str] = []
    seen_supported: set[str] = set()
    evidence_items: list[SkillEvidenceItem] = []

    for clause in clauses:
        hits = extract_skill_hits(clause)
        if not hits:
            continue

        for hit in hits:
            prefix = clause[: hit.start]
            # Scope to the sub-segment after the last comma unless preceded by 'or'/'and'
            last_comma = prefix.rfind(",")
            if last_comma != -1:
                after_comma = prefix[last_comma + 1 :]
                if not re.match(r"^\s*(?:or|and)\b", after_comma, re.IGNORECASE):
                    # Check if prefix before comma has a list-level negation/future cue
                    # only when after_comma is just another listed skill or whitespace
                    if after_comma.strip():
                        local_prefix = after_comma
                    else:
                        local_prefix = prefix
                else:
                    local_prefix = prefix
            else:
                local_prefix = prefix

            label: EvidenceLabel
            supported = True

            if _NEGATION_RE.search(local_prefix) or (
                _NEGATION_RE.search(prefix)
                and not _PRACTICAL_RE.search(local_prefix)
                and "," not in prefix[prefix.rfind(" "):]
            ):
                label = "negated"
                supported = False
            elif _FUTURE_INTENT_RE.search(local_prefix) or (
                _FUTURE_INTENT_RE.search(clause)
                and not _PRACTICAL_RE.search(local_prefix)
            ):
                label = "mention_only"
                supported = False
            elif _AMBIGUOUS_RE.search(local_prefix) or _AMBIGUOUS_RE.search(clause):
                label = "ambiguous"
                supported = False
            elif _PRACTICAL_RE.search(clause):
                label = "practical_experience"
                supported = True
            else:
                # Bare skill list (e.g., "Skills: Python, SQL, Excel") counts as supported evidence.
                label = "practical_experience"
                supported = True

            evidence_items.append(
                SkillEvidenceItem(
                    skill=hit.skill,
                    label=label,
                    excerpt=clause[:180],
                    supported=supported,
                )
            )
            if supported and hit.skill not in seen_supported:
                seen_supported.add(hit.skill)
                supported_skills.append(hit.skill)

    return supported_skills, evidence_items


@dataclass(frozen=True)
class SyntheticEvalCase:
    example_id: str
    split: str  # "development" | "held_out"
    category: str
    text: str
    expected_skills: tuple[str, ...]


# 28 labeled synthetic examples split cleanly into 14 development and 14 held-out cases.
SYNTHETIC_DATASET: tuple[SyntheticEvalCase, ...] = (
    # --- Development split (14 cases) ---
    SyntheticEvalCase(
        "dev-01",
        "development",
        "negation_and_future_intent",
        "I have never worked with Python. I have professional experience with SQL and Excel. I am interested in learning AWS next year.",
        ("sql", "excel"),
    ),
    SyntheticEvalCase(
        "dev-02",
        "development",
        "explicit_skills",
        "Built REST APIs using FastAPI, PostgreSQL, and Docker.",
        ("rest_api", "fastapi", "postgresql", "docker"),
    ),
    SyntheticEvalCase(
        "dev-03",
        "development",
        "duplicates_and_case",
        "PYTHON, python, Python3, SQL, sql, ReactJS, react.js",
        ("python", "sql", "react"),
    ),
    SyntheticEvalCase(
        "dev-04",
        "development",
        "aliases",
        "Experience with Py, Postgres, K8s, and ML pipelines.",
        ("python", "postgresql", "kubernetes", "machine_learning"),
    ),
    SyntheticEvalCase(
        "dev-05",
        "development",
        "negation",
        "Strong in Tableau and Excel, but I have no experience in Docker or Kubernetes.",
        ("tableau", "excel"),
    ),
    SyntheticEvalCase(
        "dev-06",
        "development",
        "future_intent",
        "Worked on Pandas and NumPy projects; planning to learn PyTorch next semester.",
        ("pandas", "numpy"),
    ),
    SyntheticEvalCase(
        "dev-07",
        "development",
        "boundary_ambiguous",
        "Developed frontend apps in JavaScript and TypeScript, not Java.",
        ("javascript", "typescript"),
    ),
    SyntheticEvalCase(
        "dev-08",
        "development",
        "ambiguous_exposure",
        "Experienced with Git and GitHub; only basic exposure to Airflow.",
        ("git", "github"),
    ),
    SyntheticEvalCase(
        "dev-09",
        "development",
        "unrelated_text",
        "Led the university robotics club budget, organized campus hackathons, and mentored freshmen.",
        (),
    ),
    SyntheticEvalCase(
        "dev-10",
        "development",
        "negation_without",
        "Analyzed survey data in Excel and SQL without Python.",
        ("excel", "sql"),
    ),
    SyntheticEvalCase(
        "dev-11",
        "development",
        "explicit_ml",
        "Trained classification models using scikit-learn and Python, tracked with Git.",
        ("scikit-learn", "python", "git"),
    ),
    SyntheticEvalCase(
        "dev-12",
        "development",
        "future_intent_want",
        "Built dashboards in Power BI. Want to learn Spark and AWS.",
        ("power_bi",),
    ),
    SyntheticEvalCase(
        "dev-13",
        "development",
        "challenging_contrast",
        "I used to think I lacked SQL, yet I built production PostgreSQL schemas and Python ETL jobs.",
        ("sql", "postgresql", "python"),
    ),
    SyntheticEvalCase(
        "dev-14",
        "development",
        "multi_skill_list",
        "Technical Skills: HTML, CSS, Tailwind, React, Vitest.",
        ("html", "css", "tailwind", "react", "vitest"),
    ),
    # --- Held-out split (14 cases) ---
    SyntheticEvalCase(
        "hold-01",
        "held_out",
        "negation_and_future_intent",
        "I am not familiar with TensorFlow. Worked two internships using Python and SQL. Aiming to learn Docker next year.",
        ("python", "sql"),
    ),
    SyntheticEvalCase(
        "hold-02",
        "held_out",
        "explicit_backend",
        "Implemented microservices in Node.js with MongoDB and Redis.",
        ("node.js", "mongodb", "redis"),
    ),
    SyntheticEvalCase(
        "hold-03",
        "held_out",
        "aliases_and_case",
        "Built GenAI demos with LLMs, NLP, and Microsoft Excel.",
        ("llm", "nlp", "excel"),
    ),
    SyntheticEvalCase(
        "hold-04",
        "held_out",
        "negation_phrase",
        "No prior experience with AWS or GCP; deployed local apps on Linux.",
        ("linux",),
    ),
    SyntheticEvalCase(
        "hold-05",
        "held_out",
        "future_intent",
        "Strong in statistics and Data Visualization; eager to learn Tableau and Power BI.",
        ("statistics", "data_visualization"),
    ),
    SyntheticEvalCase(
        "hold-06",
        "held_out",
        "boundary_c_family",
        "Coded embedded firmware in C++ and test suites in pytest.",
        ("c++", "pytest"),
    ),
    SyntheticEvalCase(
        "hold-07",
        "held_out",
        "ambiguous_mention",
        "Built React components; heard of GraphQL during a tech talk.",
        ("react",),
    ),
    SyntheticEvalCase(
        "hold-08",
        "held_out",
        "unrelated_text",
        "Volunteered at local community center and coordinated student orientation week.",
        (),
    ),
    SyntheticEvalCase(
        "hold-09",
        "held_out",
        "negation_havenot",
        "Haven't worked with Spark. Experienced with Python, SQL, and Pandas.",
        ("python", "sql", "pandas"),
    ),
    SyntheticEvalCase(
        "hold-10",
        "held_out",
        "duplicates_and_aliases",
        "CI/CD with GitHub Actions, ci cd pipelines, Docker, docker.",
        ("ci/cd", "docker"),
    ),
    SyntheticEvalCase(
        "hold-11",
        "held_out",
        "future_intent_hope",
        "Created Flask endpoints and SQLite tables; hope to learn Kubernetes soon.",
        ("flask", "sqlite"),
    ),
    SyntheticEvalCase(
        "hold-12",
        "held_out",
        "negation_lacks",
        "Candidate has Django and Python experience, although lacks Azure.",
        ("django", "python"),
    ),
    SyntheticEvalCase(
        "hold-13",
        "held_out",
        "challenging_double_negation",
        "Never doubted Python would help me; automated reporting with Excel and Python.",
        ("python", "excel"),
    ),
    SyntheticEvalCase(
        "hold-14",
        "held_out",
        "explicit_agile_java",
        "Worked in Agile teams building Java and REST API services.",
        ("agile", "java", "rest_api"),
    ),
)


def compute_micro_metrics(
    method: str,
    tp: int,
    fp: int,
    fn: int,
) -> EvaluationMethodMetrics:
    """Compute micro precision, recall, and harmonic F1 from exact TP/FP/FN counts."""
    precision = (tp / (tp + fp) * 100.0) if (tp + fp) > 0 else 0.0
    recall = (tp / (tp + fn) * 100.0) if (tp + fn) > 0 else 0.0
    f1 = (
        (2 * precision * recall / (precision + recall))
        if (precision + recall) > 0
        else 0.0
    )
    return EvaluationMethodMetrics(
        method="keyword_baseline" if method == "keyword_baseline" else "context_aware",
        tp=tp,
        fp=fp,
        fn=fn,
        precision=round(precision, 2),
        recall=round(recall, 2),
        f1=round(f1, 2),
    )


def _summarize_split(
    split_name: str,
    cases: list[EvaluationExampleResult],
) -> EvaluationSplitSummary:
    base_tp = base_fp = base_fn = 0
    ctx_tp = ctx_fp = ctx_fn = 0

    for item in cases:
        expected = set(item.expected_skills)
        base_pred = set(item.baseline_predicted)
        ctx_pred = set(item.context_predicted)

        base_tp += len(expected & base_pred)
        base_fp += len(base_pred - expected)
        base_fn += len(expected - base_pred)

        ctx_tp += len(expected & ctx_pred)
        ctx_fp += len(ctx_pred - expected)
        ctx_fn += len(expected - ctx_pred)

    return EvaluationSplitSummary(
        split=split_name,  # type: ignore[arg-type]
        example_count=len(cases),
        baseline=compute_micro_metrics("keyword_baseline", base_tp, base_fp, base_fn),
        context_aware=compute_micro_metrics("context_aware", ctx_tp, ctx_fp, ctx_fn),
    )


def run_evaluation() -> EvaluationResponse:
    """Run keyword baseline vs context-aware extractor across all labeled examples."""
    results: list[EvaluationExampleResult] = []
    for case in SYNTHETIC_DATASET:
        expected_list = list(case.expected_skills)
        expected_set = set(expected_list)

        baseline_pred = extract_skills(case.text)
        context_pred, evidence = extract_context_evidence(case.text)

        base_set = set(baseline_pred)
        ctx_set = set(context_pred)

        results.append(
            EvaluationExampleResult(
                example_id=case.example_id,
                split=case.split,  # type: ignore[arg-type]
                category=case.category,
                text=case.text,
                expected_skills=expected_list,
                baseline_predicted=baseline_pred,
                context_predicted=context_pred,
                baseline_fp=[s for s in baseline_pred if s not in expected_set],
                baseline_fn=[s for s in expected_list if s not in base_set],
                context_fp=[s for s in context_pred if s not in expected_set],
                context_fn=[s for s in expected_list if s not in ctx_set],
                evidence=evidence,
                context_is_exact_match=(ctx_set == expected_set),
            )
        )

    dev_cases = [r for r in results if r.split == "development"]
    hold_cases = [r for r in results if r.split == "held_out"]
    failures = [r for r in results if not r.context_is_exact_match]

    splits = [
        _summarize_split("overall", results),
        _summarize_split("development", dev_cases),
        _summarize_split("held_out", hold_cases),
    ]

    return EvaluationResponse(
        dataset_version=DATASET_VERSION,
        total_examples=len(results),
        development_count=len(dev_cases),
        held_out_count=len(hold_cases),
        splits=splits,
        examples=results,
        failure_cases=failures,
        limitations=[
            "Rule-based clause splitting can misclassify multi-clause rhetorical phrases (e.g., 'I used to think I lacked SQL' or 'Never doubted Python').",
            "Skill mentions without duration or depth prove textual evidence only, not proficiency level.",
            "Evaluation covers 28 curated synthetic cases; real resumes contain diverse formatting and domain jargon.",
        ],
        proficiency_note=(
            "Extracted skills represent textual evidence (practical experience, mention only, negated, or ambiguous), "
            "not verified engineering proficiency or years of experience."
        ),
    )
