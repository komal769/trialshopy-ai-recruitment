"""Seed demo data so dashboards are not empty on first run."""
import json

from .database import get_connection
from .ai_engine import parse_hiring_need, score_candidate

DEMO_CANDIDATES = [
    {
        "name": "Aarav Sharma", "email": "aarav.sharma@example.com",
        "phone": "+91 98100 11111",
        "skills": ["python", "fastapi", "llm", "langchain", "rag", "sql", "git"],
        "education": "B.Tech", "experience_years": 2,
        "resume_text": "Aarav Sharma. B.Tech Computer Science. 2 years of experience "
                       "building Python FastAPI services with LangChain, RAG and LLM APIs. SQL, Git.",
    },
    {
        "name": "Priya Nair", "email": "priya.nair@example.com",
        "phone": "+91 98100 22222",
        "skills": ["python", "sql", "pandas", "data analysis", "excel"],
        "education": "Bachelor's degree", "experience_years": 1,
        "resume_text": "Priya Nair. Bachelor's degree. 1 years of experience in data "
                       "analysis with Python, Pandas, SQL and Excel.",
    },
    {
        "name": "Rohan Verma", "email": "rohan.verma@example.com",
        "phone": "+91 98100 33333",
        "skills": ["html", "css", "javascript"],
        "education": "Diploma", "experience_years": 0,
        "resume_text": "Rohan Verma. Diploma in web design. HTML, CSS, JavaScript projects.",
    },
]


def seed_if_empty():
    conn = get_connection()
    count = conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
    if count > 0:
        conn.close()
        return
    jd = parse_hiring_need(
        "We need 2 AI Engineers with Python, FastAPI, LLM, LangChain, RAG and SQL, "
        "a Bachelor's degree and 1 years of experience, remote."
    )
    cur = conn.execute(
        "INSERT INTO jobs (title, openings, skills, experience_years, education,"
        " location, responsibilities, source_text) VALUES (?,?,?,?,?,?,?,?)",
        (jd["title"], jd["openings"], json.dumps(jd["skills"]),
         jd["experience_years"], jd["education"], jd["location"],
         json.dumps(jd["responsibilities"]), jd["source_text"]),
    )
    job_id = cur.lastrowid
    job = dict(jd, id=job_id)
    for cand in DEMO_CANDIDATES:
        result = score_candidate(job, cand)
        conn.execute(
            "INSERT INTO candidates (job_id, name, email, phone, skills, education,"
            " experience_years, resume_text, match_score, screening_status, reasons)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (job_id, cand["name"], cand["email"], cand["phone"],
             json.dumps(cand["skills"]), cand["education"],
             cand["experience_years"], cand["resume_text"],
             result["match_score"], result["screening_status"],
             json.dumps(result["reasons"])),
        )
    conn.commit()
    conn.close()
