"""
database/models.py

Typed representation of a saved analysis row, plus the SQL schema
that database.py executes on init. Kept separate from database.py so
the shape of a "saved analysis" is defined in exactly one place.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class AnalysisRecord:
    id: str
    resume_name: str
    target_job: str
    experience_level: str
    overall_score: int
    ats_score: int
    keyword_score: int
    skills_score: int
    created_at: str  # ISO 8601 string
    # Full structured Gemini result, stored as JSON text so the History
    # page can re-render the dashboard for a past analysis without
    # re-calling the API. Raw resume/job-description text is
    # intentionally NOT stored (see section 20 — avoid unnecessary
    # sensitive data retention).
    result_json: str
    missing_keywords_json: str  # denormalized for the Analytics "most missing" chart


SCHEMA = """
CREATE TABLE IF NOT EXISTS analyses (
    id                  TEXT PRIMARY KEY,
    resume_name         TEXT,
    target_job          TEXT,
    experience_level    TEXT,
    overall_score       INTEGER,
    ats_score           INTEGER,
    keyword_score       INTEGER,
    skills_score        INTEGER,
    created_at          TEXT NOT NULL,
    result_json         TEXT NOT NULL,
    missing_keywords_json TEXT
);
CREATE INDEX IF NOT EXISTS idx_analyses_created_at ON analyses (created_at);
"""
