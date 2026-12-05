# HireTrack AI

A local-first career intelligence application for college students and early-career professionals, built milestone-by-milestone (M0–M10).

## Features
- **Resume Analyzer & PDF Extraction:** Upload a text PDF (<= 5 MB, <= 20 pages) or paste text to compute deterministic standard/weighted skill coverage against job descriptions.
- **Application Tracker:** Persistent SQLite-backed CRUD tracker (`Saved`, `Applied`, `Interviewing`, `Offer`, `Rejected`) with stage analytics.
- **Gemini Career Advisor:** Actionable roadmap and priority advice via `google-genai`, with a clearly labeled deterministic offline fallback.
- **Opportunity Explorer:** Rank >= 12 clearly labeled fictional demo roles with standard or weighted matching and filters, and save opportunities directly to the tracker.
- **Career Mission Control:** Bounded 5-role agent workflow (`Orchestrator`, `Profile Analyst`, `Opportunity Scout`, `Skill Strategist`, `Critic`) with explicit human approval before saving applications.
- **Intelligence Lab:** Synthetic benchmark evaluation (>= 24 labeled examples across development and held-out splits) comparing baseline vs context-aware extraction with micro Precision, Recall, F1, and evidence excerpts.

## Local Setup

### Backend (macOS / Linux)
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
cp .env.example .env  # optional: set GEMINI_API_KEY or keep AI_ENABLED=false
python -m pytest -q
python -m uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm test
npm run build
npm run dev
```

Open `http://localhost:5173`.
