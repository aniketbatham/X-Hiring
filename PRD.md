# HireTrack AI — Product Requirements Document (PRD)

## 1. Overview
**HireTrack AI** is a local-first career intelligence application designed for college students and early-career professionals. It helps users evaluate how well their resume matches target roles, identify concrete skill gaps, track applications, explore ranked opportunities, get reliable AI career advice, run bounded multi-agent career missions, and inspect skill-extraction accuracy.

## 2. Target Users & Problem
- **Target Users:** College students and early-career professionals.
- **Core Problem:** Difficulty identifying suitable career opportunities and understanding concrete skill gaps.
- **Selected Solution:** An integrated, local-first career intelligence application combining deterministic skill matching, application tracking, opportunity ranking, and bounded AI guidance.
- **Success Metrics:**
  - Time to shortlist relevant opportunities
  - Relevance of ranked opportunities
  - Skill identification accuracy (measured via Precision, Recall, F1 in Intelligence Lab)
  - Usefulness and actionability of suggested next steps

## 3. Core Matching Definition & Guardrails
- **Formula (Standard Coverage):**
  $$\text{Score} = \frac{|\text{Unique Matched Required Skills}|}{|\text{Unique Required Skills}|} \times 100$$
  - Example: 3 matched out of 5 required skills = `60.0%`.
  - **Unknown / Empty Requirements:** If zero recognized skills are found in the job description, return `score: null` and `status: "insufficient_information"` (never `0`).
  - **Zero Overlap:** If recognized required skills exist (> 0) and none match, return `score: 0.0`.
- **Weighted Coverage (M6):**
  $$\text{Weighted Score} = \frac{\sum_{s \in \text{Matched}} w_s}{\sum_{s \in \text{Required}} w_s} \times 100$$
  - Positive, finite weights only; equal weights reproduce standard coverage.
- **Guardrail:** The score measures **skill requirement coverage**, **not** hiring probability.

## 4. Feature Scope (M0–M10)
1. **Resume Analyzer (M1, M2, M4, M6):**
   - Paste resume text or upload a text-based PDF (max 5 MB, 20 pages; no OCR; no retained uploads).
   - Compare against a job description in Standard or Weighted mode.
   - Display compatibility score, matched skills, missing skills, required skills, and contribution explanations.
2. **Application Tracker (M3):**
   - Persistent SQLite-backed CRUD (`Saved`, `Applied`, `Interviewing`, `Offer`, `Rejected`), optional `match_score`, notes, timestamps, and stage analytics.
3. **Gemini Career Advice (M5):**
   - Contextual recommendations, priorities, and roadmap via `google-genai` using minimal structured context (never raw resumes).
   - Deterministic offline fallback clearly labeled; AI cannot alter numeric match scores.
4. **Opportunity Explorer (M6):**
   - At least 12 clearly labeled fictional demo jobs ranked using existing matching services, with filters and one-click save to Application Tracker.
5. **Career Mission Control (M7):**
   - Bounded multi-agent workflow (Orchestrator, Profile Analyst, Opportunity Scout, Skill Strategist, Critic) with typed tool registry, role permissions, SQLite persistence, offline deterministic mode, and explicit human approval/rejection before saving applications.
6. **Intelligence Lab (M8):**
   - Evaluation suite with ≥ 24 labeled synthetic resume examples split into development and held-out sets.
   - Compares keyword baseline vs. context-aware rules (negation, future intent) using micro Precision, Recall, and F1, with supporting evidence excerpts and failure case inspection.
7. **Product-Quality UI & Verification (M9, M10):**
   - Consistent design system inspired by Google Stitch reference, full regression verification, and documentation.

## 5. Non-Goals
- Production user authentication or multi-tenant isolation
- Payments or billing
- Automatic job submissions or live web scraping
- OCR for scanned PDFs
- Docker, microservices, or external managed databases
- Extra frameworks beyond the approved stack without explicit approval
