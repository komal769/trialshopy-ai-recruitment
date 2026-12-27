"""FastAPI app: API endpoints + serves the frontend.

Run from the app/ folder:  uvicorn backend.main:app --reload
Then open http://127.0.0.1:8000
"""
import json
import os

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from .database import init_db, get_connection, row_to_dict
from .ai_engine import parse_hiring_need, score_candidate, generate_questions, evaluate_answers
from .resume_parser import extract_pdf_text, parse_resume_text
from .seed import seed_if_empty

app = FastAPI(title="Trialshopy AI Recruitment Platform")
FRONTEND = os.path.join(os.path.dirname(__file__), "..", "frontend", "index.html")


@app.on_event("startup")
def startup():
    init_db()
    seed_if_empty()


@app.get("/")
def home():
    return FileResponse(FRONTEND)


# ---------------------------------------------------------- Module 1: jobs
class HiringNeed(BaseModel):
    text: str


@app.post("/api/jobs/from-text")
def create_job_from_text(body: HiringNeed):
    """AI HR Assistant: plain-language need -> structured JD, saved as a job."""
    jd = parse_hiring_need(body.text)
    conn = get_connection()
    cur = conn.execute(
        "INSERT INTO jobs (title, openings, skills, experience_years, education,"
        " location, responsibilities, source_text) VALUES (?,?,?,?,?,?,?,?)",
        (jd["title"], jd["openings"], json.dumps(jd["skills"]),
         jd["experience_years"], jd["education"], jd["location"],
         json.dumps(jd["responsibilities"]), jd["source_text"]),
    )
    conn.commit()
    job_id = cur.lastrowid
    conn.close()
    return dict(jd, id=job_id)


@app.get("/api/jobs")
def list_jobs():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM jobs ORDER BY id DESC").fetchall()
    conn.close()
    return [row_to_dict(r) for r in rows]


def _get_job(job_id):
    conn = get_connection()
    row = conn.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(404, "Job not found")
    return row_to_dict(row)


# ---------------------------------------------------- Module 2: screening
@app.post("/api/candidates/upload")
async def upload_resume(job_id: int = Form(...), file: UploadFile = File(...)):
    """Upload a PDF resume, parse it, score it against the job, save it."""
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Please upload a PDF resume")
    job = _get_job(job_id)
    text = extract_pdf_text(await file.read())
    if not text:
        raise HTTPException(400, "Could not extract text from this PDF")
    candidate = parse_resume_text(text)
    result = score_candidate(job, candidate)

    conn = get_connection()
    cur = conn.execute(
        "INSERT INTO candidates (job_id, name, email, phone, skills, education,"
        " experience_years, resume_text, match_score, screening_status, reasons)"
        " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        (job_id, candidate["name"], candidate["email"], candidate["phone"],
         json.dumps(candidate["skills"]), candidate["education"],
         candidate["experience_years"], candidate["resume_text"],
         result["match_score"], result["screening_status"],
         json.dumps(result["reasons"])),
    )
    conn.commit()
    candidate_id = cur.lastrowid
    conn.close()
    return dict(candidate, id=candidate_id, job_id=job_id, **result)


# ------------------------------------------- Module 3: candidate dashboard
@app.get("/api/candidates")
def list_candidates(job_id: int = None):
    conn = get_connection()
    if job_id:
        rows = conn.execute(
            "SELECT * FROM candidates WHERE job_id=? ORDER BY match_score DESC",
            (job_id,)).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM candidates ORDER BY match_score DESC").fetchall()
    conn.close()
    return [row_to_dict(r) for r in rows]


class StatusUpdate(BaseModel):
    application_status: str = None   # Applied / Interview / Selected / Rejected
    hr_decision: str = None          # Approved / Rejected / Pending


@app.patch("/api/candidates/{candidate_id}/status")
def update_candidate_status(candidate_id: int, body: StatusUpdate):
    """HR updates application status and/or approves/rejects AI recommendation."""
    conn = get_connection()
    if body.application_status:
        conn.execute("UPDATE candidates SET application_status=? WHERE id=?",
                     (body.application_status, candidate_id))
    if body.hr_decision:
        conn.execute("UPDATE candidates SET hr_decision=? WHERE id=?",
                     (body.hr_decision, candidate_id))
    conn.commit()
    row = conn.execute("SELECT * FROM candidates WHERE id=?",
                       (candidate_id,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(404, "Candidate not found")
    return row_to_dict(row)


# ---------------------------------------------------- Module 4: AI interview
class InterviewRequest(BaseModel):
    job_id: int
    candidate_id: int = None


@app.post("/api/interviews/questions")
def interview_questions(body: InterviewRequest):
    job = _get_job(body.job_id)
    return {"job_id": body.job_id, "candidate_id": body.candidate_id,
            "questions": generate_questions(job)}


class EvaluateRequest(BaseModel):
    job_id: int
    candidate_id: int
    answers: list  # [{"question": "...", "answer": "..."}]


@app.post("/api/interviews/evaluate")
def interview_evaluate(body: EvaluateRequest):
    job = _get_job(body.job_id)
    result = evaluate_answers(job, body.answers)
    conn = get_connection()
    cur = conn.execute(
        "INSERT INTO interviews (candidate_id, job_id, questions, answers, score, report)"
        " VALUES (?,?,?,?,?,?)",
        (body.candidate_id, body.job_id,
         json.dumps([a.get("question", "") for a in body.answers]),
         json.dumps(body.answers), result["score"], json.dumps(result["report"])),
    )
    conn.execute(
        "UPDATE candidates SET application_status='Interview' WHERE id=?",
        (body.candidate_id,))
    conn.commit()
    interview_id = cur.lastrowid
    conn.close()
    return dict(result, id=interview_id, candidate_id=body.candidate_id)


# ------------------------------------------------- Module 5: admin dashboard
@app.get("/api/admin/overview")
def admin_overview():
    conn = get_connection()
    jobs = [row_to_dict(r) for r in
            conn.execute("SELECT * FROM jobs ORDER BY id DESC").fetchall()]
    candidates = [row_to_dict(r) for r in
                  conn.execute("SELECT * FROM candidates ORDER BY match_score DESC").fetchall()]
    interviews = [row_to_dict(r) for r in
                  conn.execute("SELECT * FROM interviews ORDER BY id DESC").fetchall()]
    conn.close()
    stats = {
        "total_jobs": len(jobs),
        "total_candidates": len(candidates),
        "shortlisted": sum(1 for c in candidates if c["screening_status"] == "Shortlisted"),
        "under_review": sum(1 for c in candidates if c["screening_status"] == "Under Review"),
        "not_shortlisted": sum(1 for c in candidates if c["screening_status"] == "Not Shortlisted"),
        "interviews_done": len(interviews),
    }
    return {"stats": stats, "jobs": jobs, "candidates": candidates,
            "interviews": interviews}
