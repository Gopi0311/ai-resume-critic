"""
services/ats_service.py

Turns the score fields of a Gemini analysis result into a clean
Pandas DataFrame for the dashboard and Plotly charts. Score
validation/fallback math itself lives in
services.gemini_service.calculate_ats_score (kept next to the schema
it validates); this module is purely about shaping that data for the
UI layer.
"""

from __future__ import annotations

from typing import Any

import pandas as pd

from services.gemini_service import calculate_ats_score

CATEGORY_LABELS = {
    "keyword_match_score": "Keyword Match",
    "skills_score": "Technical Skills",
    "experience_score": "Experience",
    "projects_score": "Projects",
    "formatting_score": "Formatting",
}


def build_category_scores_df(analysis_result: dict[str, Any]) -> pd.DataFrame:
    """Return a Category | Score DataFrame used by the bar/radar charts."""
    scores = calculate_ats_score(analysis_result)
    rows = [
        {"Category": label, "Score": scores.get(field_name, 0)}
        for field_name, label in CATEGORY_LABELS.items()
    ]
    return pd.DataFrame(rows)


def get_kpi_scores(analysis_result: dict[str, Any]) -> dict[str, int]:
    """Return the four headline KPI numbers shown as st.metric cards."""
    scores = calculate_ats_score(analysis_result)
    return {
        "ATS Score": int(analysis_result.get("ats_score", scores["ats_score"])),
        "Keyword Match": int(scores["keyword_match_score"]),
        "Skills Match": int(scores["skills_score"]),
        "Resume Strength": int(analysis_result.get("overall_score", 0)),
    }
