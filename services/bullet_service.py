"""
services/bullet_service.py

Shapes the weak_bullets field of a Gemini analysis result (or a
standalone services.gemini_service.analyze_bullets() response) into
the DataFrame used by the "Bullet Point Analyzer" table
(section 14), editable via st.data_editor.
"""

from __future__ import annotations

from typing import Any

import pandas as pd

BULLET_COLUMNS = ["Original Bullet", "Problem", "Improved Bullet", "Impact Score"]


def build_bullets_df(analysis_result: dict[str, Any]) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    for bullet in analysis_result.get("weak_bullets", []) or []:
        if not isinstance(bullet, dict):
            continue
        rows.append(
            {
                "Original Bullet": bullet.get("original", ""),
                "Problem": bullet.get("problem", ""),
                "Improved Bullet": bullet.get("improved", ""),
                "Impact Score": int(bullet.get("impact_score", 0) or 0),
            }
        )

    if not rows:
        return pd.DataFrame(columns=BULLET_COLUMNS)

    return pd.DataFrame(rows, columns=BULLET_COLUMNS)
