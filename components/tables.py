"""
components/tables.py

Thin wrappers around st.data_editor for the two editable tables in
the app: the Missing Keywords table (section 13) and the Bullet Point
Analyzer table (section 14). Kept in one place so column configs stay
consistent if the schema changes.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st


def render_keywords_table(keywords_df: pd.DataFrame, key: str = "keywords_editor"):
    return st.data_editor(
        keywords_df,
        key=key,
        use_container_width=True,
        hide_index=True,
        disabled=["Skill", "Category", "Importance", "Found"],
        column_config={
            "Found": st.column_config.CheckboxColumn("Found in resume?"),
            "Importance": st.column_config.TextColumn("Importance"),
        },
    )


def render_bullets_table(bullets_df: pd.DataFrame, key: str = "bullets_editor"):
    return st.data_editor(
        bullets_df,
        key=key,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Improved Bullet": st.column_config.TextColumn(
                "Improved Bullet", help="Feel free to tweak the AI's rewrite before copying it into your resume."
            ),
            "Impact Score": st.column_config.ProgressColumn(
                "Impact Score", min_value=0, max_value=100, format="%d"
            ),
        },
    )
