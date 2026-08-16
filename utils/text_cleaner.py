"""
utils/text_cleaner.py

Text normalization used on every resume before it is validated or
sent to Gemini. Keeps content-preserving cleanup (whitespace, control
characters, ligatures) separate from validation (utils/validators.py)
and extraction (services/resume_service.py).
"""

from __future__ import annotations

import re
import unicodedata

# PDF text extraction commonly emits typographic ligatures that don't
# round-trip well through downstream string processing / keyword
# matching. Normalize the common ones back to plain ASCII sequences.
_LIGATURE_MAP = {
    "\ufb00": "ff",
    "\ufb01": "fi",
    "\ufb02": "fl",
    "\ufb03": "ffi",
    "\ufb04": "ffl",
    "\u2019": "'",
    "\u2018": "'",
    "\u201c": '"',
    "\u201d": '"',
    "\u2013": "-",
    "\u2014": "-",
    "\u2026": "...",
    "\u00a0": " ",  # non-breaking space
}

# Control / formatting characters PyMuPDF sometimes leaves behind
# (form feed, vertical tab, zero-width space, etc.) that carry no
# meaning for an LLM prompt or for keyword matching.
_STRIP_CONTROL_CHARS = re.compile(
    "[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\u200b\u200c\u200d\ufeff]"
)

# 3+ blank lines collapse to a single blank line; 2+ spaces/tabs
# collapse to one space. This keeps paragraph structure readable
# without preserving PDF layout artifacts (column gaps, tab leaders).
_MULTI_BLANK_LINES = re.compile(r"\n[ \t]*\n[ \t]*(\n[ \t]*)+")
_MULTI_SPACE = re.compile(r"[ \t]{2,}")
_TRAILING_SPACE_PER_LINE = re.compile(r"[ \t]+\n")


def normalize_unicode(text: str) -> str:
    """NFKC-normalize and swap common typographic ligatures for ASCII."""
    text = unicodedata.normalize("NFKC", text)
    for ligature, replacement in _LIGATURE_MAP.items():
        text = text.replace(ligature, replacement)
    return text


def strip_control_characters(text: str) -> str:
    return _STRIP_CONTROL_CHARS.sub("", text)


def collapse_whitespace(text: str) -> str:
    text = _TRAILING_SPACE_PER_LINE.sub("\n", text)
    text = _MULTI_SPACE.sub(" ", text)
    text = _MULTI_BLANK_LINES.sub("\n\n", text)
    return text.strip()


def clean_resume_text(raw_text: str) -> str:
    """Full cleaning pipeline: normalize -> strip control chars -> collapse whitespace.

    This is the single function the rest of the app should call —
    services/resume_service.py and the audio/vision services (Phase 6)
    all route extracted text through this before it touches
    st.session_state or a Gemini prompt.
    """
    if not raw_text:
        return ""
    text = normalize_unicode(raw_text)
    text = strip_control_characters(text)
    text = collapse_whitespace(text)
    return text


def word_count(text: str) -> int:
    return len(text.split())
