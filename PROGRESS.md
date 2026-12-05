# HireTrack AI — Progress Log

## Milestone Status
| Milestone | Title | Status |
|---|---|---|
| M0 | Architecture, algorithm design and context engineering | Completed |
| M1 | Deterministic matching and backend | Completed |
| M2 | Frontend and API integration | Pending |
| M3 | Persistence and application tracking | Pending |
| M4 | PDF processing | Completed |
| M5 | Gemini and reliable AI integration | Completed |
| M6 | Weighted matching and opportunity ranking | Completed |
| M7 | Career Mission Control and agentic AI | Pending |
| M8 | Intelligence Lab, evaluation and explainability | Pending |
| M9 | Google Stitch and product-quality UI | Pending |
| M10 | Testing, verification and deployment | Pending |

---

## M0 — Architecture, algorithm design and context engineering
- **Date:** 2026-12-05
- **Completed:**
  - Initialized Git repository and added `origin` (`https://github.com/aniketbatham/X-Hiring.git`).
  - Created `BRAINSTORM.md` from discovery decisions.
  - Created `PRD.md`, `ARCHITECTURE.md`, `AGENTS.md`, `README.md`, `PROGRESS.md`, `docs/MILESTONES.md`, `docs/API_CONTRACTS.md`, `docs/DECISIONS.md`, and `.gitignore`.
- **Verification:**
  - Verified prerequisites: Python 3.14.7, Node v24.21.0, npm 11.19.0, Git 2.54.0.
  - Confirmed no application code created in M0.
- **Limitations / Open Questions:**
  - Dependency versions in `backend/requirements.txt` and `frontend/package.json` will be pinned/verified during M1 and M2.
  - Live Gemini model availability will be verified in M5 using the installed `google-genai` SDK.
- **Next Step:** Commit M0, push `main` to `origin`, and begin **M1 — Deterministic matching and backend**.

---

## M1 — Deterministic matching and backend
- **Date:** 2026-12-05
- **Branch:** `feat/m1-backend`
- **Completed:**
  - Created modular FastAPI backend in `backend/app/`:
    - [main.py](file:///Users/aniketbatham/Desktop/Workshop_5/backend/app/main.py)
    - [skills.py](file:///Users/aniketbatham/Desktop/Workshop_5/backend/app/core/skills.py) (canonical vocabulary, aliases, boundary-aware regex extraction)
    - [matcher.py](file:///Users/aniketbatham/Desktop/Workshop_5/backend/app/core/matcher.py) (`compute_standard_match` isolated from HTTP/AI)
    - [match.py](file:///Users/aniketbatham/Desktop/Workshop_5/backend/app/schemas/match.py) (Pydantic schemas with 50,000-char limit and blank-text rejection)
    - [health.py](file:///Users/aniketbatham/Desktop/Workshop_5/backend/app/routers/health.py) (`GET /health`) & [match.py](file:///Users/aniketbatham/Desktop/Workshop_5/backend/app/routers/match.py) (`POST /match`)
  - Created `backend/requirements.txt` and `backend/tests/test_match.py`.
- **Commands & Verification:**
  - `cd backend && python3 -m venv .venv && .venv/bin/python -m pip install --upgrade pip && .venv/bin/python -m pip install -r requirements.txt`
  - `cd backend && .venv/bin/python -m pytest -q` → **9 passed** (0 failed, 0 skipped) in 0.15s.
- **Limitations:**
  - Skill extraction is keyword/alias-based in M1; negation and future-intent handling are deferred to M8.
- **Next Step:** Start Uvicorn (`uvicorn app.main:app --reload --port 8000`), verify Swagger `/docs`, commit M1, and integrate with M2 frontend.

---

## M4 — PDF processing
- **Date:** 2026-12-05
- **Branch:** `feat/m4-pdf`
- **Completed:**
  - Ran a `pypdf` spike on a synthetic in-memory PDF to verify embedded text extraction.
  - Updated `backend/requirements.txt` with `pypdf` and `python-multipart`.
  - Added [pdf_extractor.py](file:///Users/aniketbatham/Desktop/Workshop_5/backend/app/services/pdf_extractor.py) (`extract_text_from_pdf`): validates extension/content-type, `%PDF-` signature, 5 MB size cap, 20-page limit, and rejects corrupt, encrypted, or empty/scanned PDFs without OCR, disk retention, or external AI calls.
  - Added [resume.py](file:///Users/aniketbatham/Desktop/Workshop_5/backend/app/schemas/resume.py) (`ResumeExtractResponse`) and [resume.py](file:///Users/aniketbatham/Desktop/Workshop_5/backend/app/routers/resume.py) (`POST /resume/extract`), registered in [main.py](file:///Users/aniketbatham/Desktop/Workshop_5/backend/app/main.py).
  - Created synthetic sample PDF [sample_resume.pdf](file:///Users/aniketbatham/Desktop/Workshop_5/backend/samples/sample_resume.pdf) and comprehensive tests in [test_resume_extract.py](file:///Users/aniketbatham/Desktop/Workshop_5/backend/tests/test_resume_extract.py).
- **Commands & Verification:**
  - `cd backend && .venv/bin/python -m pip install -r requirements.txt` (`pypdf-6.21.4`, `python-multipart-0.0.34`)
  - `cd backend && .venv/bin/python -m pytest -q` → **19 passed** (0 failed, 0 skipped) in 0.26s.
- **Limitations:**
  - Frontend PDF upload UI (`POST /api/resume/extract` populating the editable resume textarea) is deferred until M2/M3 `frontend/` is merged on this repo.
- **Next Step:** Commit M4 and proceed to M5, M6, or M8 (or wire into `frontend/` once merged).

---

## M5 — Gemini and reliable AI integration
- **Date:** 2026-12-05
- **Branch:** `feat/m5-gemini`
- **Completed:**
  - Verified `google-genai==3.7.0` (`client.interactions.create` with structured JSON `response_format` and `store=False`).
  - Added [backend/.env.example](file:///Users/aniketbatham/Desktop/Workshop_5/backend/.env.example) and [config.py](file:///Users/aniketbatham/Desktop/Workshop_5/backend/app/config.py) (`GEMINI_API_KEY`, `GEMINI_MODEL`, `AI_ENABLED`, `AI_TIMEOUT_SECONDS`).
  - Added [advice.py](file:///Users/aniketbatham/Desktop/Workshop_5/backend/app/schemas/advice.py) (`CareerAdviceRequest`, `GeminiAdvicePayload`, `CareerAdviceResponse`), rejecting raw resume keys inside `candidate_context`.
  - Added [advisor.py](file:///Users/aniketbatham/Desktop/Workshop_5/backend/app/services/advisor.py) (`generate_career_advice`, `build_offline_advice`) with ~10s deadline enforcement, max 1 transient retry (`429`/`5xx`/timeout), zero retries on `401`/`403`/`404`, strict structured output validation, deterministic offline fallback, and guaranteed score preservation.
  - Added [advice.py](file:///Users/aniketbatham/Desktop/Workshop_5/backend/app/routers/advice.py) (`POST /career-advice`), wired into [main.py](file:///Users/aniketbatham/Desktop/Workshop_5/backend/app/main.py).
  - Added mocked unit and API tests in [test_advice.py](file:///Users/aniketbatham/Desktop/Workshop_5/backend/tests/test_advice.py).
- **Commands & Verification:**
  - `cd backend && .venv/bin/python -m pip install -r requirements.txt` (`google-genai-3.7.0`)
  - `cd backend && .venv/bin/python -m pytest -q` → **28 passed** (0 failed, 0 skipped) in 1.53s.
  - `git check-ignore -v backend/.env` → ignored by `.gitignore:9`.
- **Limitations:**
  - Live Gemini API call was not run (no key configured in this environment); all Gemini behaviors are verified with mocked SDK calls and deterministic offline fallback.
  - Frontend advice UI panel is deferred until M2/M3 `frontend/` is merged.
- **Next Step:** Commit M5 and proceed to **M6 — Weighted matching and opportunity ranking** or **M8 — Intelligence Lab**.

---

## M6 — Weighted matching and opportunity ranking
- **Date:** 2026-12-05
- **Branch:** `feat/m6-weighted-opportunities`
- **Completed:**
  - Extended [skills.py](file:///Users/aniketbatham/Desktop/Workshop_5/backend/app/core/skills.py) with `canonicalize_skill` and [matcher.py](file:///Users/aniketbatham/Desktop/Workshop_5/backend/app/core/matcher.py) with `compute_weighted_match`, `validate_and_normalize_weights`, and per-skill `SkillContribution` explanations.
  - Extended [match.py](file:///Users/aniketbatham/Desktop/Workshop_5/backend/app/schemas/match.py) and [match.py](file:///Users/aniketbatham/Desktop/Workshop_5/backend/app/routers/match.py) (`POST /match`) with optional `mode` (`standard`/`weighted`), `weights`, and `include_contributions` while preserving M1 standard payloads.
  - Added 14 clearly labeled fictional demo jobs in [opportunities.py](file:///Users/aniketbatham/Desktop/Workshop_5/backend/app/core/opportunities.py) and deterministic ranking/tie-breaking in [ranking.py](file:///Users/aniketbatham/Desktop/Workshop_5/backend/app/core/ranking.py).
  - Added `GET /opportunities` and `POST /opportunities/rank` in [opportunities.py](file:///Users/aniketbatham/Desktop/Workshop_5/backend/app/routers/opportunities.py), wired into [main.py](file:///Users/aniketbatham/Desktop/Workshop_5/backend/app/main.py).
  - Added tests in [test_weighted_and_opportunities.py](file:///Users/aniketbatham/Desktop/Workshop_5/backend/tests/test_weighted_and_opportunities.py).
- **Commands & Verification:**
  - `cd backend && .venv/bin/python -m pytest -q` → **35 passed** (0 failed, 0 skipped) in 1.43s.
- **Limitations:**
  - Frontend Opportunity Explorer UI and save-to-tracker button are deferred until M2/M3 `frontend/` and `/applications` are merged.
- **Next Step:** Commit M6 and proceed to **M7 — Career Mission Control** or **M8 — Intelligence Lab**.
