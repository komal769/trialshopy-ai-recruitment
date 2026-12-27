"""Smoke test: exercises every module end to end without a browser.

Run:  python smoke_test.py
Uses FastAPI's TestClient against a throwaway database file.
"""
import io
import os

os.environ.pop("OPENAI_API_KEY", None)
os.environ.pop("ANTHROPIC_API_KEY", None)

# Point the app at a temp DB before importing it
import backend.database as database
database.DB_PATH = os.path.join(os.path.dirname(__file__), "smoke_test.db")
if os.path.exists(database.DB_PATH):
    os.remove(database.DB_PATH)

from fastapi.testclient import TestClient
from backend.main import app
from reportlab.pdfgen import canvas


def make_resume_pdf():
    buf = io.BytesIO()
    pdf = canvas.Canvas(buf)
    lines = [
        "Komal Jangra",
        "jangrakomal279@gmail.com  +91 9728210520",
        "B.Tech Computer Science, Chandigarh University",
        "Conversational AI Intern at EXL, 1 years of experience",
        "Skills: Python, FastAPI, LLM, LangChain, RAG, SQL, Dialogflow, Vertex AI, Git",
        "Built voice bots and chatbots with Vertex AI and Dialogflow CX.",
    ]
    y = 800
    for line in lines:
        pdf.drawString(50, y, line)
        y -= 22
    pdf.save()
    return buf.getvalue()


def check(name, condition):
    print(("PASS" if condition else "FAIL"), "-", name)
    assert condition, name


with TestClient(app) as client:
    # Seed data present
    jobs = client.get("/api/jobs").json()
    check("seed job exists", len(jobs) >= 1)
    cands = client.get("/api/candidates").json()
    check("seed candidates exist", len(cands) == 3)

    # Module 1: JD from plain language (assignment's own example)
    jd = client.post("/api/jobs/from-text", json={
        "text": "We need 2 Assistant Professors in Computer Science with a "
                "Master's degree and 2 years of teaching experience."}).json()
    print("JD:", jd["title"], "| openings", jd["openings"],
          "| edu", jd["education"], "| exp", jd["experience_years"],
          "| skills", jd["skills"])
    check("JD title parsed", "Assistant Professor" in jd["title"])
    check("JD openings = 2", jd["openings"] == 2)
    check("JD education = Master's", jd["education"] == "Master's degree")
    check("JD experience = 2", jd["experience_years"] == 2)

    # Module 2: upload + screen a resume against the seed AI job
    seed_job_id = jobs[0]["id"]
    res = client.post("/api/candidates/upload",
                      data={"job_id": seed_job_id},
                      files={"file": ("komal_resume.pdf", make_resume_pdf(),
                                      "application/pdf")})
    check("resume upload ok", res.status_code == 200)
    cand = res.json()
    print("Candidate:", cand["name"], "| score", cand["match_score"],
          "| status", cand["screening_status"],
          "| matched", cand["reasons"]["matched_skills"])
    check("name extracted", cand["name"] == "Komal Jangra")
    check("email extracted", cand["email"] == "jangrakomal279@gmail.com")
    check("skills extracted", "python" in cand["skills"] and "langchain" in cand["skills"])
    check("strong candidate shortlisted", cand["screening_status"] == "Shortlisted")

    # Module 3: HR updates status
    updated = client.patch(f"/api/candidates/{cand['id']}/status",
                           json={"application_status": "Interview"}).json()
    check("status updated", updated["application_status"] == "Interview")

    # Module 4: interview questions + evaluation
    q = client.post("/api/interviews/questions",
                    json={"job_id": seed_job_id, "candidate_id": cand["id"]}).json()
    check("questions generated", len(q["questions"]) >= 5)
    answers = [{"question": question,
                "answer": "I used Python with FastAPI and LangChain to build a RAG "
                          "chatbot at EXL. We stored data in SQL and used Git for "
                          "version control. The LLM answers improved after prompt "
                          "engineering and evaluation of responses with test cases."}
               for question in q["questions"]]
    report = client.post("/api/interviews/evaluate",
                         json={"job_id": seed_job_id, "candidate_id": cand["id"],
                               "answers": answers}).json()
    print("Interview score:", report["score"], "| strengths:", report["report"]["strengths"])
    check("interview evaluated", report["score"] > 50)

    # Module 5: admin overview + approve
    overview = client.get("/api/admin/overview").json()
    print("Admin stats:", overview["stats"])
    check("admin stats correct", overview["stats"]["total_candidates"] == 4
          and overview["stats"]["interviews_done"] == 1)
    approved = client.patch(f"/api/candidates/{cand['id']}/status",
                            json={"hr_decision": "Approved"}).json()
    check("HR approve works", approved["hr_decision"] == "Approved")

    # Frontend served
    home = client.get("/")
    check("frontend served", home.status_code == 200 and "Recruitment" in home.text)

print("\nALL SMOKE TESTS PASSED")
