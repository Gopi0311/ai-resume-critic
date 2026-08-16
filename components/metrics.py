"""
components/metrics.py
 
Renders the top-of-dashboard KPI row using st.metric, with deltas
against a previous analysis when one is available.
"""
 
from __future__ import annotations
 
import streamlit as st
 
 
def render_kpi_row(scores: dict[str, int], previous_scores: dict[str, int] | None = None) -> None:
    """Render one st.metric per score, in a single row of columns.
 
    `previous_scores` (same keys as `scores`) is optional — when
    provided (e.g. the candidate's last saved analysis for the same
    target job), each metric shows a meaningful delta.
    """
    cols = st.columns(len(scores))
    for col, (label, value) in zip(cols, scores.items()):
        delta = None
        if previous_scores and label in previous_scores:
            delta = value - previous_scores[label]
        with col:
            st.metric(label=label, value=f"{value}", delta=delta if delta else None)
 