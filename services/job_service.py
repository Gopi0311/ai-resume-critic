"""
services/job_service.py

Small, deterministic helpers around the job-description side of the
form — kept separate from services/resume_service.py since they
operate on different inputs, per the project's module layout. Nothing
here calls Gemini; this is pre-processing that runs before the AI
call, plus a couple of pure helpers the UI uses directly.
"""

from __future__ import annotations

from utils.text_cleaner import clean_resume_text

EXPERIENCE_LEVELS = ["Entry Level", "Mid Level", "Senior", "Lead / Staff"]
ANALYSIS_MODES = ["Standard", "Deep ATS Scan", "Recruiter Roast"]


def clean_job_description(text: str) -> str:
    """Job descriptions get the same whitespace/unicode cleanup as resumes."""
    return clean_resume_text(text)


def infer_seniority_hint(job_description: str) -> str | None:
    """Best-effort guess at seniority from common JD phrasing.

    Purely a UI convenience (e.g. to pre-select the experience level
    dropdown) — never overrides what the user explicitly picks, and
    is never sent to Gemini as ground truth.
    """
    text = (job_description or "").lower()
    if any(term in text for term in ("staff engineer", "principal", "lead engineer", "head of")):
        return "Lead / Staff"
    if any(term in text for term in ("senior", "sr.", "5+ years", "7+ years", "10+ years")):
        return "Senior"
    if any(term in text for term in ("mid-level", "mid level", "2+ years", "3+ years")):
        return "Mid Level"
    if any(term in text for term in ("entry level", "entry-level", "new grad", "junior", "intern")):
        return "Entry Level"
    return None


def normalize_target_job_title(title: str) -> str:
    return " ".join((title or "").strip().split())
