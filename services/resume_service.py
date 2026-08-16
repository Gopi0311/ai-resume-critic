"""
services/resume_service.py

Turns an uploaded PDF (or raw bytes) into clean, validated resume
text. This is the only module that touches PyMuPDF — everything
downstream (Gemini prompts, validators) works with plain strings.

Pipeline: PDF bytes -> open with PyMuPDF -> extract text per page ->
clean (utils.text_cleaner) -> validate minimum content
(utils.validators) -> return a structured result.

Handles, without raising: empty PDFs, corrupted/unreadable PDFs,
image-only (scanned) PDFs, password-protected PDFs, and oversized
files. Callers get a friendly error message instead of a traceback.
"""

from __future__ import annotations

from dataclasses import dataclass

import pymupdf

from utils.text_cleaner import clean_resume_text, word_count
from utils.validators import MAX_PDF_SIZE_BYTES, MIN_RESUME_WORDS, validate_uploaded_pdf

# If a PDF has this many embedded images relative to almost no
# extractable text, it's almost certainly a scanned/photographed
# resume rather than a text-based one — PyMuPDF can't OCR it.
_IMAGE_ONLY_MIN_IMAGES = 1
_IMAGE_ONLY_MAX_WORDS = 10


@dataclass
class ExtractionResult:
    success: bool
    text: str = ""
    error: str | None = None
    page_count: int = 0
    likely_image_only: bool = False


def _looks_image_only(doc: "pymupdf.Document", extracted_word_count: int) -> bool:
    if extracted_word_count > _IMAGE_ONLY_MAX_WORDS:
        return False
    for page in doc:
        if len(page.get_images(full=True)) >= _IMAGE_ONLY_MIN_IMAGES:
            return True
    return False


def extract_text_from_pdf_bytes(file_bytes: bytes, file_size_hint: int | None = None) -> ExtractionResult:
    """Extract and clean resume text from raw PDF bytes.

    `file_size_hint` lets callers pass `uploaded_file.size` when
    available so we can reject oversized files before PyMuPDF ever
    opens them.
    """
    size = file_size_hint if file_size_hint is not None else len(file_bytes)
    if size == 0:
        return ExtractionResult(success=False, error="That PDF appears to be empty (0 bytes).")
    if size > MAX_PDF_SIZE_BYTES:
        mb = size / (1024 * 1024)
        return ExtractionResult(
            success=False,
            error=f"That PDF is too large ({mb:.1f} MB). Please upload a file under "
            f"{MAX_PDF_SIZE_BYTES // (1024 * 1024)} MB.",
        )

    try:
        doc = pymupdf.open(stream=file_bytes, filetype="pdf")
    except Exception:
        return ExtractionResult(
            success=False,
            error="We couldn't open that file — it may be corrupted or not a valid PDF.",
        )

    try:
        if doc.is_encrypted:
            # Try an empty password first (some "protected" PDFs only
            # restrict editing, not reading); otherwise give up cleanly.
            if not doc.authenticate(""):
                return ExtractionResult(
                    success=False,
                    error="This PDF is password-protected. Please upload an unlocked copy.",
                )

        page_count = doc.page_count
        if page_count == 0:
            return ExtractionResult(success=False, error="That PDF has no pages.")

        raw_pages = [page.get_text("text") for page in doc]
        raw_text = "\n\n".join(raw_pages)
        cleaned = clean_resume_text(raw_text)
        n_words = word_count(cleaned)

        if _looks_image_only(doc, n_words):
            return ExtractionResult(
                success=False,
                error=(
                    "This PDF looks like a scanned image rather than selectable text, "
                    "so we can't read it yet. Please upload a text-based PDF, or paste "
                    "your resume text directly."
                ),
                page_count=page_count,
                likely_image_only=True,
            )

        if n_words < MIN_RESUME_WORDS:
            return ExtractionResult(
                success=False,
                error=(
                    f"We could only extract {n_words} words from this PDF — that's too "
                    "little to analyze. Try pasting your resume text instead."
                ),
                page_count=page_count,
            )

        return ExtractionResult(success=True, text=cleaned, page_count=page_count)

    except Exception:
        return ExtractionResult(
            success=False,
            error="Something went wrong while reading that PDF. Please try a different file.",
        )
    finally:
        doc.close()


def extract_text_from_uploaded_file(uploaded_file) -> ExtractionResult:
    """Convenience wrapper for a Streamlit UploadedFile object.

    Runs the lightweight pre-checks in utils.validators first, then
    delegates to extract_text_from_pdf_bytes for the real parsing.
    """
    ok, err = validate_uploaded_pdf(uploaded_file)
    if not ok:
        return ExtractionResult(success=False, error=err)

    file_bytes = uploaded_file.getvalue()
    return extract_text_from_pdf_bytes(file_bytes, file_size_hint=getattr(uploaded_file, "size", None))
