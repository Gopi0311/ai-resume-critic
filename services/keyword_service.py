"""
services/keyword_service.py

Shapes the keyword-match and skill-gap fields of a Gemini analysis
result into the two Pandas DataFrames the dashboard needs:

    * keywords_df — every matched + missing keyword, with category,
      importance, and a Found flag (section 13, "Missing Keywords").
    * skills_df — the higher-level technical/soft skill gaps
      (section 18's "skills" DataFrame).
"""

from __future__ import annotations

from typing import Any

import pandas as pd


def build_keywords_df(analysis_result: dict[str, Any]) -> pd.DataFrame:
    """Return a Skill | Category | Importance | Found DataFrame."""
    rows: list[dict[str, Any]] = []

    for kw in analysis_result.get("missing_keywords", []) or []:
        if isinstance(kw, dict):
            rows.append(
                {
                    "Skill": kw.get("skill", "Unknown"),
                    "Category": kw.get("category", "General"),
                    "Importance": kw.get("importance", "Medium"),
                    "Found": False,
                }
            )
        elif isinstance(kw, str):
            rows.append({"Skill": kw, "Category": "General", "Importance": "Medium", "Found": False})

    for kw in analysis_result.get("matched_keywords", []) or []:
        rows.append({"Skill": kw, "Category": "Matched", "Importance": "—", "Found": True})

    if not rows:
        return pd.DataFrame(columns=["Skill", "Category", "Importance", "Found"])

    df = pd.DataFrame(rows)
    # Show the highest-importance missing keywords first, matches last.
    importance_rank = {"High": 0, "Medium": 1, "Low": 2, "—": 3}
    df["_rank"] = df["Importance"].map(importance_rank).fillna(1)
    df = df.sort_values(by=["Found", "_rank"]).drop(columns="_rank").reset_index(drop=True)
    return df


def build_skills_df(analysis_result: dict[str, Any]) -> pd.DataFrame:
    """Return a Skill | Type | Status DataFrame summarizing skill gaps."""
    rows: list[dict[str, Any]] = []

    for skill in analysis_result.get("technical_skill_gaps", []) or []:
        rows.append({"Skill": skill, "Type": "Technical", "Status": "Gap"})
    for skill in analysis_result.get("soft_skill_gaps", []) or []:
        rows.append({"Skill": skill, "Type": "Soft Skill", "Status": "Gap"})
    for skill in analysis_result.get("matched_keywords", []) or []:
        rows.append({"Skill": skill, "Type": "Technical", "Status": "Matched"})

    if not rows:
        return pd.DataFrame(columns=["Skill", "Type", "Status"])

    return pd.DataFrame(rows).drop_duplicates(subset=["Skill"]).reset_index(drop=True)
