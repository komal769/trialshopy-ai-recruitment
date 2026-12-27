"""Resume parsing: PDF -> text -> structured candidate fields."""
import io
import re

from pypdf import PdfReader

from .ai_engine import find_skills, education_level, extract_experience_years

EDUCATION_LABELS = {
    "phd": "PhD", "doctorate": "PhD", "master": "Master's degree",
    "m.tech": "M.Tech", "mba": "MBA", "bachelor": "Bachelor's degree",
    "b.tech": "B.Tech", "b.e.": "B.E.", "degree": "Degree",
    "diploma": "Diploma", "12th": "12th",
}


def extract_pdf_text(file_bytes):
    """Extract plain text from PDF bytes using pypdf."""
    reader = PdfReader(io.BytesIO(file_bytes))
    pages = []
    for page in reader.pages:
        pages.append(page.extract_text() or "")
    return "\n".join(pages).strip()


def parse_resume_text(text):
    """Pull name, email, phone, skills, education, experience from text."""
    email_match = re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", text)
    phone_match = re.search(r"(\+?\d[\d\s\-]{8,}\d)", text)

    # Name heuristic: first non-empty line that looks like a person's name
    name = "Unknown Candidate"
    for line in text.splitlines():
        line = line.strip()
        if 2 <= len(line.split()) <= 4 and re.fullmatch(r"[A-Za-z .']+", line):
            name = line.title()
            break

    _, edu_label = education_level(text)
    experience = extract_experience_years(text)

    return {
        "name": name,
        "email": email_match.group(0) if email_match else "",
        "phone": phone_match.group(1).strip() if phone_match else "",
        "skills": find_skills(text),
        "education": EDUCATION_LABELS.get(edu_label, "Not specified"),
        "experience_years": experience if experience is not None else 0,
        "resume_text": text[:8000],
    }
