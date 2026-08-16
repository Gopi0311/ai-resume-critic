"""
utils/validators.py

Guardrails that run before anything is sent to Gemini. Every function
returns a simple (is_valid, error_message) tuple so callers can do:

    ok, err = validate_resume_text(text)
    if not ok:
        st.error(err)
        return

No exceptions are raised for expected "bad input" cases — those are
reserved for genuinely unexpected failures (e.g. a corrupted zip
inside a PDF), which services/resume_service.py catches separately.
"""

from __future__ import annotations

from utils.text_cleaner import word_count

# --- Tunable limits -----------------------------------------------------
MAX_PDF_SIZE_MB = 8
MAX_PDF_SIZE_BYTES = MAX_PDF_SIZE_MB * 1024 * 1024
MIN_RESUME_WORDS = 50
MIN_JOB_DESCRIPTION_WORDS = 15

ValidationResult = tuple[bool, str | None]


def validate_uploaded_pdf(uploaded_file) -> ValidationResult:
    """Validate a Streamlit UploadedFile before it's handed to PyMuPDF.

    Checks extension/MIME type and size only — content validity (e.g.
    "is this actually a PDF, is it image-only") is checked after
    extraction in services/resume_service.py, since that requires
    actually opening the file.
    """
    if uploaded_file is None:
        return False, "Please upload a PDF file."

    name = getattr(uploaded_file, "name", "") or ""
    if not name.lower().endswith(".pdf"):
        return False, "Unsupported file type — please upload a PDF."

    size = getattr(uploaded_file, "size", None)
    if size is not None:
        if size == 0:
            return False, "That PDF appears to be empty (0 bytes)."
        if size > MAX_PDF_SIZE_BYTES:
            return (
                False,
                f"That PDF is too large ({size / (1024 * 1024):.1f} MB). "
                f"Please upload a file under {MAX_PDF_SIZE_MB} MB.",
            )

    return True, None


def validate_resume_text(text: str, min_words: int = MIN_RESUME_WORDS) -> ValidationResult:
    """Validate cleaned resume text has enough real content to analyze."""
    if not text or not text.strip():
        return False, "Your resume text is empty."

    n_words = word_count(text)
    if n_words < min_words:
        return (
            False,
            f"Your resume looks too short to analyze ({n_words} words, "
            f"need at least {min_words}). If this was a PDF, it may be "
            f"image-only / scanned rather than text-based.",
        )

    return True, None


def validate_job_description(
    text: str, min_words: int = MIN_JOB_DESCRIPTION_WORDS
) -> ValidationResult:
    """Validate the target job description has enough content to compare against."""
    if not text or not text.strip():
        return False, "Job description can't be empty."

    n_words = word_count(text)
    if n_words < min_words:
        return (
            False,
            f"That job description looks too short ({n_words} words, "
            f"need at least {min_words}) to compare your resume against.",
        )

    return True, None
