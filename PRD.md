# Product Requirements Document — HireTrack AI

## 1. Overview
**HireTrack AI** is a local-first career intelligence application built for college students and early-career professionals. It combines deterministic skill-gap analysis, weighted opportunity ranking, persistent application tracking, validated PDF resume extraction, reliable Gemini career guidance (with offline fallback), bounded multi-agent Career Mission Control, and an Intelligence Lab for evaluating extraction quality.

## 2. Target Users & Problem
- **Users:** College students and early-career job seekers.
- **Problem:** Difficulty identifying which roles fit their current skills, quantifying skill gaps transparently, tracking applications, and planning practical upskilling steps.

## 3. Core Principles
1. **Deterministic calculations in code:** Coverage scores and weighted rankings are computed by pure, testable Python functions—never altered or invented by an LLM.
2. **Honest uncertainty:** When no recognized required skills exist in a job description, matching returns `score: null` and `status: "insufficient_information"` (never `0` or a fabricated score). Coverage is **not** hiring probability.
3. **Human-in-the-loop writes:** Agent workflows cannot persist application records without explicit user approval.
4. **Offline-first reliability:** All core workflows work with `AI_ENABLED=false` via deterministic fallbacks clearly labeled as offline.
5. **Privacy & safety:** Raw resumes are never logged or persisted in SQLite, and uploaded PDFs are processed in memory and discarded.

## 4. Core Features & Milestones (M0–M10)
- **M0:** Product definition, architecture, API contracts, `.gitignore`, context docs.
- **M1:** Deterministic skill vocabulary, boundary-aware extractor, standard coverage API (`GET /health`, `POST /match`).
- **M2:** React + TypeScript + Vite frontend with `/api` proxy, Resume Analyzer UI, Vitest tests.
- **M3:** SQLite application tracker (`GET/POST /applications`, `PATCH/DELETE /applications/{id}`) + stage analytics.
- **M4:** Validated PDF text extraction (`POST /resume/extract`, <= 5 MB, <= 20 pages, no OCR, no retention).
- **M5:** Gemini career advice (`POST /career-advice`) using `google-genai` SDK with bounded timeouts, retry policy, and deterministic offline fallback.
- **M6:** Weighted skill matching + Opportunity Explorer with >= 12 clearly labeled fictional demo jobs.
- **M7:** Career Mission Control (`POST /missions`, approval/rejection endpoints) with 5 bounded roles, typed tool registry, SQLite persistence, and explicit `save_application` approval.
- **M8:** Intelligence Lab (`GET /evaluation/results`) with >= 24 labeled synthetic examples split into development and held-out sets, baseline vs context-aware rules, micro precision/recall/F1, and evidence labels.
- **M9:** Product-quality UI refinement, responsive design tokens, accessibility, and full integration preservation.
- **M10:** Full verification, regression testing, README finalization, and release readiness notes.

## 5. Non-Goals
- Automatic job submissions or external job board scraping
- Production authentication / multi-tenant user accounts
- Payment processing or subscriptions
- OCR for scanned image PDFs
- Microservices, Docker orchestration, or external databases
