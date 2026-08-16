"""pages/4_Settings.py — Settings (Phase 1 placeholder).

Shows configuration status only. Never displays the actual key value.
"""

from __future__ import annotations

import os

import streamlit as st
from dotenv import load_dotenv

from components.sidebar import render_sidebar
from components.ui import inject_global_css, page_header, card_start, card_end, APP_VERSION
from utils.session_manager import init_session_state

st.set_page_config(page_title="Settings — ResumeX AI", page_icon="⚙️", layout="wide")

load_dotenv()

init_session_state()
inject_global_css()
render_sidebar()

page_header("⚙️ Settings", "Configuration and environment status.")

card_start("Gemini API Key")


def _get_api_key() -> str:
    """Check .env first, then Streamlit secrets, without ever raising."""
    key = os.getenv("GEMINI_API_KEY", "")
    if key:
        return key
    try:
        return st.secrets.get("GEMINI_API_KEY", "")
    except Exception:
        return ""


api_key = _get_api_key()
if api_key:
    st.markdown("<span class='rx-badge rx-badge-good'>Configured</span>", unsafe_allow_html=True)
    st.caption("Key detected from `.env` or Streamlit secrets. Never displayed for security.")
else:
    st.markdown("<span class='rx-badge rx-badge-bad'>Missing</span>", unsafe_allow_html=True)
    st.caption(
        "Set `GEMINI_API_KEY` in a local `.env` file (see `.env.example`) "
        "or in Streamlit Cloud → App settings → Secrets."
    )
card_end()

card_start("Application")
st.write(f"Version: `{APP_VERSION}`")
st.write("Build phase: **Phase 1 — project structure + UI shell**")
card_end()
