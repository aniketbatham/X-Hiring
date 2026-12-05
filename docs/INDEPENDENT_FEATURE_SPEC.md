# Independent Building Challenge Specification (Item 40)

## Feature Name
**Smart Qualification Copilot, Auto-Tailored Resume Queue & Interview Confidence Coach**

## 1. Problem & Target User
Job seekers across all experience levels (freshers, career switchers, and experienced professionals) spend hours manually scanning roles, rewriting resume summaries for every application, and feeling anxious before technical interviews because they don't know which gaps interviewers will probe or how to structure confident answers.

## 2. Alternatives Considered
1. **Unattended background auto-submission:** Automatically submitting external job applications without user review. *Rejected* because it violates HireTrack AI's explicit non-goals and M7 human-in-the-loop safety boundaries, and risks inaccurate submissions.
2. **Static generic interview tips page:** Hardcoded generic tips unrelated to the company or skill gaps. *Rejected* because students need targeted preparation tied directly to their matched and missing skills.

## 3. Selected Solution & Why
A **two-part startup copilot** that demonstrates end-to-end automation safely within the local sandboxed tracker while keeping deterministic scoring and M7 human-in-the-loop Mission Control intact:
1. **Qualification Copilot (`PUT /copilot/profile`, `POST /copilot/scan`, `POST /copilot/notifications/{id}/apply|dismiss`):**
   - Students save their qualification profile once and choose **`Full Autopilot`** (default in UI: auto-matches roles, auto-designs a truthful A4-formatted **Tailored Resume Draft**, and automatically records `"Applied"` inside the local SQLite `applications` demo tracker + surfaces notification alerts) or **`Review First`** (stages drafts for 1-click approval).
2. **Interview & Confidence Coach (`POST /interview-prep`):**
   - Quick-loads any auto-applied or tracked company, and generates company- and role-specific technical practice questions with an interactive **Confidence Readiness Meter**, knowledge boosters, and STAR/gap-framing communication tips.

## 4. Architecture & Reuse
- Reuses `skills.extract_skills`, `matcher.compute_match`, `opportunities.DEMO_OPPORTUNITIES`, `applications` SQLite table, and `advisor` retry/offline-fallback guardrails.
- Deterministic scoring remains untouched; AI/fallback only assists natural-language guidance.

## 5. Acceptance Criteria & Verification
- Saving a qualification profile extracts canonical skills deterministically and persists across requests.
- Running a scan (including simulated new job drops) generates notifications with tailored resume previews without writing to `applications` before approval.
- Clicking **Approve & Apply** writes idempotently (`status="Applied"`) to `applications`.
- Interview prep returns technical questions, knowledge boosters, and communication tips in offline mode without errors (`backend/tests/test_copilot.py`, `frontend/src/App.test.tsx`).
