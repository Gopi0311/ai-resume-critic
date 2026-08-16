"""
services/audio_service.py

Turns a short voice note (st.audio_input) into extra text context for
the Gemini analysis prompt. Explicitly designed to fail soft: if audio
processing isn't available for the configured model, or the clip is
unreadable, the analysis should proceed without voice context rather
than block the user — per the spec's "clean fallback rather than
crashing" requirement.
"""

from __future__ import annotations

from dataclasses import dataclass

from services.gemini_service import GeminiServiceError, analyze_audio_context

# Formats Streamlit's st.audio_input can hand us; anything else is
# rejected before an API call is attempted.
_SUPPORTED_MIME_TYPES = {"audio/wav", "audio/webm", "audio/mp3", "audio/x-wav", "audio/mpeg"}


@dataclass
class AudioContextResult:
    success: bool
    text: str = ""
    error: str | None = None
    skipped: bool = False


def extract_voice_context(audio_file) -> AudioContextResult:
    """Transcribe a captured voice note. Never raises.

    On any failure (unsupported format, model doesn't support audio,
    transcription error) this returns `skipped=True` with a friendly
    message rather than an error state — callers should let analysis
    continue without voice context in that case.
    """
    if audio_file is None:
        return AudioContextResult(success=False, skipped=True, error="No voice note recorded.")

    mime_type = getattr(audio_file, "type", None) or "audio/wav"
    if mime_type not in _SUPPORTED_MIME_TYPES:
        return AudioContextResult(
            success=False,
            skipped=True,
            error=f"Unsupported audio format ({mime_type}) — voice context will be skipped "
            "for this analysis.",
        )

    audio_bytes = audio_file.getvalue()
    if not audio_bytes:
        return AudioContextResult(success=False, skipped=True, error="That recording was empty.")

    try:
        result = analyze_audio_context(audio_bytes, mime_type=mime_type)
    except GeminiServiceError as exc:
        # Always a soft skip for audio — voice context is a bonus, not
        # a required input, so we never want it to block analysis.
        return AudioContextResult(success=False, skipped=True, error=exc.message)

    text = result.get("voice_context", "").strip()
    if not text:
        return AudioContextResult(success=False, skipped=True, error="Couldn't transcribe that clip.")

    return AudioContextResult(success=True, text=text)
