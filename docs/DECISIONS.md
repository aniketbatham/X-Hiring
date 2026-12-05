# Architecture Decisions — HireTrack AI

1. **Coverage Formula (`matched_required / required`):** Chosen over candidate utilization (`matched / candidate`) and Jaccard because missing job requirements are the primary signal for student upskilling. Explicitly not a hiring probability.
2. **Unprefixed Backend Routes + Vite `/api` Proxy:** Avoids `/api/v1` drift and keeps frontend requests relative (`/api/match`).
3. **Deterministic Core + Optional AI:** All scoring, ranking, and persistence are deterministic. Gemini (`google-genai`) only supplies natural-language guidance and bounded tool reasoning, with an explicit offline fallback.
4. **No Raw Resume Persistence:** SQLite stores application metadata and mission outputs (structured skill summaries), never raw resume blobs or uploaded PDFs.
5. **Explicit Approval for Agent Writes:** Career Mission Control stages `save_application` as a pending action until the user explicitly approves it.
