"""
services/vision_service.py

Turns a camera-captured resume photo into clean resume text via
Gemini Vision. Thin by design — all the actual model-calling and
prompt logic lives in services.gemini_service.analyze_resume_image();
this module adds the image-bytes plumbing (Streamlit's
camera_input returns a UploadedFile-like buffer) and routes the
extracted text through the same cleaning pipeline as PDF/text input
so downstream code never has to care where the resume text came from.
"""

from __future__ import annotations

from dataclasses import dataclass

from services.gemini_service import GeminiServiceError, analyze_resume_image
from utils.text_cleaner import clean_resume_text
from utils.validators import MIN_RESUME_WORDS, validate_resume_text


@dataclass
class VisionExtractionResult:
    success: bool
    text: str = ""
    error: str | None = None
    retryable: bool = True


def extract_resume_from_image(camera_file) -> VisionExtractionResult:
    """Extract + validate resume text from a Streamlit camera_input capture.

    `camera_file` is the UploadedFile-like object st.camera_input()
    returns. Never raises — always returns a VisionExtractionResult so
    the calling page can show a single consistent error/success flow.
    """
    if camera_file is None:
        return VisionExtractionResult(success=False, error="No photo captured yet.")

    image_bytes = camera_file.getvalue()
    mime_type = getattr(camera_file, "type", None) or "image/png"

    try:
        result = analyze_resume_image(image_bytes, mime_type=mime_type)
    except GeminiServiceError as exc:
        return VisionExtractionResult(success=False, error=exc.message, retryable=exc.retryable)

    cleaned = clean_resume_text(result.get("resume_text", ""))
    ok, err = validate_resume_text(cleaned, min_words=MIN_RESUME_WORDS)
    if not ok:
        return VisionExtractionResult(
            success=False,
            error=f"{err} The photo may be blurry or poorly lit — try retaking it with "
            "better lighting, or upload a PDF instead.",
        )

    return VisionExtractionResult(success=True, text=cleaned)
