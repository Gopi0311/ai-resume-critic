"""pages/5_About.py — About ResumeX AI."""

from __future__ import annotations

import streamlit as st

from components.sidebar import render_sidebar
from components.ui import inject_global_css, page_header, card_start, card_end, APP_VERSION
from utils.session_manager import init_session_state

st.set_page_config(page_title="About — ResumeX AI", page_icon="ℹ️", layout="wide")

init_session_state()
inject_global_css()
render_sidebar()

page_header("ℹ️ About ResumeX AI", "Your AI Resume. Your Brutal Recruiter.")

card_start()
st.markdown(
    """
ResumeX AI is an AI-powered resume intelligence platform that scores your
resume against a specific job description, surfaces missing keywords and
skill gaps, rewrites weak bullet points, and — if you ask for it — gives
you a witty but constructive "Silicon Valley recruiter roast."

**Stack:** Streamlit · Google Gemini · Pandas · Plotly · PyMuPDF · SQLite · ReportLab

**Current build:** Phase 1 — project structure and UI shell.
"""
)
st.caption(f"Version {APP_VERSION}")
card_end()
