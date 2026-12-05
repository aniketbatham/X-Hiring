# HireTrack AI — API Contracts

## Proxy & Routing Convention
- **Backend (`127.0.0.1:8000`):** Exposes **unprefixed** routes (e.g., `/health`, `/match`).
- **Frontend (`127.0.0.1:5173`):** Calls relative `/api/*` URLs (e.g., `/api/match`). Vite's dev proxy strips `/api` before forwarding to `http://127.0.0.1:8000`.

---

## M1: Health & Standard Matching
### `GET /health`
Response `200 OK`:
```json
{ "status": "ok" }
```

### `POST /match`
Request:
```json
{
  "resume_text": "Experienced with Python, SQL, Excel and Tableau.",
  "job_description": "Required skills: Python, SQL, Excel, AWS and Docker."
}
```
Response `200 OK` (known requirements):
```json
{
  "status": "ok",
  "mode": "standard",
  "score": 60.0,
  "matched_skills": ["excel", "python", "sql"],
  "missing_skills": ["aws", "docker"],
  "required_skills": ["aws", "docker", "excel", "python", "sql"],
  "candidate_skills": ["excel", "python", "sql", "tableau"]
}
```
Response `200 OK` (no recognized requirements):
```json
{
  "status": "insufficient_information",
  "mode": "standard",
  "score": null,
  "matched_skills": [],
  "missing_skills": [],
  "required_skills": [],
  "candidate_skills": ["python"]
}
```

---

## M3: Application Tracker
Allowed statuses: `"Saved" | "Applied" | "Interviewing" | "Offer" | "Rejected"`.

- `GET /applications` → `200 OK`: `{ "applications": [...], "analytics": { "total": 0, "by_status": {} } }`
- `POST /applications` → `201 Created`: body `{ "company", "role", "status", "match_score?", "notes?" }`
- `PATCH /applications/{id}` → `200 OK`: partial update of `company`, `role`, `status`, `match_score`, `notes`
- `DELETE /applications/{id}` → `200 OK` / `204 No Content`

---

## M4: PDF Extraction
### `POST /resume/extract`
- `multipart/form-data` with `file` (`.pdf`, ≤ 5 MB, ≤ 20 pages).
- `200 OK`: `{ "filename": "resume.pdf", "page_count": 1, "extracted_text": "..." }`
- `400` / `413` / `422`: Clear error message for invalid type, oversized file, > 20 pages, corrupt, encrypted, or empty/scanned PDF.

---

## M5: Career Advice
### `POST /career-advice`
Request:
```json
{
  "objective": "Become a Data Analyst in 6 months",
  "score": 60.0,
  "matched_skills": ["python", "sql", "excel"],
  "missing_skills": ["aws", "docker"],
  "candidate_context": { "experience_level": "student" }
}
```
Response `200 OK`:
```json
{
  "source": "gemini | offline_fallback",
  "model": "string | null",
  "score": 60.0,
  "recommendations": ["..."],
  "priorities": ["..."],
  "roadmap": [{ "phase": "...", "actions": ["..."] }],
  "fallback_reason": "string | null"
}
```

---

## M6: Weighted Matching & Opportunity Explorer
- `POST /match` adds optional `"mode": "standard" | "weighted"` and `"weights": { "python": 5, ... }` plus `"contributions"` in response.
- `GET /opportunities` → `200 OK`: list of ≥ 12 clearly labeled fictional demo jobs (`is_demo: true`).
- `POST /opportunities/rank` → `200 OK`: ranks demo jobs against `resume_text` + optional `weights` + filters (`location`, `experience`).

---

## M7: Career Mission Control
- `POST /missions` → `200 OK` / `201 Created`: `{ "profile_text", "objective", "preferences?" }` → returns `mission_id`, `execution_mode`, `profile`, `ranked_opportunities`, `skill_gaps`, `roadmap`, `critic_findings`, `activity_events`, `pending_actions`.
- `GET /missions/{id}` → `200 OK`: persisted mission state.
- `POST /missions/{id}/actions/{action_id}/approve` → `200 OK`: executes `save_application` once (idempotent against duplicate approvals).
- `POST /missions/{id}/actions/{action_id}/reject` → `200 OK`: marks action rejected without writing to `applications`.

---

## M8: Intelligence Lab
- `GET /evaluation/results` → `200 OK`: returns `dataset_version`, `splits` (`dev`, `held_out`), per-method micro `precision`, `recall`, `f1`, `tp`, `fp`, `fn`, per-example predictions, supporting excerpts, evidence labels, and failure cases.
