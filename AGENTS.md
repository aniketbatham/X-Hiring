# AGENTS.md — Coding & Collaboration Guidelines

## Stack & Structure
- Backend entry: `backend/app/main.py` (FastAPI, Pydantic v2, SQLite, PyPDF, `google-genai`, `pytest`).
- Frontend entry: `frontend/src/main.tsx` (React, TypeScript, Vite, Vitest).
- Vite proxies `/api/*` -> `http://127.0.0.1:8000/*` (stripping `/api`). Backend routes are unprefixed.

## Engineering Rules
1. **Single source of truth for scoring:** Keep matching/ranking math in `backend/app/services/matcher.py`. Frontend and AI must never compute or override scores.
2. **Contract discipline:** Keep request/response schemas aligned with `docs/API_CONTRACTS.md` and `backend/app/schemas.py`.
3. **Database safety:** Always use parameterized SQL queries in SQLite. Never store raw resumes in `applications`.
4. **AI reliability:** Use `google-genai` (never deprecated `google-generativeai`). Always guard with timeouts, max 1 transient retry, no retries on auth/model errors, and a clearly labeled deterministic offline fallback.
5. **Privacy & Git hygiene:** Never log API keys or raw resume content. Never commit `.env`, `.venv/`, `node_modules/`, `*.db`, or uploaded files.
6. **Verification:** Run `pytest` and `npm test` + `npm run build` after changes and record exact outputs in `PROGRESS.md`.
