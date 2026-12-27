"""SQLite database layer.

We use plain sqlite3 (built into Python) so there is no extra setup.
Tables: jobs, candidates, interviews.
"""
import sqlite3
import os
import json

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "recruitment.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # rows behave like dicts
    return conn


def init_db():
    """Create tables if they do not exist yet."""
    conn = get_connection()
    cur = conn.cursor()
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            openings INTEGER,
            skills TEXT,            -- JSON list
            experience_years REAL,
            education TEXT,
            location TEXT,
            responsibilities TEXT,  -- JSON list
            source_text TEXT,       -- original HR instruction
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS candidates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_id INTEGER REFERENCES jobs(id),
            name TEXT,
            email TEXT,
            phone TEXT,
            skills TEXT,            -- JSON list
            education TEXT,
            experience_years REAL,
            resume_text TEXT,
            match_score REAL,
            screening_status TEXT,  -- Shortlisted / Under Review / Not Shortlisted
            reasons TEXT,           -- JSON: matched_skills, missing_skills, notes
            application_status TEXT DEFAULT 'Applied',  -- HR-updated status
            hr_decision TEXT DEFAULT 'Pending',          -- Approved / Rejected / Pending
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS interviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            candidate_id INTEGER REFERENCES candidates(id),
            job_id INTEGER REFERENCES jobs(id),
            questions TEXT,   -- JSON list
            answers TEXT,     -- JSON list
            score REAL,
            report TEXT,      -- JSON: strengths, gaps, summary
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        """
    )
    conn.commit()
    conn.close()


def row_to_dict(row):
    """Convert a sqlite Row to a dict, decoding JSON text columns."""
    data = dict(row)
    for key in ("skills", "responsibilities", "reasons", "questions", "answers", "report"):
        if key in data and isinstance(data[key], str):
            try:
                data[key] = json.loads(data[key])
            except json.JSONDecodeError:
                pass
    return data
