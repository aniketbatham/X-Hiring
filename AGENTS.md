# AGENTS.md — Context & Rules for AI Coding Agents

## 1. Mandatory Reading Order
Before implementing any milestone, read:
1. `AGENTS.md` (this file)
2. `PRD.md`
3. `ARCHITECTURE.md`
4. `PROGRESS.md`
5. `docs/API_CONTRACTS.md`

## 2. Milestone Discipline
- **Implement ONLY the requested milestone.** Do not jump ahead or add unrequested features.
- **No extra frameworks or infrastructure:** Do not add auth, payments, Docker, microservices, or external databases without explicit approval.
- **Update `PROGRESS.md`** after every milestone with exact commands run, test results (passed/failed/skipped), and known limitations.

## 3. Team Collaboration Rules
- Sync with `git pull origin main` before starting work.
- Work on a dedicated feature branch (e.g., `feat/m1-backend`, `feat/m2-frontend`).
- Only edit files within your assigned scope/directory so parallel work does not conflict.
- Never commit `.env`, `.venv/`, `node_modules/`, `*.db`, `backend/data/`, or uploaded files.

## 4. Technical Rules
- **Backend (`backend/`):**
  - Entrypoint: `backend/app/main.py`
  - Unprefixed routes (`/health`, `/match`, `/applications`, etc.).
  - Keep deterministic matching/ranking/evaluation in `backend/app/core/` separate from FastAPI routes and Gemini services.
  - Never log raw resume text or API keys.
  - Use parameterized SQLite queries only.
  - Use `google-genai` (never deprecated `google-generativeai`).
- **Frontend (`frontend/`):**
  - React + TypeScript + Vite on port `5173`.
  - Use relative `/api/...` URLs only; Vite proxy strips `/api` and forwards to `http://127.0.0.1:8000`.
  - Never duplicate scoring logic in TypeScript.
- **Verification:**
  - Backend tests: `python -m pytest -q` (from `backend/` with `.venv` active).
  - Frontend tests & build: `npm test` (non-interactive) and `npm run build` (from `frontend/`).
  - Report only observed command outputs and file paths.
