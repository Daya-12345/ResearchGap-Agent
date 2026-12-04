import pytest

from app.services.text_processor import TextProcessor


class TestTextProcessor:

    def test_clean_text_empty(self):
        assert TextProcessor.clean_text("") == ""

    def test_clean_text_removes_extra_spaces(self):
        text = "Hello     World"

        result = TextProcessor.clean_text(text)

        assert result == "Hello World"

    def test_clean_text_removes_excessive_newlines(self):
        text = "Hello\n\n\n\nWorld"

        result = TextProcessor.clean_text(text)

        assert result == "Hello\n\nWorld"

    def test_normalize_text_fixes_line_breaks(self):
        text = "Machine learning is\nwidely used."

        result = TextProcessor.normalize_text(text)

        assert result == "Machine learning is widely used."

    def test_normalize_text_fixes_hyphenated_words(self):
        text = "Deep learn-\ning models"

        result = TextProcessor.normalize_text(text)

        assert result == "Deep learning models"

    def test_chunk_text_empty(self):
        result = TextProcessor.chunk_text("")

        assert result == []

    def test_chunk_text_creates_multiple_chunks(self):
        text = "A" * 2500

        chunks = TextProcessor.chunk_text(
            text,
            chunk_size=1000,
            overlap=200,
        )

        assert len(chunks) > 1

    def test_chunk_text_invalid_overlap(self):
        with pytest.raises(ValueError):
            TextProcessor.chunk_text(
                "Hello World",
                chunk_size=100,
                overlap=100,
            )

    def test_chunk_text_preserves_content(self):
        text = "This is a research paper. " * 100

        chunks = TextProcessor.chunk_text(
            text,
            chunk_size=500,
            overlap=100,
        )

        assert len(chunks) > 1
        assert all(chunk for chunk in chunks)