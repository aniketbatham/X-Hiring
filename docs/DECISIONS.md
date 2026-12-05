# HireTrack AI — Architecture Decision Records (ADRs)

## ADR-001: Job Coverage Formula over Candidate Utilization or Jaccard
- **Decision:** Use `unique matched required skills / unique required skills * 100`.
- **Rationale:** Missing job requirements matter most to applicants. Candidate utilization (3/4 = 75%) ignores missing requirements, and Jaccard (3/6 = 50%) penalizes extra candidate skills. Empty recognized requirements return `null` (`insufficient_information`) rather than `0`.

## ADR-002: Local-First Monolith (FastAPI + SQLite + React/Vite)
- **Decision:** Keep a single FastAPI backend, single SQLite file (`backend/data/hiretrack.db`), and React + TypeScript + Vite frontend.
- **Rationale:** Minimizes setup friction, avoids Docker/external DB dependencies, and keeps all business logic testable offline.

## ADR-003: Relative `/api` Proxy Stripping Prefix
- **Decision:** Frontend calls `/api/<endpoint>`; Vite dev server strips `/api` and proxies to `http://127.0.0.1:8000`.
- **Rationale:** Avoids hardcoded hostnames/CORS complexity in development and keeps backend routes clean and unprefixed.

## ADR-004: Deterministic Scoring Isolated from Gemini (`google-genai`)
- **Decision:** Keep all skill extraction, matching, and ranking deterministic in `backend/app/core/`. Use `google-genai` only for contextual career advice and bounded agent reasoning, with a clearly labeled offline fallback.
- **Rationale:** Ensures reproducible, auditable scores even when API quota is exhausted or `AI_ENABLED=false`.

## ADR-005: Bounded Multi-Agent Mission Control with Human-in-the-Loop Writes
- **Decision:** Cap missions at 6 model calls, 10 tool calls, ~10s per AI call, and 45s overall. Require explicit `approve`/`reject` endpoints before writing to `applications`.
- **Rationale:** Prevents runaway token/latency costs and unauthorized database mutations.

## ADR-006: Dev/Held-Out Split for Intelligence Lab Evaluation
- **Decision:** Split the ≥ 24 labeled synthetic resume examples into development and held-out sets before tuning context-aware rules.
- **Rationale:** Prevents overfitting and ensures honest micro Precision, Recall, and F1 reporting.
