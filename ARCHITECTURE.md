# System Architecture — HireTrack AI

## 1. High-Level Topology
- **Frontend (`frontend/`):** React + TypeScript + Vite SPA served on port `5173`. Uses relative `/api/*` requests; Vite dev proxy strips `/api` and forwards to `http://127.0.0.1:8000`. Never duplicates matching math.
- **Backend (`backend/`):** FastAPI + Pydantic service (`backend/app/main.py`) served on port `8000`. Exposes unprefixed routes (`/health`, `/match`, `/applications`, `/resume/extract`, `/career-advice`, `/opportunities`, `/missions`, `/evaluation/results`).
- **Persistence (`SQLite`):** Local database (default `backend/data/hiretrack.db`, configurable via `HIRETRACK_DB_PATH`). Stores `applications` and `missions`/`mission_actions`. Does not store raw resume texts or uploaded PDFs.
- **AI Layer (`google-genai`):** Optional Gemini integration in backend service modules with strict request/overall deadlines (~10s per call, 45s per mission), bounded retries, structured schema validation, and deterministic offline fallback.

## 2. Backend Module Layout
```text
backend/
  app/
    main.py                # FastAPI entrypoint, CORS/router wiring, DB startup init
    config.py              # Environment settings (DB path, AI_ENABLED, GEMINI_MODEL, timeouts)
    db.py                  # SQLite connection helper & parameterized schema initialization
    schemas.py             # Typed Pydantic request/response models
    services/
      skills.py            # Canonical skill vocabulary, aliases, boundary-aware & context-aware extractors
      matcher.py           # Pure standard & weighted coverage math (no HTTP, no AI)
      applications.py      # CRUD & stage analytics queries against SQLite
      pdf_extractor.py     # In-memory PyPDF validation & text extraction (<=5MB, <=20 pages)
      advisor.py           # Gemini career advisor + deterministic offline fallback
      opportunities.py     # >=12 fictional demo jobs + ranking service
      missions.py          # 5-role bounded agent orchestrator, typed tool registry, approvals
      evaluation.py        # >=24 labeled synthetic examples (dev/held-out), P/R/F1 evaluation
  tests/                   # Pytest unit & FastAPI TestClient integration tests
  requirements.txt
  .env.example
```

## 3. Core Matching Formula
- **Standard coverage:**
  `score = len(matched_required) / len(required_skills) * 100`
  - Uses normalized canonical skill sets (case-insensitive, alias-mapped, deduplicated).
  - If `len(required_skills) == 0`: return `score = null` and `status = "insufficient_information"`.
  - If `len(required_skills) > 0` and `len(matched_required) == 0`: return `score = 0.0` and `status = "matched"`.
- **Weighted coverage:**
  `score = sum(w[s] for s in matched_required) / sum(w[s] for s in required_skills) * 100`
  - All weights must be positive finite numbers (`> 0`, finite). Equal weights produce the exact standard coverage score.

## 4. Security & Reliability Boundaries
- Secrets (`GEMINI_API_KEY`) live only in `backend/.env` (gitignored) and are never logged or returned to clients.
- Raw resume text is never logged.
- Agent writes (`save_application`) enter a `pending` state and require explicit user approval before writing to `applications`.
