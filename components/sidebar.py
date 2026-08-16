"""
components/sidebar.py

Renders the persistent ResumeX AI sidebar. Streamlit's built-in
multipage navigation (the `pages/` folder) already renders page
links, so this component focuses on branding, grouping labels, and
system info that Streamlit doesn't provide out of the box.
"""

from __future__ import annotations

import streamlit as st

from components.ui import APP_VERSION


def render_sidebar() -> None:
    with st.sidebar:
        st.markdown(
            """
            <div style="display:flex; align-items:center; gap:0.5rem; margin-bottom:0.2rem;">
                <span style="font-size:1.4rem;">🧠</span>
                <span style="font-size:1.15rem; font-weight:700;">ResumeX AI</span>
            </div>
            <div class="rx-muted" style="margin-bottom:1rem;">Your AI Resume. Your Brutal Recruiter.</div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("<div class='rx-muted'>WORKSPACE</div>", unsafe_allow_html=True)
        st.page_link("pages/1_Resume_Analyzer.py", label="Resume Analyzer", icon="🏠")
        st.page_link("pages/2_History.py", label="Analysis History", icon="🗂️")
        st.page_link("pages/3_Analytics.py", label="Analytics", icon="📊")

        st.markdown("<div class='rx-divider'></div>", unsafe_allow_html=True)
        st.markdown("<div class='rx-muted'>AI TOOLS</div>", unsafe_allow_html=True)
        # These map to tabs/modes inside the Resume Analyzer page rather than
        # separate pages — Gemini Vision (Phase 6) and the roast mode (Phase 4)
        # both reuse the same analyzer form and session_state.
        st.page_link("pages/1_Resume_Analyzer.py", label="Resume Scanner", icon="🔍")
        st.page_link("pages/1_Resume_Analyzer.py", label="Voice Career Context", icon="🎙️")
        st.page_link("pages/1_Resume_Analyzer.py", label="Recruiter Roast", icon="🔥")

        st.markdown("<div class='rx-divider'></div>", unsafe_allow_html=True)
        st.markdown("<div class='rx-muted'>SYSTEM</div>", unsafe_allow_html=True)
        st.page_link("pages/4_Settings.py", label="Settings", icon="⚙️")
        st.page_link("pages/5_About.py", label="About", icon="ℹ️")

        st.markdown("<div class='rx-divider'></div>", unsafe_allow_html=True)
        st.caption(f"ResumeX AI v{APP_VERSION}")
