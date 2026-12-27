# AI-Powered Recruitment & Hiring Automation Platform

A working prototype of a Virtual AI HR Recruiter, built for the Trialshopy
one-day technical assignment by **Komal Jangra**.

It automates: job description creation from plain language, resume screening
with explainable matching scores, candidate tracking, AI interview questions
and evaluation, and an admin overview. **The AI only recommends — the final
hiring decision always stays with HR.**

## Modules

1. **AI HR Assistant** — type a hiring need in plain language
   (e.g. *"We need 2 Assistant Professors in Computer Science with a Master's
   degree and 2 years of teaching experience"*) and get a structured JD:
   title, openings, skills, experience, education, location, responsibilities.
2. **Resume Screening** — upload candidate resumes (PDF). The system extracts
   name, email, phone, skills, education and experience, compares them with
   the JD and produces a match score with clear reasons. Candidates are
   grouped as **Shortlisted / Under Review / Not Shortlisted**.
3. **Candidate Dashboard** — all candidate profiles with screening results;
   HR can update application status (Applied / Interview / Selected / Rejected).
4. **AI Interview** — questions generated from the JD, candidates answer in
   text, and the system produces an evaluation report (score, strengths, gaps).
   Evaluation uses job-related criteria only — no facial, accent or emotion
   analysis.
5. **Admin Dashboard** — all jobs and applicants in one place, pipeline
   statistics, and approve/reject controls for AI recommendations.

## Tech stack and why

| Layer | Choice | Why |
|---|---|---|
| Backend | Python + FastAPI | Suggested stack; fast to build, automatic API docs |
| Frontend | HTML + Tailwind CSS (CDN) + vanilla JS | One-day prototype: no build step, served directly by FastAPI. React/Next.js would be the production choice. |
| Database | SQLite | Zero setup, file-based; schema is portable to PostgreSQL |
| Resume parsing | pypdf | Pure-Python PDF text extraction |
| AI | Optional OpenAI/Claude API + rule-based fallback | See below |

## AI integration

- If `OPENAI_API_KEY` or `ANTHROPIC_API_KEY` is set in the environment, the
  LLM is used to enrich JD responsibilities, interview questions and is
  available for evaluation.
- **Without any key, everything still works** through a transparent
  rule-based engine (`backend/ai_engine.py`): pattern parsing of the hiring
  need, a curated skill dictionary, and explainable scoring. This keeps the
  demo reliable and the logic auditable.
- **Scoring (out of 100):** skills match 60 + experience 20 + education 20.
  Score ≥ 70 → Shortlisted, 45–69 → Under Review, below 45 → Not Shortlisted.
  Every score ships with matched skills, missing skills and per-factor notes.
- **Interview evaluation (out of 100):** skill relevance of answers 60 +
  answer depth 40, with strengths and gaps listed.

## Setup and run

```bash
cd app
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn backend.main:app --reload
```

Open http://127.0.0.1:8000 — a demo job and three sample candidates are
seeded automatically on first run, so the dashboards are not empty.
Interactive API docs: http://127.0.0.1:8000/docs

Optional LLM key (see `.env.example`):

```bash
export OPENAI_API_KEY=sk-...        # or ANTHROPIC_API_KEY=sk-ant-...
```

## Tests

```bash
pip install httpx reportlab   # test-only dependencies
python smoke_test.py
```

The smoke test exercises every module end to end: JD generation from the
assignment's example sentence, PDF resume upload and screening, status
update, interview questions + evaluation, and the admin overview.

## Project structure

```
app/
├── backend/
│   ├── main.py           # FastAPI endpoints, serves the frontend
│   ├── ai_engine.py      # JD parsing, scoring, questions, evaluation, LLM layer
│   ├── resume_parser.py  # PDF text extraction + field parsing
│   ├── database.py       # SQLite schema and helpers
│   └── seed.py           # demo job + sample candidates
├── frontend/
│   └── index.html        # single-page UI, 5 module tabs
├── smoke_test.py
├── requirements.txt
├── README.md
└── EXPLAIN.md            # walkthrough notes for the review discussion
```

## Database schema

- **jobs** — id, title, openings, skills (JSON), experience_years, education,
  location, responsibilities (JSON), source_text, created_at
- **candidates** — id, job_id (FK), name, email, phone, skills (JSON),
  education, experience_years, resume_text, match_score, screening_status,
  reasons (JSON), application_status, hr_decision, created_at
- **interviews** — id, candidate_id (FK), job_id (FK), questions (JSON),
  answers (JSON), score, report (JSON), created_at

## Assumptions and limitations

- Skill detection uses a curated dictionary (~50 skills); a production system
  would use a skills taxonomy / embeddings for semantic matching.
- Name and experience extraction from resumes is heuristic; unusual resume
  layouts may parse imperfectly. Scanned-image PDFs need OCR (not included).
- Interview answers are text-only in this prototype; voice input and
  scheduling/calendar integration are future work.
- No authentication/roles yet; single HR user assumed.
- The rule-based fallback is intentionally simple and explainable; with an
  LLM key configured, JD text and questions become richer.
- SQLite suits a prototype; PostgreSQL would be used at scale.

## Author

Komal Jangra — Conversational AI Intern at EXL (Apr–Jul 2026),
B.E. Computer Science, Chandigarh University.
LinkedIn: https://www.linkedin.com/in/komal-jangra-612775250
