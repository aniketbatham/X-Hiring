# Milestones & Acceptance Criteria (M0–M10)

| Milestone | Scope | Key Acceptance Criteria |
| --- | --- | --- |
| **M0** | Product & Architecture Docs | All core docs, contracts, `.gitignore` created; no app code yet. |
| **M1** | Deterministic Matching Backend | `GET /health`, `POST /match`, aliases, boundary-aware extraction, `3/5=60%`, `null` on empty requirements, `0.0` on zero overlap, `pytest` passing. |
| **M2** | Frontend & API Integration | React + Vite (`5173`) proxying `/api` to `127.0.0.1:8000`; Resume Analyzer UI with loading/error/empty/insufficient states; Vitest + `npm run build` passing. |
| **M3** | Persistence & Tracker | SQLite DB (`backend/data/hiretrack.db`), `GET/POST /applications`, `PATCH/DELETE /applications/{id}`, stage analytics, persistence tests. |
| **M4** | PDF Processing | `POST /resume/extract`, <= 5 MB, <= 20 pages, corrupt/encrypted/scanned PDF errors, no upload retention, tests with synthetic PDF. |
| **M5** | Gemini & Reliable AI | `google-genai` SDK, `POST /career-advice`, `backend/.env.example`, ~10s timeout, <= 1 transient retry, deterministic offline fallback, mocked tests. |
| **M6** | Weighted Matching & Explorer | Positive finite weights, weighted coverage, >= 12 labeled demo jobs, `GET /opportunities`, `POST /opportunities/rank`, filters, save to tracker. |
| **M7** | Career Mission Control | 5 roles, typed tool registry, role permissions, bounded calls/timeouts, SQLite mission state, explicit `approve`/`reject` for `save_application`, offline mode. |
| **M8** | Intelligence Lab | >= 24 labeled synthetic cases (dev + held-out), baseline vs context-aware rules (negation/future intent), micro P/R/F1, evidence excerpts, `GET /evaluation/results`. |
| **M9** | Product-Quality UI | Unified design tokens, responsive navigation across all pages, accessibility, preserved backend integrations. |
| **M10** | Verification & Docs | Full backend/frontend test suites, TypeScript & production build, smoke tests, updated `README.md` and `PROGRESS.md`. |
