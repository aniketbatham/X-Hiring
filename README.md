# X Hiring (HireTrack AI)

A local-first career intelligence and job autopilot application for anyone seeking their next role — freshers, career switchers, students, and experienced professionals — built milestone-by-milestone (**M0–M10**) plus an **Independent Challenge Feature** (**Smart Qualification Copilot & Interview Confidence Coach**).

## Features
- **Overview Dashboard & Theme Toggle (M9):** Live API/AI status, tracked application counts, unread Copilot match alerts, Intelligence Lab F1 summary, and Light/Dark mode.
- **Resume Analyzer & PDF Extraction (M1, M2, M4, M6):** Upload a text PDF (`<= 5 MB`, `<= 20 pages`, in-memory only) or paste text to compute deterministic standard or weighted skill coverage (`matched / required * 100`, returning `null`/`insufficient_information` when no recognized skills exist).
- **Gemini Career Advisor (M5):** Contextual recommendations and phased roadmaps via the official `google-genai` SDK with bounded timeouts (`AI_TIMEOUT_SECONDS`), max 1 transient retry, and a clearly labeled deterministic offline fallback.
- **Opportunity Explorer (M6):** Rank 13 clearly labeled fictional demo jobs (`is_demo: true`) using standard or weighted coverage, filter by location/experience/keyword/score, and save to the tracker.
- **Application Tracker (M3):** Persistent SQLite CRUD (`Saved`, `Applied`, `Interviewing`, `Offer`, `Rejected`) with pipeline stage analytics (no raw resumes stored).
- **Career Mission Control (M7):** Bounded 5-role workflow (`Orchestrator`, `Profile Analyst`, `Opportunity Scout`, `Skill Strategist`, `Critic`), typed tool registry with role permissions and call caps (`<= 6` model calls, `<= 10` tool calls, `<= 2` per tool), SQLite persistence, and explicit human **Approve / Reject** before writing applications.
- **Intelligence Lab (M8):** 28 labeled synthetic cases (14 `development` + 14 `held_out`) comparing keyword baseline vs context-aware rules (negation, future intent, ambiguity) with micro Precision, Recall, F1, supporting excerpts, and documented failure cases.
- **Smart Qualification Copilot & Interview Confidence Coach (Independent Feature):** Save your qualification profile, automatically match arriving/simulated opportunities, auto-design a truthful tailored resume draft with in-app notifications and 1-click **Approve & Apply**, and launch company-specific technical interview practice, knowledge boosters, and communication/confidence tips.

## Architecture Summary
- **Backend (`backend/app/main.py`):** FastAPI + Pydantic v2 + SQLite (`backend/data/hiretrack.db`) + PyPDF + `google-genai`. Unprefixed endpoints on `http://127.0.0.1:8000`.
- **Frontend (`frontend/src/main.tsx`):** React + TypeScript + Vite on `http://127.0.0.1:5173`. Calls relative `/api/*` paths; Vite proxy strips `/api` and forwards to `127.0.0.1:8000`.

## Local Setup

### macOS / Linux
**Terminal A — Backend:**
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
cp .env.example .env   # optional: set GEMINI_API_KEY and AI_ENABLED=true, or keep false
python -m pytest -q
python -m uvicorn app.main:app --reload --port 8000
```

**Terminal B — Frontend:**
```bash
cd frontend
npm install
npm test
npm run build
npm run dev
```

### Windows (PowerShell)
**Terminal A — Backend:**
```powershell
cd backend
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

**Terminal B — Frontend:**
```powershell
cd frontend
npm install
npm test
npm run build
npm run dev
```

Open `http://localhost:5173` in Chrome.

## Measured Verification Results
- **Backend pytest (`PYTHONPATH=backend backend/.venv/bin/python -m pytest backend/tests -q`):** `34 passed`
- **Frontend Vitest (`npm --prefix frontend test`):** `13 passed`
- **Frontend Production Build (`npm --prefix frontend run build`):** `tsc -b && vite build` succeeded (`38 modules transformed`)
- **Intelligence Lab Micro F1 (28 synthetic cases):**
  - Overall: Keyword Baseline `86.3%` -> Context-Aware `97.64%`
  - Held-out (14 unseen cases): Keyword Baseline `84.85%` -> Context-Aware `96.43%`

## Known Limitations
- Local single-user SQLite demo (no production authentication, live job scraping, or external job submission).
- PDF extraction handles embedded text only (scanned/image PDFs are rejected with a clear message; OCR is intentionally not implemented).
- Rule-based clause splitting in Intelligence Lab can miss complex rhetorical double-negations (tracked openly in `failure_cases`).
- Live Gemini API execution and interactive browser E2E were not executed against live external quota during offline verification (Gemini calls are covered via mocked unit tests and offline fallback checks).
