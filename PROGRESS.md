# HireTrack AI — Progress Log

## M0 — Architecture, Algorithm Design & Context Engineering
- **Status:** Completed
- **Artifacts created:** `BRAINSTORM.md`, `PRD.md`, `ARCHITECTURE.md`, `AGENTS.md`, `README.md`, `PROGRESS.md`, `docs/MILESTONES.md`, `docs/API_CONTRACTS.md`, `docs/DECISIONS.md`, `.gitignore`.
- **Verification:** Reviewed scope, core coverage formula (`unique matched required / unique required * 100`), unprefixed backend routes with Vite `/api` proxy, and non-goals. No application code written in M0.
- **Next step:** M1 — Deterministic matching backend (`backend/app/main.py`, skill extractor, coverage matcher, `GET /health`, `POST /match`, `pytest`).

## M1 — Deterministic Matching & Backend
- **Status:** Completed
- **Artifacts created:** `backend/requirements.txt`, `backend/app/main.py`, `backend/app/config.py`, `backend/app/schemas.py`, `backend/app/services/skills.py`, `backend/app/services/matcher.py`, `backend/tests/test_matching.py`.
- **Verification:** `PYTHONPATH=backend backend/.venv/bin/python -m pytest backend/tests -q` -> `8 passed` (3/5=60%, duplicates/case/aliases, zero/full overlap, empty recognized requirements returning `null`/`insufficient_information`, invalid input `422`, boundary awareness including sentence-ending punctuation).
- **Next step:** M2 — React + TypeScript + Vite frontend with `/api` proxy and Vitest.

## M2 — Frontend & API Integration
- **Status:** Completed
- **Artifacts created:** `frontend/package.json`, `frontend/package-lock.json`, `frontend/vite.config.ts`, `frontend/tsconfig.json`, `frontend/index.html`, `frontend/src/main.tsx`, `frontend/src/App.tsx`, `frontend/src/api.ts`, `frontend/src/types.ts`, `frontend/src/index.css`, `frontend/src/setupTests.ts`, `frontend/src/App.test.tsx`.
- **Verification:** `npm --prefix frontend test` -> `3 passed` (validation, `/api/match` score/skill pills, `insufficient_information` + error state); `npm --prefix frontend run build` -> `tsc -b && vite build` succeeded in 255ms.
- **Next step:** M3 — Persistent SQLite application tracking (`GET/POST /applications`, `PATCH/DELETE /applications/{id}`) and React Application Tracker view.

## M3 — Persistence & Application Tracking
- **Status:** Completed
- **Artifacts created/updated:** `backend/app/db.py`, `backend/app/services/applications.py`, `backend/app/schemas.py`, `backend/app/main.py`, `backend/tests/test_applications.py`, `frontend/src/components/ApplicationTracker.tsx`, `frontend/src/api.ts`, `frontend/src/types.ts`, `frontend/src/App.tsx`, `frontend/src/App.test.tsx`.
- **Verification:** `PYTHONPATH=backend backend/.venv/bin/python -m pytest backend/tests -q` -> `10 passed` (includes SQLite persistence across simulated restart and 404/422 guards); `npm --prefix frontend test` -> `4 passed`; `npm --prefix frontend run build` -> succeeded.
- **Next step:** M4 — Validated PDF processing (`POST /resume/extract` with PyPDF, <= 5 MB, <= 20 pages, no upload retention).

## M4 — PDF Processing
- **Status:** Completed
- **Artifacts created/updated:** `backend/requirements.txt`, `backend/app/services/pdf_extractor.py`, `backend/app/schemas.py`, `backend/app/main.py`, `backend/samples/sample_resume.pdf`, `backend/tests/test_pdf.py`, `frontend/src/types.ts`, `frontend/src/api.ts`, `frontend/src/App.tsx`, `frontend/src/App.test.tsx`.
- **Verification:** `PYTHONPATH=backend backend/.venv/bin/python -m pytest backend/tests -q` -> `14 passed` (synthetic PDF extraction, non-PDF/corrupt/oversized/>20 pages/encrypted/scanned PDF rejections); `npm --prefix frontend test` -> `5 passed`; `npm --prefix frontend run build` -> succeeded.
- **Next step:** M5 — Gemini career advice (`google-genai` SDK) with bounded timeouts, single transient retry, and deterministic offline fallback.

## M5 — Gemini & Reliable AI Integration
- **Status:** Completed
- **Artifacts created/updated:** `backend/requirements.txt`, `backend/.env.example`, `backend/app/config.py`, `backend/app/schemas.py`, `backend/app/services/advisor.py`, `backend/app/main.py`, `backend/tests/test_advisor.py`, `frontend/src/types.ts`, `frontend/src/api.ts`, `frontend/src/App.tsx`, `frontend/src/App.test.tsx`.
- **Verification:** `PYTHONPATH=backend backend/.venv/bin/python -m pytest backend/tests -q` -> `19 passed` (mocked Gemini success, transient retry, no retry on auth/model errors, invalid JSON fallback, `AI_ENABLED=false` offline fallback); `npm --prefix frontend test` -> `6 passed`; `npm --prefix frontend run build` -> succeeded; `git check-ignore backend/.env` confirmed ignored.
- **Next step:** M6 — Weighted matching and Opportunity Explorer (>= 12 clearly labeled fictional demo jobs, ranking, filters, save to tracker).

## M6 — Weighted Matching & Opportunity Ranking
- **Status:** Completed
- **Artifacts created/updated:** `backend/app/services/opportunities.py`, `backend/app/schemas.py`, `backend/app/main.py`, `backend/tests/test_opportunities.py`, `frontend/src/components/OpportunityExplorer.tsx`, `frontend/src/types.ts`, `frontend/src/api.ts`, `frontend/src/App.tsx`, `frontend/src/App.test.tsx`.
- **Verification:** `PYTHONPATH=backend backend/.venv/bin/python -m pytest backend/tests -q` -> `24 passed` (`5/3/2` weighted math, equal weights parity, 422 on invalid weights, 13 labeled fictional demo jobs, ranking & filters); `npm --prefix frontend test` -> `7 passed`; `npm --prefix frontend run build` -> succeeded.
- **Next step:** M7 — Career Mission Control (5 bounded roles, typed tool registry, SQLite mission state, explicit approve/reject for `save_application`).

## M7 — Career Mission Control & Agentic AI
- **Status:** Completed
- **Artifacts created/updated:** `backend/app/db.py`, `backend/app/schemas.py`, `backend/app/services/missions.py`, `backend/app/main.py`, `backend/tests/test_missions.py`, `frontend/src/components/MissionControl.tsx`, `frontend/src/types.ts`, `frontend/src/api.ts`, `frontend/src/App.tsx`, `frontend/src/App.test.tsx`.
- **Verification:** `PYTHONPATH=backend backend/.venv/bin/python -m pytest backend/tests -q` -> `27 passed` (offline mission, idempotent approve, reject without DB write, role permission enforcement, per-tool call cap, failed tool & timeout handling, mocked Gemini-assisted mission); `npm --prefix frontend test` -> `8 passed`; `npm --prefix frontend run build` -> succeeded.
- **Next step:** M8 — Intelligence Lab & evaluation (`>= 24` labeled synthetic cases, dev/held-out split, baseline vs context-aware extraction, micro P/R/F1).

## M8 — Intelligence Lab, Evaluation & Explainability
- **Status:** Completed
- **Artifacts created/updated:** `backend/app/schemas.py`, `backend/app/services/evaluation.py`, `backend/app/main.py`, `backend/tests/test_evaluation.py`, `frontend/src/components/IntelligenceLab.tsx`, `frontend/src/types.ts`, `frontend/src/api.ts`, `frontend/src/App.tsx`, `frontend/src/App.test.tsx`.
- **Verification:** `PYTHONPATH=backend backend/.venv/bin/python -m pytest backend/tests -q` -> `31 passed` (28 synthetic cases across 14 dev + 14 held-out, manual 75/60/66.7 math check, negation/future-intent evidence labels, genuine failure cases preserved); `npm --prefix frontend test` -> `9 passed`; `npm --prefix frontend run build` -> succeeded.
- **Next step:** Independent Feature — Smart Qualification Copilot (auto-tailored resume drafts + notification feed + 1-click approve & apply) and Company-Specific Interview & Confidence Coach.

## Independent Feature — Smart Qualification Copilot & Interview Confidence Coach
- **Status:** Completed
- **Artifacts created/updated:** `backend/app/db.py`, `backend/app/schemas.py`, `backend/app/services/copilot.py`, `backend/app/main.py`, `backend/tests/test_copilot.py`, `frontend/src/components/SmartCopilot.tsx`, `frontend/src/components/InterviewCoach.tsx`, `docs/INDEPENDENT_FEATURE_SPEC.md`, `docs/API_CONTRACTS.md`.
- **Verification:** Covered in `backend/tests/test_copilot.py` (profile save, scan with simulated opportunity drop, tailored resume draft, idempotent apply, offline interview prep) and `frontend/src/App.test.tsx`.

## M9 & M10 — Product-Quality UI, Verification & Documentation
- **Status:** Completed
- **Artifacts created/updated:** `frontend/src/components/OverviewDashboard.tsx`, `frontend/src/index.css` (light/dark design tokens, notification badge, responsive layout), `frontend/src/App.tsx`, `README.md`, `PROGRESS.md`.
- **Verification (exact post-final-edit outputs):**
  - `PYTHONPATH=backend backend/.venv/bin/python -m pytest backend/tests -q` -> `33 passed, 3 warnings in 0.53s`
  - `npm --prefix frontend test` -> `11 passed` (`src/App.test.tsx`, 11/11)
  - `npm --prefix frontend run build` -> `tsc -b && vite build` succeeded (`38 modules transformed`, `267ms`)
  - API smoke script (`AI_ENABLED=false`, temp SQLite DB) -> `health ok`, `match_std 60.0`, `match_weighted 80.0`, `match_insufficient None`, `pdf 1 page / 88 chars`, `13 demo opps`, `eval overall 86.3 -> 97.64`, `eval held_out 84.85 -> 96.43`, `copilot 2 notifications`, `interview-prep 3+ technical questions`.
- **Not run / Limitations:** Live Gemini API quota call and headless browser E2E not run; all AI paths verified via mocked tests and deterministic offline fallback.

## Startup Autopilot & SaaS UI Upgrade
- **Status:** Completed
- **Artifacts updated:** `backend/app/db.py`, `backend/app/schemas.py`, `backend/app/services/copilot.py`, `backend/tests/test_copilot.py`, `frontend/src/types.ts`, `frontend/src/index.css`, `frontend/src/App.tsx`, `frontend/src/components/SmartCopilot.tsx`, `frontend/src/components/InterviewCoach.tsx`, `frontend/src/App.test.tsx`.
- **Verification:** `PYTHONPATH=backend backend/.venv/bin/python -m pytest backend/tests -q` -> `34 passed`; `npm --prefix frontend test` -> `12 passed`; `npm --prefix frontend run build` -> `tsc -b && vite build` succeeded (`287ms`).

## Editorial Showcase Redesign (Reference Video Aesthetic)
- **Status:** Completed
- **Artifacts updated:** `frontend/index.html`, `frontend/src/index.css`, `frontend/src/components/OverviewDashboard.tsx`, `frontend/src/App.tsx`, `frontend/src/App.test.tsx`.
- **Verification:** `PYTHONPATH=backend backend/.venv/bin/python -m pytest backend/tests -q` -> `34 passed`; `npm --prefix frontend test` -> `13 passed`; `npm --prefix frontend run build` -> `tsc -b && vite build` succeeded (`279ms`).

## Post-M10 Upgrade — Gemini SDK 3.7.0 Interactions API & Mac/Mobile App Packaging
- **Status:** Completed
- **Artifacts created/updated:** `backend/requirements.txt` (`google-genai>=3.5.0`, `3.7.0`), `backend/app/services/gemini_client.py`, `backend/app/main.py` (`/api/*` middleware + static `frontend/dist` + PWA), `frontend/public/*`, `scripts/start_app.sh`, `scripts/install_mac_app.sh`, `Launch HireTrack AI.command`, `backend/tests/test_app_bundle.py`.
- **Verification:** `cd frontend && npm test && npm run build` -> `13 passed`, `vite build` (`301ms`); `cd backend && .venv/bin/python -m pytest -q` -> `37 passed, 1 warning in 0.42s`.

## Native Xcode Multiplatform App (macOS + iOS)
- **Status:** Completed
- **Artifacts created/updated:** `apple/HireTrackAI.xcodeproj/project.pbxproj`, `apple/HireTrackAI.xcodeproj/xcshareddata/xcschemes/HireTrackAI-macOS.xcscheme`, `apple/HireTrackAI.xcodeproj/xcshareddata/xcschemes/HireTrackAI-iOS.xcscheme`, `apple/Shared/HireTrackAIApp.swift`, `apple/Shared/ContentView.swift`, `apple/Shared/WebView.swift`, `apple/Shared/ServerManager.swift`, `apple/macOS/Info.plist`, `apple/iOS/Info.plist`, `scripts/install_mac_app.sh`, `.gitignore`.
- **Verification:**
  - `xcodebuild -project apple/HireTrackAI.xcodeproj -scheme HireTrackAI-macOS -configuration Release build` -> `** BUILD SUCCEEDED **`
  - `xcodebuild -project apple/HireTrackAI.xcodeproj -scheme HireTrackAI-iOS -configuration Debug -destination 'generic/platform=iOS Simulator' build` -> `** BUILD SUCCEEDED **`


### Profile System & Per-User Backend Isolation (2026-12-05)
- Added `users` and `user_qualification_profiles` tables plus `user_id` isolation on `applications`, `missions`, and `copilot_notifications` in `backend/app/db.py`.
- Added PBKDF2 password hashing, HMAC-SHA256 bearer tokens, and profile endpoints (`/auth/register`, `/auth/login`, `/auth/demo`, `/profile`) in `backend/app/services/profiles.py` and `backend/app/main.py`.
- Added `frontend/src/components/ProfileHub.tsx`, header profile pill/avatar, and Bearer token wiring in `frontend/src/api.ts`.
- Verification:
  - `cd backend && .venv/bin/python -m pytest -v` -> `38 passed, 1 warning in 0.49s`
  - `cd frontend && npm test && npm run build` -> `14 passed (14)` (`src/App.test.tsx`), `vite build` succeeded (`299ms`)

### X-MILE Style AI Assistant Chatbot (2026-12-05)
- Added `POST /chat` endpoint and `backend/app/services/chatbot.py` (`google-genai` + bounded retry + deterministic offline fallback + profile-aware context).
- Added `frontend/src/components/XHiringChatbot.tsx` mirroring the X-MILE floating `X` launcher, expandable quick actions, `410x580` chat dialog, quick-navigation `DETAILS` bar, welcome bubble + `Read aloud` (`speechSynthesis`), 4 quick-prompt suggestions, typing indicator, voice input (`SpeechRecognition`), and `Enter`/`Shift+Enter` composer.
- Verification:
  - `cd backend && .venv/bin/python -m pytest -v` -> `39 passed, 1 warning in 0.47s`
  - `cd frontend && npm test && npm run build` -> `15 passed (15)` (`src/App.test.tsx`), `vite build` succeeded (`325ms`)

### Real OpenRouter AI Integration (2026-12-05)
- Added OpenRouter support (`OPENROUTER_API_KEY`, `OPENROUTER_MODEL=google/gemini-4-neon`, `AI_ENABLED=true`) in `backend/app/config.py`, `backend/app/services/gemini_client.py`, and `backend/app/services/chatbot.py` with bounded timeouts, single transient retry, JSON-fence stripping, and deterministic offline fallback.
- Stored `OPENROUTER_API_KEY` securely in gitignored `backend/.env` locally and as an encrypted Vercel environment variable on `x-hiring`.
- Verification:
  - `cd backend && .venv/bin/python -m pytest -v` -> `40 passed, 1 warning in 0.45s`
  - `cd frontend && npm test && npm run build` -> `15 passed (15)` (`src/App.test.tsx`), `vite build` succeeded (`315ms`)

### Merge 5-Card Interactive Hero Deck, Step 1 Autopilot Filters, Clean A4 Sheet & Clickable Tracker with Origin Main (2026-12-05)
- Merged all Editorial UI design, 5-card flippable interactive Hero deck (`OverviewDashboard.tsx`, `index.css`), Smart Copilot two-card editorial layout + Step 1 precision filters (`preferred_experience_level`, `priority_companies`, threshold presets, priority auto-upgrade) + clean A4 resume sheet + markdown toggle (`SmartCopilot.tsx`, `copilot.py`), clickable Application Tracker company detail lookup (`ApplicationTracker.tsx`, `GET /applications/{id}/detail`), and `InterviewCoach` company overview header cleanly with `origin/main`'s per-user isolation, `ProfileHub`, `XHiringChatbot`, `OpenRouter` / Gemini client, PWA, and Xcode bundle.
- Added in-memory `localStorage` fallback in `frontend/src/setupTests.ts` for Node 25 jsdom stability during Vitest runs.
- Verification:
  - `npm --prefix frontend test` -> `16 passed` (`src/App.test.tsx`, 16/16)
  - `npm --prefix frontend run build` -> `tsc -b && vite build` succeeded (`40 modules transformed`, `308ms`)
  - `PYTHONPATH=backend backend/.venv/bin/python -m pytest backend/tests -q` -> `42 passed, 3 warnings in 0.67s`

### Supabase Backend Integration (2026-12-06)
- Created `public` schema tables (`users`, `applications`, `missions`, `mission_actions`, `qualification_profiles`, `user_qualification_profiles`, `copilot_notifications`) with RLS enabled in Supabase project `X-Hiring` (`edhoxpmeafhupdumazfb`) via migration `init_x_hiring_schema`.
- Deployed `x-hiring-db` Edge Function on Supabase and wired `_SupabaseBridgeConnection` + `_PostgresConnectionWrapper` in `backend/app/db.py` & `backend/app/config.py`.
- Configured `SUPABASE_DB_BRIDGE_URL` and encrypted `SUPABASE_DB_BRIDGE_SECRET` in local `backend/.env` and Vercel project env vars.
- Verification:
  - `cd backend && .venv/bin/python -m pytest -q` -> `42 passed`
  - Live `POST /auth/demo` & `GET /profile` against Supabase `X-Hiring` -> `200 OK` (`id=2`, `alex.chen@xhiring.dev`)
