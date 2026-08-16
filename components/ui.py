"""
components/ui.py

Global CSS injection + small reusable UI helpers shared across every
page so ResumeX AI feels like one cohesive product instead of a
collection of default Streamlit pages.
"""

from __future__ import annotations

import streamlit as st

APP_VERSION = "0.1.0"

# Central color tokens — reused in Plotly charts (see components/charts.py)
# so the dashboard and the visualizations always agree with each other.
COLORS = {
    "bg": "#0E1117",
    "surface": "#161B22",
    "surface_alt": "#1C2230",
    "border": "#2A3140",
    "text": "#E6E8EB",
    "text_muted": "#8B93A1",
    "accent": "#7C5CFF",       # purple - primary AI accent
    "accent_blue": "#4C8DFF",  # blue - secondary AI accent
    "good": "#2ECC71",         # green - positive results
    "warn": "#F5A623",         # orange - warnings
    "bad": "#EF4444",          # red - negative / risk
}


def inject_global_css() -> None:
    """Injects the ResumeX AI dark theme. Call once, at the top of every page."""
    st.markdown(
        f"""
        <style>
        /* ---------- Base ---------- */
        .stApp {{
            background-color: {COLORS['bg']};
            color: {COLORS['text']};
        }}
        html, body, [class*="css"] {{
            font-family: 'Inter', 'Segoe UI', -apple-system, sans-serif;
        }}

        /* ---------- Sidebar ---------- */
        section[data-testid="stSidebar"] {{
            background-color: {COLORS['surface']};
            border-right: 1px solid {COLORS['border']};
        }}

        /* ---------- Headings ---------- */
        h1, h2, h3 {{
            font-weight: 700;
            letter-spacing: -0.01em;
        }}
        .rx-tagline {{
            color: {COLORS['text_muted']};
            font-size: 0.95rem;
            margin-top: -0.6rem;
            margin-bottom: 1.2rem;
        }}

        /* ---------- Cards ---------- */
        .rx-card {{
            background-color: {COLORS['surface']};
            border: 1px solid {COLORS['border']};
            border-radius: 14px;
            padding: 1.1rem 1.3rem;
            margin-bottom: 0.9rem;
        }}
        .rx-card-title {{
            font-size: 0.8rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            color: {COLORS['text_muted']};
            margin-bottom: 0.3rem;
        }}

        /* ---------- KPI badges ---------- */
        .rx-badge {{
            display: inline-block;
            padding: 0.15rem 0.6rem;
            border-radius: 999px;
            font-size: 0.75rem;
            font-weight: 600;
        }}
        .rx-badge-good {{ background: rgba(46,204,113,0.15); color: {COLORS['good']}; }}
        .rx-badge-warn {{ background: rgba(245,166,35,0.15); color: {COLORS['warn']}; }}
        .rx-badge-bad  {{ background: rgba(239,68,68,0.15); color: {COLORS['bad']}; }}

        /* ---------- Buttons ---------- */
        .stButton > button {{
            background: linear-gradient(135deg, {COLORS['accent']}, {COLORS['accent_blue']});
            color: white;
            border: none;
            border-radius: 10px;
            font-weight: 600;
            padding: 0.55rem 1.2rem;
            transition: transform 0.05s ease-in-out;
        }}
        .stButton > button:hover {{
            transform: translateY(-1px);
            filter: brightness(1.08);
        }}

        /* ---------- Tabs ---------- */
        .stTabs [data-baseweb="tab"] {{
            color: {COLORS['text_muted']};
        }}
        .stTabs [aria-selected="true"] {{
            color: {COLORS['text']} !important;
        }}

        /* ---------- Misc ---------- */
        .rx-muted {{ color: {COLORS['text_muted']}; font-size: 0.85rem; }}
        .rx-divider {{
            border-top: 1px solid {COLORS['border']};
            margin: 1.1rem 0;
        }}
        footer {{ visibility: hidden; }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def page_header(title: str, tagline: str = "") -> None:
    """Consistent page header used at the top of every page."""
    st.markdown(f"### {title}")
    if tagline:
        st.markdown(f"<div class='rx-tagline'>{tagline}</div>", unsafe_allow_html=True)


def card_start(title: str = "") -> None:
    """Open a styled card container. Must be paired with card_end()."""
    inner = f"<div class='rx-card-title'>{title}</div>" if title else ""
    st.markdown(f"<div class='rx-card'>{inner}", unsafe_allow_html=True)


def card_end() -> None:
    st.markdown("</div>", unsafe_allow_html=True)


def score_badge(label: str, value: float, good_threshold: float = 75, warn_threshold: float = 50) -> str:
    """Return an HTML badge colored by score thresholds (used inline in tables/cards)."""
    if value >= good_threshold:
        css_class = "rx-badge-good"
    elif value >= warn_threshold:
        css_class = "rx-badge-warn"
    else:
        css_class = "rx-badge-bad"
    return f"<span class='rx-badge {css_class}'>{label}: {value:.0f}</span>"
