# HireTrack AI — Architecture

## 1. System Overview
HireTrack AI is a local-first, two-tier web application:
- **Frontend (`frontend/`):** React + TypeScript + Vite (port `5173`). Uses relative `/api/*` requests; Vite dev proxy strips `/api` and forwards to `http://127.0.0.1:8000`.
- **Backend (`backend/`):** Python + FastAPI + Pydantic (port `8000`, entry `backend/app/main.py`).
- **Storage:** Local SQLite database (default `backend/data/hiretrack.db`) for applications and mission state.
- **AI Integration:** Official `google-genai` SDK in the backend only, with bounded timeouts, at most one retry on transient failures, and a deterministic offline fallback.

```mermaid
flowchart LR
    UI["React + Vite Frontend (:5173)"] -->|"/api/* (proxy strips /api)"| API["FastAPI Backend (:8000)"]
    API --> Core["Deterministic Core (Matching, Ranking, Eval)"]
    API --> PDF["PyPDF Extractor (In-Memory)"]
    API --> DB["SQLite (backend/data/hiretrack.db)"]
    API --> AI["Gemini Advisor / Agents (google-genai)"]
```

## 2. Planned Directory Structure
```text
.
├── BRAINSTORM.md
├── PRD.md
├── ARCHITECTURE.md
├── AGENTS.md
├── PROGRESS.md
├── README.md
├── .gitignore
├── docs/
│   ├── API_CONTRACTS.md
│   ├── DECISIONS.md
│   └── MILESTONES.md
├── design-reference/          # M9 Stitch exports/screenshots
├── backend/                   # M1+
│   ├── requirements.txt
│   ├── .env.example           # M5+
│   ├── data/                  # gitignored local SQLite DB
│   ├── app/
│   │   ├── main.py            # FastAPI entrypoint
│   │   ├── config.py
│   │   ├── schemas/           # Pydantic models
│   │   ├── core/              # Pure deterministic logic (matching, ranking, eval)
│   │   ├── services/          # PDF, SQLite persistence, Gemini, Mission orchestration
│   │   └── routers/           # HTTP route handlers
│   └── tests/                 # pytest suite
└── frontend/                  # M2+
    ├── package.json
    ├── vite.config.ts         # /api proxy -> http://127.0.0.1:8000
    ├── src/
    │   ├── api/               # Typed API client
    │   ├── components/
    │   ├── pages/
    │   └── test/              # Vitest suite
```

## 3. Architectural Principles
1. **Strict Separation of Concerns:**
   - Deterministic algorithms (`backend/app/core/`) have zero HTTP or LLM dependencies.
   - Frontend never duplicates scoring or ranking logic.
   - Gemini never computes or modifies match scores.
2. **Reliability & Bounded AI:**
   - All Gemini calls respect `AI_TIMEOUT_SECONDS` (~10s), bounded retries (max 1 transient retry), and fall back cleanly to deterministic offline logic when `AI_ENABLED=false` or on error.
   - Multi-agent missions (M7) enforce hard caps: max 6 model calls, max 10 tool calls, ~10s per AI call, 45s overall deadline, and explicit user approval for any write action (`save_application`).
3. **Privacy & Security Boundaries:**
   - Never log `GEMINI_API_KEY` or raw resume text.
   - PDF uploads are validated (magic bytes/type, ≤ 5 MB, ≤ 20 pages), processed in memory, and never retained on disk or sent to external AI.
   - All SQLite queries use parameterized SQL.
