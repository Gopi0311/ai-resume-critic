"""
services/gemini_service.py

The only module that talks to the Gemini API. Every AI-powered feature
in ResumeX AI routes through one of the functions below so prompt
logic, error handling, and response validation live in exactly one
place.

Design:
    * `analyze_resume()` is the primary, comprehensive call — it asks
      Gemini for the full structured JSON described in prompts/ats_prompt.txt
      (all scores, strengths/weaknesses, keywords, bullets, roast,
      recommendations) in a single request.
    * `extract_keywords()`, `analyze_bullets()`, and `generate_roast()`
      are standalone, narrower calls used when the UI wants to
      regenerate just one section (e.g. a "re-roast me" button)
      without re-running the full analysis.
    * `calculate_ats_score()`, `analyze_skill_gap()`, and
      `generate_recommendations()` are pure functions (no API call)
      that pull/derive their slice from an already-fetched
      `analyze_resume()` result — kept here, next to the schema they
      operate on, per the project's module layout.
    * `analyze_resume_image()` / `analyze_audio_context()` are
      multimodal calls implemented in Phase 6's spirit but wired in
      now since the camera/audio UI already exists; both fail
      gracefully rather than crash if unsupported.

Every function raises `GeminiServiceError` (never a raw SDK exception)
so calling code can show a single kind of friendly `st.error`.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from google import genai
from google.genai import types

PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"

# Configurable via env var so the model can be bumped without a code
# change as Google ships newer generations.
DEFAULT_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

# Fields required in the comprehensive analysis response. Used to
# validate Gemini's JSON before it ever reaches the UI or a DataFrame.
ANALYSIS_REQUIRED_FIELDS = [
    "overall_score",
    "ats_score",
    "keyword_match_score",
    "skills_score",
    "experience_score",
    "projects_score",
    "formatting_score",
    "strengths",
    "weaknesses",
    "missing_keywords",
    "matched_keywords",
    "technical_skill_gaps",
    "soft_skill_gaps",
    "weak_bullets",
    "recruiter_roast",
    "recommendations",
    "priority_actions",
    "final_summary",
]

SCORE_FIELDS = [
    "overall_score",
    "ats_score",
    "keyword_match_score",
    "skills_score",
    "experience_score",
    "projects_score",
    "formatting_score",
]


class GeminiServiceError(Exception):
    """Raised for any Gemini failure the UI should surface as a friendly error.

    `retryable` tells the caller whether it's worth offering a "Try
    again" button (rate limits, transient network errors) versus a
    configuration problem the user has to fix first (missing key).
    """

    def __init__(self, message: str, retryable: bool = True):
        super().__init__(message)
        self.message = message
        self.retryable = retryable


@dataclass
class GeminiResult:
    success: bool
    data: dict[str, Any] = field(default_factory=dict)
    error: str | None = None
    retryable: bool = True


# --------------------------------------------------------------------
# Client / config
# --------------------------------------------------------------------

def _get_api_key() -> str:
    """Local dev reads .env via python-dotenv; cloud reads st.secrets.

    Imports streamlit lazily so this module stays importable (and
    testable) outside a Streamlit run.
    """
    key = os.getenv("GEMINI_API_KEY", "")
    if key:
        return key
    try:
        import streamlit as st

        return st.secrets.get("GEMINI_API_KEY", "")
    except Exception:
        return ""


def _get_client() -> genai.Client:
    api_key = _get_api_key()
    if not api_key:
        raise GeminiServiceError(
            "Gemini API key isn't configured. Add GEMINI_API_KEY to your .env file "
            "(see .env.example) or to Streamlit Cloud secrets, then try again.",
            retryable=False,
        )
    try:
        return genai.Client(api_key=api_key)
    except Exception:
        raise GeminiServiceError(
            "Couldn't initialize the Gemini client. Please check your API key is valid.",
            retryable=False,
        )


# --------------------------------------------------------------------
# Prompt loading
# --------------------------------------------------------------------

def _load_prompt(filename: str) -> tuple[str, str]:
    """Split a prompts/*.txt file into (system_instruction, user_template)."""
    path = PROMPTS_DIR / filename
    raw = path.read_text(encoding="utf-8")
    parts = raw.split("USER PROMPT TEMPLATE")
    system_part = parts[0].replace("SYSTEM INSTRUCTION", "").strip(" -\n")
    user_part = parts[1].strip(" -\n") if len(parts) > 1 else ""
    return system_part, user_part


def _voice_context_block(voice_context: str) -> str:
    if not voice_context or not voice_context.strip():
        return ""
    return f'\nADDITIONAL CANDIDATE CONTEXT (from a short voice note):\n"""\n{voice_context.strip()}\n"""\n'


# --------------------------------------------------------------------
# Low-level call + JSON parsing
# --------------------------------------------------------------------

_JSON_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.MULTILINE)


def _strip_json_fences(text: str) -> str:
    return _JSON_FENCE_RE.sub("", text).strip()


def _call_gemini_json(
    system_instruction: str,
    user_prompt: str,
    *,
    max_output_tokens: int = 4096,
    _retry: bool = True,
) -> dict[str, Any]:
    """Call Gemini requesting a JSON object; parse and return it as a dict.

    Retries once (with a stricter follow-up instruction) if the first
    response isn't valid JSON — models occasionally wrap JSON in
    markdown fences or add a stray sentence despite instructions.
    """
    client = _get_client()

    try:
        response = client.models.generate_content(
            model=DEFAULT_MODEL,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                response_mime_type="application/json",
                max_output_tokens=max_output_tokens,
            ),
        )
    except Exception as exc:
        message = str(exc).lower()
        if "rate" in message or "quota" in message or "429" in message:
            raise GeminiServiceError(
                "Gemini is rate-limited right now. Please wait a moment and try again.",
                retryable=True,
            )
        if "api key" in message or "401" in message or "403" in message or "permission" in message:
            raise GeminiServiceError(
                "Gemini rejected the API key. Please check GEMINI_API_KEY is correct and active.",
                retryable=False,
            )
        raise GeminiServiceError(
            "Couldn't reach Gemini due to a network or server error. Please try again.",
            retryable=True,
        )

    text = (getattr(response, "text", None) or "").strip()
    if not text:
        raise GeminiServiceError(
            "Gemini returned an empty response. Please try again.", retryable=True
        )

    cleaned = _strip_json_fences(text)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        if _retry:
            # One retry with an explicit correction nudge, appended to the
            # same prompt — cheaper than failing the whole user action.
            corrected_prompt = (
                user_prompt
                + "\n\nIMPORTANT: Your previous response was not valid JSON. "
                "Respond with ONLY a raw JSON object — no markdown, no prose."
            )
            return _call_gemini_json(
                system_instruction,
                corrected_prompt,
                max_output_tokens=max_output_tokens,
                _retry=False,
            )
        raise GeminiServiceError(
            "Gemini's response couldn't be parsed as valid data. Please try again.",
            retryable=True,
        )


def _validate_analysis_response(data: dict[str, Any]) -> None:
    """Raise GeminiServiceError if the comprehensive analysis JSON is malformed.

    Kept intentionally strict but not pedantic: checks presence of
    required keys and that score fields are numeric in range, without
    hand-inspecting every nested list's schema (Phase 4 services do
    the deeper per-field structuring).
    """
    missing = [f for f in ANALYSIS_REQUIRED_FIELDS if f not in data]
    if missing:
        raise GeminiServiceError(
            f"Gemini's response was missing expected fields ({', '.join(missing[:3])}"
            f"{'...' if len(missing) > 3 else ''}). Please try again.",
            retryable=True,
        )
    for field_name in SCORE_FIELDS:
        value = data.get(field_name)
        if not isinstance(value, (int, float)) or not (0 <= value <= 100):
            raise GeminiServiceError(
                f"Gemini returned an invalid score for '{field_name}'. Please try again.",
                retryable=True,
            )


# --------------------------------------------------------------------
# Public API — comprehensive analysis
# --------------------------------------------------------------------

def analyze_resume(
    resume_text: str,
    job_description: str,
    target_job: str,
    experience_level: str,
    voice_context: str = "",
) -> dict[str, Any]:
    """The primary call: one comprehensive, structured resume analysis.

    Returns the full dict described in prompts/ats_prompt.txt (matches
    the AI Response Structure spec exactly). Raises GeminiServiceError
    on any failure — callers should catch it and show `st.error`.
    """
    system_instruction, template = _load_prompt("ats_prompt.txt")
    user_prompt = template.format(
        target_job=target_job or "Not specified",
        experience_level=experience_level or "Not specified",
        job_description=job_description,
        resume_text=resume_text,
        voice_context_block=_voice_context_block(voice_context),
    )
    data = _call_gemini_json(system_instruction, user_prompt, max_output_tokens=8192)
    _validate_analysis_response(data)
    return data


# --------------------------------------------------------------------
# Public API — standalone / regenerate-one-section calls
# --------------------------------------------------------------------

def extract_keywords(resume_text: str, job_description: str) -> dict[str, Any]:
    """Standalone keyword match/gap call — used for a "re-scan keywords" action."""
    system_instruction, template = _load_prompt("keyword_prompt.txt")
    user_prompt = template.format(job_description=job_description, resume_text=resume_text)
    data = _call_gemini_json(system_instruction, user_prompt)
    for required in ("matched_keywords", "missing_keywords", "keyword_match_score"):
        if required not in data:
            raise GeminiServiceError(
                "Gemini's keyword response was incomplete. Please try again.", retryable=True
            )
    return data


def analyze_bullets(resume_text: str, job_description: str, target_job: str) -> dict[str, Any]:
    """Standalone bullet-point critique call — used for a "re-analyze bullets" action."""
    system_instruction, template = _load_prompt("bullet_prompt.txt")
    user_prompt = template.format(
        target_job=target_job or "Not specified",
        job_description=job_description,
        resume_text=resume_text,
    )
    data = _call_gemini_json(system_instruction, user_prompt)
    if "weak_bullets" not in data:
        raise GeminiServiceError(
            "Gemini's bullet analysis was incomplete. Please try again.", retryable=True
        )
    return data


def generate_roast(
    resume_text: str, job_description: str, target_job: str, experience_level: str
) -> dict[str, Any]:
    """Standalone recruiter-roast call — used for the dedicated Roast tab / a "roast again" action."""
    system_instruction, template = _load_prompt("recruiter_prompt.txt")
    user_prompt = template.format(
        target_job=target_job or "Not specified",
        job_description=job_description,
        resume_text=resume_text,
    )
    data = _call_gemini_json(system_instruction, user_prompt)
    if "roast_items" not in data:
        raise GeminiServiceError(
            "Gemini's roast response was incomplete. Please try again.", retryable=True
        )
    return data


# --------------------------------------------------------------------
# Public API — pure derivations from an existing analyze_resume() result
# --------------------------------------------------------------------

def calculate_ats_score(analysis_result: dict[str, Any]) -> dict[str, Any]:
    """Extract + cross-check the ATS-related scores from a full analysis result.

    Recomputes a weighted fallback score from the category scores so
    the UI has something sane to show even if `ats_score` itself is
    borderline — this is validation logic, not a second API call.
    """
    weights = {
        "keyword_match_score": 0.30,
        "skills_score": 0.20,
        "experience_score": 0.20,
        "projects_score": 0.15,
        "formatting_score": 0.15,
    }
    weighted_fallback = sum(
        analysis_result.get(field_name, 0) * weight for field_name, weight in weights.items()
    )
    return {
        "ats_score": analysis_result.get("ats_score", round(weighted_fallback)),
        "keyword_match_score": analysis_result.get("keyword_match_score", 0),
        "skills_score": analysis_result.get("skills_score", 0),
        "experience_score": analysis_result.get("experience_score", 0),
        "projects_score": analysis_result.get("projects_score", 0),
        "formatting_score": analysis_result.get("formatting_score", 0),
        "weighted_fallback_score": round(weighted_fallback),
    }


def analyze_skill_gap(analysis_result: dict[str, Any]) -> dict[str, Any]:
    """Pull the skill-gap fields out of a full analysis result."""
    return {
        "technical_skill_gaps": analysis_result.get("technical_skill_gaps", []),
        "soft_skill_gaps": analysis_result.get("soft_skill_gaps", []),
        "missing_keywords": analysis_result.get("missing_keywords", []),
    }


def generate_recommendations(analysis_result: dict[str, Any]) -> dict[str, Any]:
    """Pull recommendations + priority actions out of a full analysis result."""
    return {
        "recommendations": analysis_result.get("recommendations", []),
        "priority_actions": analysis_result.get("priority_actions", []),
        "final_summary": analysis_result.get("final_summary", ""),
    }


# --------------------------------------------------------------------
# Public API — multimodal (camera / audio)
# --------------------------------------------------------------------

def analyze_resume_image(image_bytes: bytes, mime_type: str = "image/png") -> dict[str, Any]:
    """Transcribe a photographed/scanned resume into plain text via Gemini Vision.

    Returns {"resume_text": str}. Raises GeminiServiceError (retryable)
    on failure — the calling page should let the user fall back to
    upload/paste rather than dead-end.
    """
    system_instruction, user_prompt = _load_prompt("vision_prompt.txt")
    client = _get_client()
    try:
        response = client.models.generate_content(
            model=DEFAULT_MODEL,
            contents=[
                types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
                user_prompt,
            ],
            config=types.GenerateContentConfig(system_instruction=system_instruction),
        )
    except Exception:
        raise GeminiServiceError(
            "Couldn't read that image with Gemini Vision. Please try a clearer photo, "
            "or upload a PDF / paste your resume text instead.",
            retryable=True,
        )

    text = (getattr(response, "text", None) or "").strip()
    if not text or len(text.split()) < 20:
        raise GeminiServiceError(
            "Gemini couldn't extract enough readable text from that image. Please try a "
            "clearer photo, or upload a PDF / paste your resume text instead.",
            retryable=True,
        )
    return {"resume_text": text}


def analyze_audio_context(audio_bytes: bytes, mime_type: str = "audio/wav") -> dict[str, Any]:
    """Transcribe a short voice note into text used as extra analysis context.

    Returns {"voice_context": str}. If audio input isn't supported for
    the configured model, fails gracefully with a retryable error so
    the UI can skip voice context rather than crash the whole analysis.
    """
    client = _get_client()
    try:
        response = client.models.generate_content(
            model=DEFAULT_MODEL,
            contents=[
                types.Part.from_bytes(data=audio_bytes, mime_type=mime_type),
                "Transcribe this short voice note verbatim. Return only the transcript, "
                "no commentary.",
            ],
        )
    except Exception:
        raise GeminiServiceError(
            "Voice context couldn't be processed right now, so it will be skipped for "
            "this analysis. You can still type additional context if you'd like.",
            retryable=True,
        )

    text = (getattr(response, "text", None) or "").strip()
    if not text:
        raise GeminiServiceError(
            "Couldn't transcribe that audio clip. It will be skipped for this analysis.",
            retryable=True,
        )
    return {"voice_context": text}
