"""
utils/session_manager.py

Centralized Streamlit session_state management for ResumeX AI.

Every key the app relies on across reruns and page switches is
initialized here exactly once, so no page ever has to guess whether
a key exists before reading it.
"""

from __future__ import annotations

from typing import Any
import uuid

import streamlit as st


# Single source of truth for default session state.
# Keys map to a zero-value / sentinel so downstream code can do
# simple truthy checks (e.g. `if st.session_state.resume_text:`).
DEFAULT_STATE: dict[str, Any] = {
    # --- Inputs -----------------------------------------------------
    "resume_text": "",
    "resume_source": None,          # "pdf" | "text" | "camera"
    "resume_file_name": None,
    "job_description": "",
    "target_job": "",
    "experience_level": "Entry Level",
    "analysis_mode": "Standard",
    "voice_context": "",            # transcribed / extracted audio context

    # --- Analysis lifecycle ------------------------------------------
    "analysis_result": None,        # raw structured dict from Gemini
    "analysis_id": None,            # UUID for the current analysis run
    "analysis_in_progress": False,
    "last_error": None,

    # --- Derived scores ------------------------------------------------
    "ats_score": None,
    "overall_score": None,

    # --- Pandas DataFrames (created after a successful analysis) ------
    "skills_df": None,
    "keywords_df": None,
    "bullets_df": None,
    "category_scores_df": None,

    # --- History / navigation ------------------------------------------
    "selected_history_id": None,
    "current_page": "Resume Analyzer",
}


def init_session_state() -> None:
    """Populate any missing keys with their defaults.

    Safe to call on every page load / rerun — never overwrites an
    existing value, so in-progress work is never lost.
    """
    for key, default_value in DEFAULT_STATE.items():
        if key not in st.session_state:
            st.session_state[key] = default_value


def reset_analysis_state() -> None:
    """Clear only analysis-derived state, keeping raw user inputs intact.

    Used when the user wants to re-run analysis on the same resume /
    job description without retyping anything.
    """
    for key in (
        "analysis_result",
        "analysis_id",
        "ats_score",
        "overall_score",
        "skills_df",
        "keywords_df",
        "bullets_df",
        "category_scores_df",
        "last_error",
    ):
        st.session_state[key] = DEFAULT_STATE[key]


def start_new_analysis() -> str:
    """Generate and store a fresh analysis ID, return it for convenience."""
    new_id = str(uuid.uuid4())
    st.session_state.analysis_id = new_id
    st.session_state.analysis_in_progress = True
    return new_id


def has_valid_inputs() -> bool:
    """Quick guard used before enabling the Analyze button / calling Gemini."""
    resume_ok = bool(st.session_state.get("resume_text", "").strip())
    jd_ok = bool(st.session_state.get("job_description", "").strip())
    return resume_ok and jd_ok
