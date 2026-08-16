"""
components/charts.py

Every Plotly figure used in the dashboard, themed with the same color
tokens as components/ui.py so the charts and the rest of the UI never
clash. Each function returns a `go.Figure` — pages call
`st.plotly_chart(fig, use_container_width=True)` themselves so this
module has no direct Streamlit dependency (easier to unit test).
"""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

from components.ui import COLORS

_PLOTLY_LAYOUT_DEFAULTS = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(color=COLORS["text"], family="Inter, Segoe UI, sans-serif"),
    margin=dict(l=20, r=20, t=40, b=20),
)


def _score_color(score: float) -> str:
    if score >= 75:
        return COLORS["good"]
    if score >= 50:
        return COLORS["warn"]
    return COLORS["bad"]


def ats_gauge_chart(score: float, title: str = "ATS Score") -> go.Figure:
    """A gauge showing the overall ATS score out of 100."""
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=score,
            number={"suffix": " / 100", "font": {"color": COLORS["text"], "size": 40}},
            title={"text": title, "font": {"color": COLORS["text_muted"], "size": 16}},
            gauge={
                "axis": {"range": [0, 100], "tickcolor": COLORS["text_muted"]},
                "bar": {"color": _score_color(score)},
                "bgcolor": COLORS["surface_alt"],
                "borderwidth": 0,
                "steps": [
                    {"range": [0, 50], "color": "rgba(239,68,68,0.12)"},
                    {"range": [50, 75], "color": "rgba(245,166,35,0.12)"},
                    {"range": [75, 100], "color": "rgba(46,204,113,0.12)"},
                ],
            },
        )
    )
    fig.update_layout(height=280, **_PLOTLY_LAYOUT_DEFAULTS)
    return fig


def category_scores_bar_chart(category_scores_df: pd.DataFrame) -> go.Figure:
    """Horizontal bar chart: one bar per resume category score."""
    df = category_scores_df.sort_values("Score")
    colors = [_score_color(s) for s in df["Score"]]
    fig = go.Figure(
        go.Bar(
            x=df["Score"],
            y=df["Category"],
            orientation="h",
            marker_color=colors,
            text=df["Score"].astype(int).astype(str),
            textposition="outside",
        )
    )
    fig.update_layout(
        height=300,
        xaxis=dict(range=[0, 105], gridcolor=COLORS["border"], title="Score"),
        yaxis=dict(gridcolor=COLORS["border"]),
        **_PLOTLY_LAYOUT_DEFAULTS,
    )
    return fig


def category_radar_chart(category_scores_df: pd.DataFrame) -> go.Figure:
    """Radar/spider chart of the same category scores, for an at-a-glance shape."""
    categories = category_scores_df["Category"].tolist()
    scores = category_scores_df["Score"].tolist()
    # close the loop
    categories_closed = categories + [categories[0]]
    scores_closed = scores + [scores[0]]

    fig = go.Figure(
        go.Scatterpolar(
            r=scores_closed,
            theta=categories_closed,
            fill="toself",
            line_color=COLORS["accent"],
            fillcolor="rgba(124,92,255,0.25)",
        )
    )
    fig.update_layout(
        polar=dict(
            bgcolor="rgba(0,0,0,0)",
            radialaxis=dict(visible=True, range=[0, 100], gridcolor=COLORS["border"]),
            angularaxis=dict(gridcolor=COLORS["border"]),
        ),
        showlegend=False,
        height=350,
        **_PLOTLY_LAYOUT_DEFAULTS,
    )
    return fig


def keyword_coverage_chart(keywords_df: pd.DataFrame) -> go.Figure:
    """Donut chart: matched vs. missing keyword coverage."""
    if keywords_df.empty:
        matched, missing = 0, 0
    else:
        matched = int((keywords_df["Found"] == True).sum())  # noqa: E712
        missing = int((keywords_df["Found"] == False).sum())  # noqa: E712

    fig = go.Figure(
        go.Pie(
            labels=["Matched", "Missing"],
            values=[matched, missing],
            hole=0.6,
            marker_colors=[COLORS["good"], COLORS["bad"]],
            textinfo="value+percent",
        )
    )
    fig.update_layout(height=280, showlegend=True, **_PLOTLY_LAYOUT_DEFAULTS)
    return fig


def analytics_trend_chart(history_df: pd.DataFrame) -> go.Figure:
    """Line chart of ATS score over time, used on the Analytics page."""
    fig = go.Figure(
        go.Scatter(
            x=history_df["created_at"],
            y=history_df["ats_score"],
            mode="lines+markers",
            line=dict(color=COLORS["accent"], width=2),
            marker=dict(color=COLORS["accent_blue"], size=7),
        )
    )
    fig.update_layout(
        height=320,
        xaxis=dict(gridcolor=COLORS["border"], title="Date"),
        yaxis=dict(gridcolor=COLORS["border"], title="ATS Score", range=[0, 100]),
        **_PLOTLY_LAYOUT_DEFAULTS,
    )
    return fig


def missing_skills_frequency_chart(freq_df: pd.DataFrame) -> go.Figure:
    """Bar chart of the most frequently missing skills across all analyses."""
    df = freq_df.sort_values("Count")
    fig = go.Figure(
        go.Bar(
            x=df["Count"],
            y=df["Skill"],
            orientation="h",
            marker_color=COLORS["accent_blue"],
        )
    )
    fig.update_layout(
        height=max(250, 28 * len(df)),
        xaxis=dict(gridcolor=COLORS["border"], title="Times missing"),
        yaxis=dict(gridcolor=COLORS["border"]),
        **_PLOTLY_LAYOUT_DEFAULTS,
    )
    return fig
