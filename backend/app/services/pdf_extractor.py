"""
PDF text extraction service using PyMuPDF.

Provides structured extraction of text, page count, and metadata
from PDF files with graceful error handling for corrupted or
unreadable documents.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pymupdf

class PDFExtractionError(Exception):
    """Raised when a PDF cannot be opened, read, or processed."""


@dataclass
class ExtractionResult:
    """Structured result from PDF text extraction."""

    text: str
    page_count: int
    metadata: dict[str, Any] = field(default_factory=dict)


class PDFExtractorService:
    """Service for extracting text and metadata from PDF files."""

    def extract(self, file_path: str) -> ExtractionResult:
        """
        Open a PDF, extract text page-by-page, and collect metadata.

        Args:
            file_path: Absolute path to the PDF file on disk.

        Returns:
            ExtractionResult with text, page_count, and metadata.

        Raises:
            PDFExtractionError: If the file cannot be opened or read.
        """
        try:
            doc = pymupdf.open(file_path)
        except Exception as exc:
            raise PDFExtractionError(f"Cannot open PDF file: {exc}") from exc

        try:
            page_count = len(doc)
            text_parts: list[str] = []
            for page in doc:
                text_parts.append(str(page.get_text()))

            # Extract basic PDF metadata where available
            raw_meta = doc.metadata or {}
            metadata: dict[str, Any] = {
                key: value
                for key, value in raw_meta.items()
                if value  # omit empty strings / None
            }

            return ExtractionResult(
                text="\n".join(text_parts),
                page_count=page_count,
                metadata=metadata,
            )
        except Exception as exc:
            raise PDFExtractionError(f"Error extracting PDF content: {exc}") from exc
        finally:
            doc.close()

    def validate_pdf(self, file_path: str) -> None:
        """
        Verify that a file is a readable PDF.

        Args:
            file_path: Absolute path to the file.

        Raises:
            PDFExtractionError: If the file is not a valid PDF.
        """
        try:
            doc = pymupdf.open(file_path)
            doc.close()
        except Exception as exc:
            raise PDFExtractionError(f"File is not a valid PDF: {exc}") from exc
