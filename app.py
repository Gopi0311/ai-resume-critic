"""
app.py

ResumeX AI — application entry point.

Streamlit requires a top-level script to boot the app; the actual
Resume Analyzer workflow lives in `pages/1_Resume_Analyzer.py` so the
project structure matches the documented architecture exactly. This
file just sets shared page config and immediately routes there.
"""

from __future__ import annotations

import streamlit as st

st.set_page_config(
    page_title="ResumeX AI",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.switch_page("pages/1_Resume_Analyzer.py")
