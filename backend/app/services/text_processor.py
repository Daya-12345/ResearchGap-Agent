"""
Text processing service for cleaning and preparing
research paper text for further analysis.
"""

import re
from typing import List


class TextProcessor:
    """Process and prepare extracted research paper text."""

    @staticmethod
    def clean_text(text: str) -> str:
        """
        Clean extracted PDF text.

        Removes:
        - Excessive whitespace
        - Repeated blank lines
        - Broken line spacing
        - Non-printable characters
        """

        if not text:
            return ""

        # Remove non-printable characters
        text = re.sub(r"[^\x20-\x7E\n]", " ", text)

        # Replace multiple spaces/tabs with a single space
        text = re.sub(r"[ \t]+", " ", text)

        # Replace 3+ newlines with 2
        text = re.sub(r"\n{3,}", "\n\n", text)

        # Remove spaces around newlines
        text = re.sub(r" *\n *", "\n", text)

        return text.strip()

    @staticmethod
    def normalize_text(text: str) -> str:
        """
        Normalize text formatting for NLP processing.
        """

        if not text:
            return ""

        # Fix words broken across lines with hyphens
        text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)

        # Replace single newlines inside paragraphs with spaces
        text = re.sub(r"(?<!\n)\n(?!\n)", " ", text)

        # Normalize multiple spaces
        text = re.sub(r" +", " ", text)

        return text.strip()

    @staticmethod
    def chunk_text(
        text: str,
        chunk_size: int = 1000,
        overlap: int = 200,
    ) -> List[str]:
        """
        Split text into overlapping chunks.

        Args:
            text: Text to split.
            chunk_size: Maximum characters per chunk.
            overlap: Number of overlapping characters.

        Returns:
            List of text chunks.
        """

        if not text:
            return []

        if chunk_size <= overlap:
            raise ValueError(
                "chunk_size must be greater than overlap"
            )

        chunks = []

        start = 0
        text_length = len(text)

        while start < text_length:
            end = min(start + chunk_size, text_length)

            chunk = text[start:end]

            # Try to end at a sentence boundary
            if end < text_length:
                last_period = chunk.rfind(".")

                if last_period > chunk_size * 0.5:
                    end = start + last_period + 1
                    chunk = text[start:end]

            chunks.append(chunk.strip())

            if end >= text_length:
                break

            start = end - overlap

        return chunks