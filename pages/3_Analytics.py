"""
pages/3_Analytics.py — Analytics dashboard.

Aggregates every saved analysis (database.database) via Pandas into
summary KPIs and Plotly charts: total analyses, average/best ATS
score, average keyword match, and the most frequently missing skills
across all of the candidate's analyses.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from components.charts import analytics_trend_chart, missing_skills_frequency_chart
from components.sidebar import render_sidebar
from components.ui import card_end, card_start, inject_global_css, page_header
from database import database as db
from utils.session_manager import init_session_state

st.set_page_config(page_title="Analytics — ResumeX AI", page_icon="📊", layout="wide")

init_session_state()
inject_global_css()
render_sidebar()
db.init_db()

page_header("📊 Analytics", "Aggregate trends across all of your analyses.")

summary = db.get_analytics_summary()
records = db.list_analyses(limit=200)

kpi_cols = st.columns(4)
kpi_labels_values = [
    ("Total Analyses", summary["total"]),
    ("Average ATS Score", summary["avg_ats"]),
    ("Best Score", summary["best_ats"]),
    ("Avg. Keyword Match", summary["avg_keyword"]),
]
for col, (label, value) in zip(kpi_cols, kpi_labels_values):
    with col:
        card_start(label)
        st.markdown(f"<span style='font-size:1.6rem; font-weight:700;'>{value}</span>", unsafe_allow_html=True)
        card_end()

if summary["total"] == 0:
    card_start()
    st.info("Run a few analyses from the Resume Analyzer page to see trends here.")
    card_end()
else:
    trend_col, missing_col = st.columns(2, gap="large")

    with trend_col:
        card_start("ATS Score Over Time")
        history_df = pd.DataFrame(records)[["created_at", "ats_score"]].sort_values("created_at")
        st.plotly_chart(analytics_trend_chart(history_df), use_container_width=True)
        card_end()

    with missing_col:
        card_start("Most Frequently Missing Skills")
        missing = db.get_most_missing_skills()
        if missing:
            freq_df = pd.DataFrame(missing)
            st.plotly_chart(missing_skills_frequency_chart(freq_df), use_container_width=True)
        else:
            st.info("No missing-keyword data yet.")
        card_end()
