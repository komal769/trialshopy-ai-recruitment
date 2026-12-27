"""AI engine for the recruitment platform.

Two layers:
1. Optional LLM layer - if OPENAI_API_KEY or ANTHROPIC_API_KEY is set in the
   environment, we ask the LLM for richer JD text / questions / evaluation.
2. Rule-based fallback - keyword and pattern matching that always works,
   with no key and no internet. This is what the demo runs on by default.

Scoring is explainable: every score comes with matched/missing skills and
plain-language reasons. The AI only recommends; HR makes the final decision.
"""
import json
import os
import re
import urllib.request

# A small skill dictionary. In production this would come from a skills
# taxonomy service; for the prototype a curated list is enough and readable.
KNOWN_SKILLS = [
    "python", "java", "javascript", "typescript", "c++", "sql", "mysql",
    "postgresql", "mongodb", "react", "next.js", "node.js", "fastapi",
    "django", "flask", "html", "css", "tailwind", "git", "docker", "aws",
    "gcp", "azure", "machine learning", "deep learning", "nlp", "llm",
    "langchain", "langgraph", "rag", "dialogflow", "vertex ai",
    "prompt engineering", "data analysis", "pandas", "numpy", "excel",
    "power bi", "teaching", "research", "communication", "rest api",
    "testing", "selenium", "kubernetes", "linux", "statistics",
]

EDUCATION_LEVELS = [
    ("phd", 5), ("doctorate", 5), ("master", 4), ("m.tech", 4), ("mba", 4),
    ("bachelor", 3), ("b.tech", 3), ("b.e.", 3), ("degree", 3),
    ("diploma", 2), ("12th", 1),
]


def find_skills(text):
    """Return known skills mentioned in a piece of text (lowercase match)."""
    text = text.lower()
    found = []
    for skill in KNOWN_SKILLS:
        # word-boundary match so "java" does not match inside "javascript"
        if re.search(r"(?<![a-z0-9+#.])" + re.escape(skill) + r"(?![a-z0-9+#])", text):
            found.append(skill)
    return found


def education_level(text):
    """Highest education level mentioned, as a number 0-5 (0 = not found)."""
    text = text.lower()
    best, label = 0, ""
    for word, level in EDUCATION_LEVELS:
        if word in text and level > best:
            best, label = level, word
    return best, label


def extract_experience_years(text):
    """Find 'X years of experience' style mentions. Returns float or None."""
    matches = re.findall(r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)", text.lower())
    if not matches:
        return None
    # For a JD we want the required minimum; for a resume the largest claim.
    return float(matches[0])


# ---------------------------------------------------------------- LLM layer
def _llm_available():
    return bool(os.getenv("OPENAI_API_KEY") or os.getenv("ANTHROPIC_API_KEY"))


def _ask_llm(prompt):
    """Call OpenAI or Anthropic if a key is configured. Returns text or None.

    Any failure returns None so the caller silently uses the fallback.
    """
    try:
        if os.getenv("OPENAI_API_KEY"):
            req = urllib.request.Request(
                "https://api.openai.com/v1/chat/completions",
                data=json.dumps({
                    "model": "gpt-4o-mini",
                    "messages": [{"role": "user", "content": prompt}],
                }).encode(),
                headers={
                    "Content-Type": "application/json",
                    "Authorization": "Bearer " + os.environ["OPENAI_API_KEY"],
                },
            )
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = json.loads(resp.read())
            return data["choices"][0]["message"]["content"]
        if os.getenv("ANTHROPIC_API_KEY"):
            req = urllib.request.Request(
                "https://api.anthropic.com/v1/messages",
                data=json.dumps({
                    "model": "claude-3-5-haiku-latest",
                    "max_tokens": 800,
                    "messages": [{"role": "user", "content": prompt}],
                }).encode(),
                headers={
                    "Content-Type": "application/json",
                    "x-api-key": os.environ["ANTHROPIC_API_KEY"],
                    "anthropic-version": "2023-06-01",
                },
            )
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = json.loads(resp.read())
            return data["content"][0]["text"]
    except Exception:
        return None
    return None


# ------------------------------------------------------- Module 1: JD maker
def parse_hiring_need(text):
    """Turn an HR instruction in plain language into a structured JD.

    Example: "We need 2 Assistant Professors in Computer Science with a
    Master's degree and 2 years of teaching experience."
    """
    lower = text.lower()

    # Openings: first number in the sentence ("2 Assistant Professors")
    openings_match = re.search(r"\b(\d+)\b", text)
    openings = int(openings_match.group(1)) if openings_match else 1

    # Title: text after "need/hiring/looking for <number>" up to " in/with/for"
    title = "New Role"
    title_match = re.search(
        r"(?:need|hiring|looking for|require)\s+(?:\d+\s+)?([A-Za-z][A-Za-z /&\-]+?)(?:\s+in\s+|\s+with\s+|\s+for\s+|\.|,|$)",
        text, re.IGNORECASE,
    )
    if title_match:
        title = title_match.group(1).strip().title()
        # Singularise a simple trailing 's' (Professors -> Professor)
        if title.endswith("s") and not title.endswith("ss"):
            title = title[:-1]
        # Fix acronym casing that str.title() mangles (Ai -> AI, Ml -> ML)
        title = re.sub(r"\bAi\b", "AI", title)
        title = re.sub(r"\bMl\b", "ML", title)

    skills = find_skills(text)
    # Teaching roles: the word "teaching" itself is a skill signal
    experience = extract_experience_years(text) or 0
    _, edu_label = education_level(text)
    education = {
        "phd": "PhD", "doctorate": "PhD", "master": "Master's degree",
        "m.tech": "M.Tech", "mba": "MBA", "bachelor": "Bachelor's degree",
        "b.tech": "B.Tech", "b.e.": "B.E.", "degree": "Degree",
        "diploma": "Diploma",
    }.get(edu_label, "Not specified")

    location_match = re.search(r"(?:in|at|based in)\s+([A-Z][a-zA-Z]+(?:\s[A-Z][a-zA-Z]+)?)\s*(?:\.|,|$)", text)
    location = location_match.group(1) if location_match and location_match.group(1).lower() not in (
        "computer science",) else "Not specified"
    if "remote" in lower:
        location = "Remote"

    responsibilities = [
        f"Perform the core duties of a {title} role",
        "Collaborate with the team and communicate progress clearly",
        "Meet quality standards and deadlines for assigned work",
    ]
    if "teaching" in lower or "professor" in lower:
        responsibilities = [
            "Teach undergraduate/postgraduate courses in the subject area",
            "Prepare lectures, assignments and assessments",
            "Mentor students and support department research activities",
        ]
    elif skills:
        responsibilities.insert(0, "Work with " + ", ".join(s.title() for s in skills[:4]))

    jd = {
        "title": title,
        "openings": openings,
        "skills": skills,
        "experience_years": experience,
        "education": education,
        "location": location,
        "responsibilities": responsibilities,
        "source_text": text,
        "generated_by": "rule-based fallback",
    }

    # If an LLM key exists, let it polish the responsibilities list.
    if _llm_available():
        reply = _ask_llm(
            "Write 4 short bullet responsibilities for this job. "
            "Reply with one bullet per line, no numbering.\n" + text
        )
        if reply:
            bullets = [b.strip("-• ").strip() for b in reply.splitlines() if b.strip()]
            if bullets:
                jd["responsibilities"] = bullets[:5]
                jd["generated_by"] = "LLM + rule-based parsing"
    return jd


# ------------------------------------------------- Module 2: resume scoring
def score_candidate(job, candidate):
    """Explainable match score between a job and a parsed candidate.

    Weights: skills 60, experience 20, education 20. Total out of 100.
    >=70 Shortlisted, 45-69 Under Review, <45 Not Shortlisted.
    """
    job_skills = [s.lower() for s in job["skills"]]
    cand_skills = [s.lower() for s in candidate["skills"]]
    matched = [s for s in job_skills if s in cand_skills]
    missing = [s for s in job_skills if s not in cand_skills]

    if job_skills:
        skill_score = 60 * len(matched) / len(job_skills)
    else:
        skill_score = 30  # JD listed no skills: neutral half marks

    required_exp = job["experience_years"] or 0
    cand_exp = candidate["experience_years"] or 0
    if required_exp == 0 or cand_exp >= required_exp:
        exp_score = 20
    else:
        exp_score = 20 * cand_exp / required_exp

    required_edu, _ = education_level(job["education"] or "")
    cand_edu, _ = education_level(candidate["education"] or "")
    if required_edu == 0 or cand_edu >= required_edu:
        edu_score = 20
    elif cand_edu == required_edu - 1:
        edu_score = 10
    else:
        edu_score = 0

    total = round(skill_score + exp_score + edu_score, 1)
    if total >= 70:
        status = "Shortlisted"
    elif total >= 45:
        status = "Under Review"
    else:
        status = "Not Shortlisted"

    notes = [
        f"Skills: matched {len(matched)} of {len(job_skills)} required "
        f"({round(skill_score,1)}/60)",
        f"Experience: {cand_exp} yrs vs {required_exp} yrs required "
        f"({round(exp_score,1)}/20)",
        f"Education: {candidate['education'] or 'not found'} vs "
        f"{job['education']} required ({edu_score}/20)",
    ]
    return {
        "match_score": total,
        "screening_status": status,
        "reasons": {
            "matched_skills": matched,
            "missing_skills": missing,
            "notes": notes,
            "note": "AI recommendation only - final decision stays with HR.",
        },
    }


# ----------------------------------------------------- Module 4: AI interview
def generate_questions(job):
    """Interview questions based on the JD skills and role."""
    questions = [
        f"Tell us about yourself and why you are interested in the {job['title']} role.",
    ]
    for skill in job["skills"][:4]:
        questions.append(
            f"Describe a project or task where you used {skill.title()}. "
            "What was your role and what was the outcome?"
        )
    questions.append("Describe a difficult problem you solved recently. How did you approach it?")
    questions.append("How do you keep your skills updated in this field?")

    if _llm_available():
        reply = _ask_llm(
            f"Write 6 interview questions for a {job['title']} role requiring "
            f"{', '.join(job['skills'])}. One question per line, no numbering."
        )
        if reply:
            llm_qs = [q.strip("-• ").strip() for q in reply.splitlines() if q.strip()]
            if len(llm_qs) >= 4:
                return llm_qs[:7]
    return questions


def evaluate_answers(job, qa_pairs):
    """Evaluate text answers: relevance to JD skills + answer depth.

    Job-related criteria only. No facial, accent or emotion analysis.
    """
    job_skills = [s.lower() for s in job["skills"]]
    all_text = " ".join(a.get("answer", "") for a in qa_pairs).lower()
    mentioned = [s for s in job_skills if s in all_text]
    missing = [s for s in job_skills if s not in all_text]

    # Depth: average words per answer, capped (120+ words = full marks)
    lengths = [len(a.get("answer", "").split()) for a in qa_pairs] or [0]
    avg_words = sum(lengths) / len(lengths)
    depth_score = min(avg_words / 120, 1.0) * 40

    relevance_score = (60 * len(mentioned) / len(job_skills)) if job_skills else 30
    total = round(depth_score + relevance_score, 1)

    strengths = []
    if mentioned:
        strengths.append("Covered key skills: " + ", ".join(s.title() for s in mentioned))
    if avg_words >= 60:
        strengths.append("Gave detailed answers with examples")
    if not strengths:
        strengths.append("Attempted all questions")

    gaps = []
    if missing:
        gaps.append("Did not mention: " + ", ".join(s.title() for s in missing))
    if avg_words < 40:
        gaps.append("Answers were short; more examples would help")

    return {
        "score": total,
        "report": {
            "strengths": strengths,
            "gaps": gaps,
            "summary": (
                f"Score {total}/100 based on skill relevance "
                f"({round(relevance_score,1)}/60) and answer depth "
                f"({round(depth_score,1)}/40). AI report only - "
                "final hiring decision stays with HR."
            ),
        },
    }
