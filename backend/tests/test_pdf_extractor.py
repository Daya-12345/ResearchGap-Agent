"""
Unit tests for the PDFExtractorService.

Tests extraction of text, page count, and metadata from PDF files,
as well as error handling for corrupted and nonexistent files.
"""

import os
import tempfile

import pymupdf
import pytest

from app.services.pdf_extractor import (
    ExtractionResult,
    PDFExtractionError,
    PDFExtractorService,
)

service = PDFExtractorService()


def _write_temp_pdf(text: str = "Hello PDF", num_pages: int = 1) -> str:
    """Helper: create a temporary PDF file and return its path."""
    doc = pymupdf.open()
    for i in range(num_pages):
        page = doc.new_page()
        page_text = text if num_pages == 1 else f"{text} page {i + 1}"
        page.insert_text((72, 72), page_text)
    fd, path = tempfile.mkstemp(suffix=".pdf")
    os.close(fd)
    doc.save(path)
    doc.close()
    return path


# ── Successful extraction ────────────────────────────────────────────────────


def test_extract_valid_pdf():
    path = _write_temp_pdf("Research findings")
    try:
        result = service.extract(path)
        assert isinstance(result, ExtractionResult)
        assert "Research findings" in result.text
        assert result.page_count == 1
    finally:
        os.remove(path)


def test_extract_multipage_pdf():
    path = _write_temp_pdf("Content", num_pages=3)
    try:
        result = service.extract(path)
        assert result.page_count == 3
        assert "Content page 1" in result.text
        assert "Content page 2" in result.text
        assert "Content page 3" in result.text
    finally:
        os.remove(path)


def test_extract_metadata():
    """PDF metadata fields should be captured when present."""
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), "With metadata")
    doc.set_metadata({"title": "Test Title", "author": "Test Author"})
    fd, path = tempfile.mkstemp(suffix=".pdf")
    os.close(fd)
    doc.save(path)
    doc.close()

    try:
        result = service.extract(path)
        assert result.metadata.get("title") == "Test Title"
        assert result.metadata.get("author") == "Test Author"
    finally:
        os.remove(path)


# ── Error handling ───────────────────────────────────────────────────────────


def test_extract_corrupted_file():
    """Random bytes should raise PDFExtractionError."""
    fd, path = tempfile.mkstemp(suffix=".pdf")
    os.write(fd, b"this is not a pdf at all")
    os.close(fd)
    try:
        with pytest.raises(PDFExtractionError, match="Cannot open PDF file"):
            service.extract(path)
    finally:
        os.remove(path)


def test_extract_nonexistent_file():
    """A missing file path should raise PDFExtractionError."""
    with pytest.raises(PDFExtractionError, match="Cannot open PDF file"):
        service.extract("/nonexistent/path/fake.pdf")


# ── Validate helper ─────────────────────────────────────────────────────────


def test_validate_valid_pdf():
    path = _write_temp_pdf()
    try:
        service.validate_pdf(path)  # Should not raise
    finally:
        os.remove(path)


def test_validate_invalid_file():
    fd, path = tempfile.mkstemp(suffix=".pdf")
    os.write(fd, b"not a pdf")
    os.close(fd)
    try:
        with pytest.raises(PDFExtractionError, match="not a valid PDF"):
            service.validate_pdf(path)
    finally:
        os.remove(path)
