"""Tests for converter module."""

from pathlib import Path

import pytest

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from converter import DocumentConverter


class TestDocumentConverter:
    """Tests for DocumentConverter class."""

    def test_clean_filename_removes_invalid_chars(self) -> None:
        """Test that invalid filename characters are removed."""
        assert DocumentConverter.clean_filename('Test: Document') == 'Test Document'
        assert DocumentConverter.clean_filename('File/Name') == 'FileName'
        assert DocumentConverter.clean_filename('A<B>C') == 'ABC'
        assert DocumentConverter.clean_filename('Path\\To\\File') == 'PathToFile'
        assert DocumentConverter.clean_filename('Question?') == 'Question'
        assert DocumentConverter.clean_filename('Star*') == 'Star'
        assert DocumentConverter.clean_filename('Pipe|Test') == 'PipeTest'
        assert DocumentConverter.clean_filename('"Quoted"') == 'Quoted'

    def test_clean_filename_normalizes_whitespace(self) -> None:
        """Test that multiple spaces are collapsed."""
        assert DocumentConverter.clean_filename('Too   Many   Spaces') == 'Too Many Spaces'
        assert DocumentConverter.clean_filename('  Leading') == 'Leading'
        assert DocumentConverter.clean_filename('Trailing  ') == 'Trailing'

    def test_clean_filename_returns_untitled_for_empty(self) -> None:
        """Test that empty titles become 'Untitled'."""
        assert DocumentConverter.clean_filename('') == 'Untitled'
        assert DocumentConverter.clean_filename('   ') == 'Untitled'
        assert DocumentConverter.clean_filename('???') == 'Untitled'

    def test_html_to_epub_creates_file(self, tmp_path: Path) -> None:
        """Test that html_to_epub creates an EPUB file."""
        converter = DocumentConverter()
        output_path = tmp_path / "test.epub"

        result = converter.html_to_epub(
            "<p>Test content</p>",
            "Test Title",
            "Test Author",
            output_path,
        )

        assert result == output_path
        assert output_path.exists()
        assert output_path.stat().st_size > 0

    def test_html_to_epub_with_empty_content(self, tmp_path: Path) -> None:
        """Test that empty content produces valid EPUB."""
        converter = DocumentConverter()
        output_path = tmp_path / "empty.epub"

        result = converter.html_to_epub(
            "",
            "Empty Document",
            None,
            output_path,
        )

        assert result == output_path
        assert output_path.exists()

    def test_html_to_epub_default_output_path(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that default output path is generated from title."""
        monkeypatch.chdir(tmp_path)
        converter = DocumentConverter()

        result = converter.html_to_epub(
            "<p>Content</p>",
            "My Document",
            "Author",
        )

        assert result.name == "My Document.epub"

    def test_context_manager(self) -> None:
        """Test that context manager works correctly."""
        with DocumentConverter() as converter:
            assert converter.image_fetcher is not None

    def test_determine_image_extension_png(self) -> None:
        """Test PNG detection from magic bytes."""
        converter = DocumentConverter()
        png_bytes = b'\x89PNG\r\n\x1a\n'

        result = converter._determine_image_extension("http://example.com/img", png_bytes)

        assert result == "png"

    def test_determine_image_extension_jpeg(self) -> None:
        """Test JPEG detection from magic bytes."""
        converter = DocumentConverter()
        jpeg_bytes = b'\xff\xd8\xff\xe0'

        result = converter._determine_image_extension("http://example.com/img", jpeg_bytes)

        assert result == "jpg"

    def test_determine_image_extension_gif(self) -> None:
        """Test GIF detection from magic bytes."""
        converter = DocumentConverter()
        gif_bytes = b'GIF89a'

        result = converter._determine_image_extension("http://example.com/img", gif_bytes)

        assert result == "gif"

    def test_determine_image_extension_from_url(self) -> None:
        """Test extension detection from URL when magic bytes don't match."""
        converter = DocumentConverter()
        unknown_bytes = b'unknown data'

        result = converter._determine_image_extension("http://example.com/img.png", unknown_bytes)

        assert result == "png"

    def test_determine_image_extension_default(self) -> None:
        """Test default jpg extension for unknown formats."""
        converter = DocumentConverter()
        unknown_bytes = b'unknown data'

        result = converter._determine_image_extension("http://example.com/img", unknown_bytes)

        assert result == "jpg"
