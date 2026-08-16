"""
pages/2_History.py — Analysis History.

Lists every analysis saved to SQLite (database.database) and lets the
user select one to re-view its full dashboard, without re-calling
Gemini — the full structured result was saved as JSON alongside the
summary row.
"""

from __future__ import annotations

import streamlit as st

from components.charts import ats_gauge_chart, category_radar_chart, category_scores_bar_chart
from components.sidebar import render_sidebar
from components.ui import card_end, card_start, inject_global_css, page_header, score_badge
from database import database as db
from services.ats_service import build_category_scores_df
from utils.session_manager import init_session_state

st.set_page_config(page_title="History — ResumeX AI", page_icon="🗂️", layout="wide")

init_session_state()
inject_global_css()
render_sidebar()
db.init_db()

page_header("🗂️ Analysis History", "Every past analysis, saved locally in SQLite.")

records = db.list_analyses()

if not records:
    card_start()
    st.info("No analyses saved yet — run one from the Resume Analyzer page and it'll show up here.")
    card_end()
else:
    list_col, detail_col = st.columns([1, 2], gap="large")

    with list_col:
        card_start(f"{len(records)} saved analyses")
        for record in records:
            badge_html = score_badge("ATS", record["ats_score"])
            st.markdown(
                f"**{record['resume_name']}** — {record['target_job']}<br/>"
                f"<span class='rx-muted'>{record['created_at'][:16].replace('T', ' ')}</span> "
                f"{badge_html}",
                unsafe_allow_html=True,
            )
            if st.button("View", key=f"view_{record['id']}", use_container_width=True):
                st.session_state.selected_history_id = record["id"]
            st.markdown("<div class='rx-divider'></div>", unsafe_allow_html=True)
        card_end()

    with detail_col:
        selected_id = st.session_state.get("selected_history_id") or records[0]["id"]
        detail = db.get_analysis(selected_id)

        if detail is None:
            st.warning("Couldn't load that analysis — it may have been deleted.")
        else:
            result = detail["result"]
            card_start(f"{detail['resume_name']} — {detail['target_job']}")
            st.caption(
                f"Experience level: {detail['experience_level']} · "
                f"Saved {detail['created_at'][:16].replace('T', ' ')}"
            )

            kpi_cols = st.columns(4)
            kpi_cols[0].metric("ATS Score", detail["ats_score"])
            kpi_cols[1].metric("Keyword Match", detail["keyword_score"])
            kpi_cols[2].metric("Skills Match", detail["skills_score"])
            kpi_cols[3].metric("Overall", detail["overall_score"])

            chart_col1, chart_col2 = st.columns(2)
            category_df = build_category_scores_df(result)
            with chart_col1:
                st.plotly_chart(ats_gauge_chart(detail["ats_score"]), use_container_width=True)
            with chart_col2:
                st.plotly_chart(category_scores_bar_chart(category_df), use_container_width=True)

            if result.get("final_summary"):
                st.markdown("**Final verdict:** " + result["final_summary"])

            if st.button("🗑️ Delete this analysis", key=f"delete_{selected_id}"):
                if db.delete_analysis(selected_id):
                    st.session_state.selected_history_id = None
                    st.rerun()
                else:
                    st.error("Couldn't delete that analysis. Please try again.")
            card_end()
