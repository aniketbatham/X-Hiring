# Independent Building Challenge Specification (Item 40)

## Feature Name
**Smart Qualification Copilot, Auto-Tailored Resume Queue & Interview Confidence Coach**

## 1. Problem & Target User
College students and early-career job seekers spend hours manually scanning roles, rewriting resume summaries for every application, and feeling anxious before technical interviews because they don't know which gaps interviewers will probe or how to structure confident answers.

## 2. Alternatives Considered
1. **Unattended background auto-submission:** Automatically submitting external job applications without user review. *Rejected* because it violates HireTrack AI's explicit non-goals and M7 human-in-the-loop safety boundaries, and risks inaccurate submissions.
2. **Static generic interview tips page:** Hardcoded generic tips unrelated to the company or skill gaps. *Rejected* because students need targeted preparation tied directly to their matched and missing skills.

## 3. Selected Solution & Why
A **two-part copilot** that keeps human approval and deterministic scoring intact:
1. **Qualification Copilot (`PUT /copilot/profile`, `POST /copilot/scan`, `POST /copilot/notifications/{id}/apply|dismiss`):**
   - Students save their qualification profile once.
   - Backend automatically evaluates opportunities using the single deterministic `compute_match` scorer, builds a truthful **Tailored Resume Draft** (using only verified candidate skills and projects), and surfaces an in-app **Notification** ready for 1-click **Approve & Apply**.
2. **Interview & Confidence Coach (`POST /interview-prep`):**
   - Generates company- and role-specific technical practice questions (covering both strengths and missing-skill gaps), concise knowledge boosters, and STAR/gap-framing communication tips.

## 4. Architecture & Reuse
- Reuses `skills.extract_skills`, `matcher.compute_match`, `opportunities.DEMO_OPPORTUNITIES`, `applications` SQLite table, and `advisor` retry/offline-fallback guardrails.
- Deterministic scoring remains untouched; AI/fallback only assists natural-language guidance.

## 5. Acceptance Criteria & Verification
- Saving a qualification profile extracts canonical skills deterministically and persists across requests.
- Running a scan (including simulated new job drops) generates notifications with tailored resume previews without writing to `applications` before approval.
- Clicking **Approve & Apply** writes idempotently (`status="Applied"`) to `applications`.
- Interview prep returns technical questions, knowledge boosters, and communication tips in offline mode without errors (`backend/tests/test_copilot.py`, `frontend/src/App.test.tsx`).
