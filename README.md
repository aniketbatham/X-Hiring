# HireTrack AI

A local-first career intelligence application for college students and early-career professionals.

> **Current Status:** Milestone **M0** (Architecture, algorithm design, and context engineering). Application code begins in **M1**.

## Tech Stack
- **Frontend:** React, TypeScript, Vite, Vitest (`frontend/`)
- **Backend:** Python 3.12+ (tested on 3.14), FastAPI, Pydantic, SQLite, PyPDF, `google-genai`, pytest (`backend/`)

## Documentation
- [BRAINSTORM.md](BRAINSTORM.md) — Problem discovery and product decisions
- [PRD.md](PRD.md) — Product requirements, matching formula, and non-goals
- [ARCHITECTURE.md](ARCHITECTURE.md) — System design and directory layout
- [AGENTS.md](AGENTS.md) — Rules for AI coding agents and team collaboration
- [PROGRESS.md](PROGRESS.md) — Milestone progress and verification log
- [docs/MILESTONES.md](docs/MILESTONES.md) — M0–M10 scope, acceptance criteria, and tests
- [docs/API_CONTRACTS.md](docs/API_CONTRACTS.md) — Endpoint contracts and schemas
- [docs/DECISIONS.md](docs/DECISIONS.md) — Architecture Decision Records (ADRs)

## Planned Local Setup (M1+)
### Backend (Terminal A)
**macOS / Linux:**
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pytest -q
python -m uvicorn app.main:app --reload --port 8000
```
**Windows PowerShell:**
```powershell
cd backend
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

### Frontend (Terminal B, M2+)
```bash
cd frontend
npm ci   # or npm install on first setup
npm run dev
```

## Team Git Workflow
1. `git checkout main && git pull origin main`
2. `git checkout -b feat/<milestone-or-area>`
3. Make changes within your assigned scope, run tests, update `PROGRESS.md`
4. Push branch and open a Pull Request to `main`
