# API Contracts — HireTrack AI

All backend endpoints are unprefixed on `http://127.0.0.1:8000`. The frontend calls `/api/<route>` and Vite strips `/api`.

## 1. Health (`M1`)
- `GET /health`
  - **200:** `{"status": "ok", "service": "hiretrack-ai", "ai_enabled": boolean}`

## 2. Skill Matching (`M1`, `M6`)
- `POST /match`
  - **Request:**
    ```json
    {
      "resume_text": "string (1..30000 chars)",
      "job_description": "string (1..30000 chars)",
      "weights": {"python": 5, "sql": 3} // optional; positive finite numbers
    }
    ```
  - **200:**
    ```json
    {
      "score": 60.0, // or null when required_skills is empty
      "status": "matched", // or "insufficient_information"
      "mode": "standard", // or "weighted"
      "matched_skills": ["python", "sql", "excel"],
      "missing_skills": ["aws", "docker"],
      "required_skills": ["python", "sql", "excel", "aws", "docker"],
      "candidate_skills": ["python", "sql", "excel", "tableau"],
      "contributions": [
        {"skill": "python", "matched": true, "weight": 1.0, "contribution": 20.0}
      ],
      "explanation": "Matched 3 of 5 recognized required skills (60.0% coverage)."
    }
    ```

## 3. Applications (`M3`)
Allowed statuses: `"Saved"`, `"Applied"`, `"Interviewing"`, `"Offer"`, `"Rejected"`.
- `GET /applications` -> `{"items": [...], "analytics": {"total": int, "by_status": {...}}}`
- `POST /applications` -> `{company, role, status?, match_score?, notes?}` -> **201** application object
- `PATCH /applications/{id}` -> partial `{company?, role?, status?, match_score?, notes?}` -> **200**
- `DELETE /applications/{id}` -> **200** `{"deleted": true, "id": int}`

## 4. PDF Extraction (`M4`)
- `POST /resume/extract` (`multipart/form-data`, field `file`)
  - Validates `.pdf` / `application/pdf` / `%PDF-` header, size `<= 5 MB`, pages `<= 20`.
  - **200:** `{"filename": "resume.pdf", "page_count": 1, "char_count": 412, "extracted_text": "..."}`
  - **400/422:** Clear error for non-PDF, oversized, >20 pages, corrupt, encrypted, or scanned/empty text PDFs.

## 5. Career Advice (`M5`)
- `POST /career-advice`
  - **Request:** `{"objective": str, "score": float | null, "matched_skills": [str], "missing_skills": [str], "candidate_context": str?}`
  - **200:** `{"mode": "gemini" | "offline_fallback", "model": str | null, "summary": str, "recommendations": [str], "priorities": [str], "roadmap": [{"phase": str, "focus": str, "actions": [str]}], "disclaimer": str}`

## 6. Opportunities (`M6`)
- `GET /opportunities` -> list of `>= 12` fictional demo jobs (`is_demo: true`)
- `POST /opportunities/rank` -> `{"resume_text": str, "mode": "standard" | "weighted", "weights"?: dict, "location"?: str, "experience_level"?: str}` -> ranked list with `match` details and explanations.

## 7. Career Mission Control (`M7`)
- `POST /missions` -> `{"profile_text": str, "objective": str, "preferences": {"location"?: str, "experience_level"?: str}}`
  - **200:** Mission object (`mission_id`, `execution_mode`, `profile`, `ranked_opportunities`, `skill_gaps`, `roadmap`, `critic_findings`, `activity`, `pending_actions`, `limits`).
- `GET /missions/{mission_id}` -> persisted mission state
- `POST /missions/{mission_id}/actions/{action_id}/approve` -> idempotent approval that executes `save_application` once.
- `POST /missions/{mission_id}/actions/{action_id}/reject` -> marks pending action rejected without writing to `applications`.

## 8. Intelligence Lab (`M8`)
- `GET /evaluation/results` -> dataset version, split counts (`development`, `held_out`), baseline vs context-aware micro `precision`, `recall`, `f1`, `tp`/`fp`/`fn`, per-example predictions, supporting excerpts, evidence labels, and failure cases.

## 9. Smart Qualification Copilot & Interview Coach (`Independent Feature`)
- `GET /copilot/profile`, `PUT /copilot/profile` -> save student qualification profile & extract canonical skills.
- `GET /copilot/notifications` -> list matched opportunity alerts + tailored resume drafts.
- `POST /copilot/scan` -> match qualification profile against opportunities (including optional `simulated_opportunity` drop), generate truthful tailored resume drafts, and create unread notifications.
- `POST /copilot/notifications/{id}/apply`, `POST /copilot/notifications/{id}/dismiss` -> idempotent 1-click apply (creates `Applied` record in `applications`) or dismiss.
- `POST /interview-prep` -> company- & role-specific technical practice questions, knowledge boosters, and STAR/communication confidence tips (`gemini` or `offline_fallback`).
