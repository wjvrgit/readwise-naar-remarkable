"""Tests for tracker module."""

from pathlib import Path

import pytest

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from tracker import ExportTracker


class TestExportTracker:
    """Tests for ExportTracker class."""

    def test_new_tracker_is_empty(self, tmp_path: Path) -> None:
        """Test that a new tracker has no exported docs."""
        tracker_file = tmp_path / "exported.txt"
        tracker = ExportTracker(tracker_file)

        assert not tracker.is_exported("doc123")
        assert len(tracker.exported_docs) == 0

    def test_mark_exported(self, tmp_path: Path) -> None:
        """Test marking a document as exported."""
        tracker_file = tmp_path / "exported.txt"
        tracker = ExportTracker(tracker_file)

        tracker.mark_exported("doc123", "Test Document")

        assert tracker.is_exported("doc123")
        assert not tracker.is_exported("other_doc")

    def test_persistence(self, tmp_path: Path) -> None:
        """Test that exports persist across tracker instances."""
        tracker_file = tmp_path / "exported.txt"

        # First tracker marks a document
        tracker1 = ExportTracker(tracker_file)
        tracker1.mark_exported("doc123", "Test Document")

        # Second tracker should see it
        tracker2 = ExportTracker(tracker_file)
        assert tracker2.is_exported("doc123")

    def test_multiple_exports(self, tmp_path: Path) -> None:
        """Test exporting multiple documents."""
        tracker_file = tmp_path / "exported.txt"
        tracker = ExportTracker(tracker_file)

        tracker.mark_exported("doc1", "First Doc")
        tracker.mark_exported("doc2", "Second Doc")
        tracker.mark_exported("doc3", "Third Doc")

        assert tracker.is_exported("doc1")
        assert tracker.is_exported("doc2")
        assert tracker.is_exported("doc3")
        assert not tracker.is_exported("doc4")

    def test_file_format(self, tmp_path: Path) -> None:
        """Test that the file format includes timestamp and title."""
        tracker_file = tmp_path / "exported.txt"
        tracker = ExportTracker(tracker_file)

        tracker.mark_exported("doc123", "Test Document")

        content = tracker_file.read_text()
        assert "doc123" in content
        assert "Test Document" in content
        # Should have ISO timestamp format
        assert "-" in content  # Date separator
        assert ":" in content  # Time separator

    def test_ignores_comments(self, tmp_path: Path) -> None:
        """Test that lines starting with # are ignored."""
        tracker_file = tmp_path / "exported.txt"
        tracker_file.write_text("""# This is a comment
2024-01-01T00:00:00+00:00 - Test Doc (doc123)
# Another comment
""")

        tracker = ExportTracker(tracker_file)

        assert tracker.is_exported("doc123")
        assert len(tracker.exported_docs) == 1

    def test_handles_empty_lines(self, tmp_path: Path) -> None:
        """Test that empty lines are handled gracefully."""
        tracker_file = tmp_path / "exported.txt"
        tracker_file.write_text("""2024-01-01T00:00:00+00:00 - Test Doc (doc123)

2024-01-01T00:00:00+00:00 - Another Doc (doc456)

""")

        tracker = ExportTracker(tracker_file)

        assert tracker.is_exported("doc123")
        assert tracker.is_exported("doc456")
        assert len(tracker.exported_docs) == 2
