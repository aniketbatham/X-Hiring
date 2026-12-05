# HireTrack AI — Milestones (M0–M10)

## M0 — Architecture, Algorithm Design & Context Engineering
- **Deliverables:** `PRD.md`, `ARCHITECTURE.md`, `AGENTS.md`, `README.md`, `PROGRESS.md`, `docs/MILESTONES.md`, `docs/API_CONTRACTS.md`, `docs/DECISIONS.md`, `.gitignore`.
- **Acceptance Criteria:** Clear scope, formula, contracts, and non-goals; zero application code.

## M1 — Deterministic Matching & Backend
- **Deliverables:** `backend/app/main.py`, skill vocabulary + aliases, boundary-aware extraction, standard coverage matcher, Pydantic schemas, `backend/requirements.txt`, `pytest` suite.
- **Endpoints:** `GET /health`, `POST /match`.
- **Acceptance Criteria & Tests:** 3/5 = 60.0%; deduplication; case/whitespace normalization; alias resolution; 0% and 100% overlap; empty/unknown requirements return `null` + `insufficient_information`; input length limits; no raw resume logging.

## M2 — Frontend & API Integration
- **Deliverables:** `frontend/` (React + TypeScript + Vite), `/api` proxy stripping prefix to `127.0.0.1:8000`, typed API client, Resume Analyzer page, Vitest tests.
- **Acceptance Criteria & Tests:** Score, matched/missing/required skills displayed from backend; loading, error, empty, and `insufficient_information` states; accessible labels; `npm test` and `npm run build` pass.

## M3 — Persistence & Application Tracking
- **Deliverables:** SQLite persistence (`backend/data/hiretrack.db`, configurable), startup schema init, parameterized CRUD endpoints, React Application Tracker + stage analytics.
- **Endpoints:** `GET /applications`, `POST /applications`, `PATCH /applications/{id}`, `DELETE /applications/{id}`.
- **Acceptance Criteria & Tests:** Validated statuses (`Saved`, `Applied`, `Interviewing`, `Offer`, `Rejected`); persistence across restarts; temporary DB tests; M1/M2 regression tests pass.

## M4 — PDF Processing
- **Deliverables:** `POST /resume/extract` using `pypdf`, synthetic sample PDF, editable extracted text in frontend.
- **Acceptance Criteria & Tests:** Validated PDF content/type, ≤ 5 MB, ≤ 20 pages, clear errors for corrupt/encrypted/empty/scanned PDFs, no OCR, no disk retention, no external AI calls.

## M5 — Gemini & Reliable AI Integration
- **Deliverables:** `google-genai` advisor service, `backend/.env.example`, `POST /career-advice`, React advice panel.
- **Acceptance Criteria & Tests:** Bounded ~10s timeout, max 1 transient retry, no retry on bad credentials/models, deterministic offline fallback clearly labeled, score unchanged, mocked unit tests pass.

## M6 — Weighted Matching & Opportunity Ranking
- **Deliverables:** Weighted coverage formula, contribution explanations, ≥ 12 labeled fictional demo jobs, Opportunity Explorer with filters and save-to-tracker.
- **Endpoints:** Extended `POST /match`, `GET /opportunities`, `POST /opportunities/rank`.
- **Acceptance Criteria & Tests:** Positive finite weights, zero-denominator guard, equal weights match standard score, ranking & tie tests, invalid weight rejection.

## M7 — Career Mission Control & Agentic AI
- **Deliverables:** 5-role bounded orchestrator (Orchestrator, Profile Analyst, Opportunity Scout, Skill Strategist, Critic), typed tool registry, SQLite mission persistence, React Mission Control.
- **Endpoints:** `POST /missions`, `GET /missions/{id}`, `POST /missions/{id}/actions/{action_id}/approve`, `POST /missions/{id}/actions/{action_id}/reject`.
- **Acceptance Criteria & Tests:** Max 6 model calls, max 10 tool calls, ~10s/AI call, 45s overall deadline, offline mode labeled honestly, explicit approval required before `save_application`, idempotent approval.

## M8 — Intelligence Lab, Evaluation & Explainability
- **Deliverables:** ≥ 24 labeled synthetic resume examples (dev/held-out split), keyword baseline vs. context-aware negation/future-intent rules, `GET /evaluation/results`, React Intelligence Lab.
- **Acceptance Criteria & Tests:** Micro Precision/Recall/F1 from actual TP/FP/FN, supporting excerpts & evidence labels, failure case inspector, no fabricated metrics or tuning on held-out set.

## M9 — Google Stitch & Product-Quality UI
- **Deliverables:** `design-reference/` Stitch assets, reusable design tokens/components applied across all pages while preserving all live API integrations.
- **Acceptance Criteria & Tests:** Responsive, accessible UI; no mock production data; full frontend/backend regression tests pass.

## M10 — Testing, Verification & Deployment
- **Deliverables:** Full regression & smoke tests, updated `README.md` with Mac/Windows setup, measured results, and limitations.
- **Acceptance Criteria:** All backend/frontend tests and production build pass; secrets/DBs confirmed gitignored; optional `cloudflared` demo instructions documented.
