"""Tests for highlights module."""

import json
from pathlib import Path

import pytest

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from highlights import HighlightUploader


class TestHighlightUploader:
    """Tests for HighlightUploader class."""

    def test_load_highlights_from_valid_file(self, tmp_path: Path) -> None:
        """Test loading highlights from a valid JSON file."""
        hl_file = tmp_path / "hl.json"
        hl_file.write_text(json.dumps({
            "documents": [
                {"id": "doc1", "name": "First Book"},
                {"id": "doc2", "name": "Second Book"},
            ],
            "highlights": [
                {"text": "This is a highlight", "document_id": "doc1", "page_number": 42},
                {"text": "Another highlight", "document_id": "doc2", "page_number": 100},
            ],
        }))

        uploader = HighlightUploader("test_token")
        highlights = uploader.load_highlights_from_file(hl_file)

        assert len(highlights) == 2
        assert highlights[0]["text"] == "This is a highlight"
        assert highlights[0]["title"] == "First Book"
        assert highlights[0]["location"] == 42
        assert highlights[1]["text"] == "Another highlight"
        assert highlights[1]["title"] == "Second Book"

    def test_skips_empty_highlights(self, tmp_path: Path) -> None:
        """Test that empty highlight texts are skipped."""
        hl_file = tmp_path / "hl.json"
        hl_file.write_text(json.dumps({
            "documents": [{"id": "doc1", "name": "Book"}],
            "highlights": [
                {"text": "Valid highlight", "document_id": "doc1"},
                {"text": "", "document_id": "doc1"},
                {"text": "   ", "document_id": "doc1"},
            ],
        }))

        uploader = HighlightUploader("test_token")
        highlights = uploader.load_highlights_from_file(hl_file)

        assert len(highlights) == 1
        assert highlights[0]["text"] == "Valid highlight"

    def test_handles_missing_page_number(self, tmp_path: Path) -> None:
        """Test that highlights without page numbers work."""
        hl_file = tmp_path / "hl.json"
        hl_file.write_text(json.dumps({
            "documents": [{"id": "doc1", "name": "Book"}],
            "highlights": [
                {"text": "Highlight without page", "document_id": "doc1"},
            ],
        }))

        uploader = HighlightUploader("test_token")
        highlights = uploader.load_highlights_from_file(hl_file)

        assert len(highlights) == 1
        assert "location" not in highlights[0]
        assert "location_type" not in highlights[0]

    def test_includes_notes(self, tmp_path: Path) -> None:
        """Test that notes are included in highlights."""
        hl_file = tmp_path / "hl.json"
        hl_file.write_text(json.dumps({
            "documents": [{"id": "doc1", "name": "Book"}],
            "highlights": [
                {"text": "Highlight", "document_id": "doc1", "note": "My note"},
            ],
        }))

        uploader = HighlightUploader("test_token")
        highlights = uploader.load_highlights_from_file(hl_file)

        assert len(highlights) == 1
        assert highlights[0]["note"] == "My note"

    def test_file_not_found(self, tmp_path: Path) -> None:
        """Test that FileNotFoundError is raised for missing file."""
        uploader = HighlightUploader("test_token")

        with pytest.raises(FileNotFoundError):
            uploader.load_highlights_from_file(tmp_path / "nonexistent.json")

    def test_handles_unknown_document(self, tmp_path: Path) -> None:
        """Test that highlights with unknown documents get default title."""
        hl_file = tmp_path / "hl.json"
        hl_file.write_text(json.dumps({
            "documents": [],
            "highlights": [
                {"text": "Orphan highlight", "document_id": "unknown_doc"},
            ],
        }))

        uploader = HighlightUploader("test_token")
        highlights = uploader.load_highlights_from_file(hl_file)

        assert len(highlights) == 1
        assert highlights[0]["title"] == "Unknown Document"

    def test_dry_run_does_not_upload(self, tmp_path: Path) -> None:
        """Test that dry run doesn't actually upload."""
        hl_file = tmp_path / "hl.json"
        hl_file.write_text(json.dumps({
            "documents": [{"id": "doc1", "name": "Book"}],
            "highlights": [
                {"text": "Test highlight", "document_id": "doc1"},
            ],
        }))

        uploader = HighlightUploader("test_token")
        result = uploader.sync_from_file(hl_file, dry_run=True)

        assert result is True

    def test_context_manager(self) -> None:
        """Test that context manager works correctly."""
        with HighlightUploader("test_token") as uploader:
            assert uploader._session is None  # Session is lazy-loaded

        # After context manager exits, session should be closed
        assert uploader._session is None

    def test_highlight_format(self, tmp_path: Path) -> None:
        """Test that highlight format matches Readwise API requirements."""
        hl_file = tmp_path / "hl.json"
        hl_file.write_text(json.dumps({
            "documents": [{"id": "doc1", "name": "Test Book"}],
            "highlights": [
                {"text": "Test", "document_id": "doc1", "page_number": 10},
            ],
        }))

        uploader = HighlightUploader("test_token")
        highlights = uploader.load_highlights_from_file(hl_file)

        hl = highlights[0]
        assert "text" in hl
        assert "title" in hl
        assert "source_type" in hl
        assert hl["source_type"] == "remarkable"
        assert "category" in hl
        assert hl["category"] == "books"
