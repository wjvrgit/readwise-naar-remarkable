#!/usr/bin/env python3
"""Main synchronization orchestrator for Readwise to reMarkable sync."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

import requests

from config import Config
from converter import DocumentConverter
from readwise_api import ReadwiseAPI
from tracker import ExportTracker
from uploader import RemarkableUploader

logger = logging.getLogger(__name__)


class ReadwiseRemarkableSync:
    """Main synchronization orchestrator."""

    def __init__(self, config_path: Path | None = None, dry_run: bool = False) -> None:
        self.dry_run = dry_run
        self.config = Config(config_path, validate=not dry_run)
        self.tracker = ExportTracker()
        self.readwise = ReadwiseAPI(self.config.readwise_token)
        self.converter = DocumentConverter()

        # In dry-run mode, skip uploader initialization (requires rmapi)
        if not dry_run:
            self.uploader = RemarkableUploader(
                self.config.rmapi_path,
                self.config.remarkable_folder,
            )
        else:
            self.uploader = None  # type: ignore[assignment]

        self.temp_dir = Path(__file__).parent / "temp"
        self.temp_dir.mkdir(exist_ok=True)

    def sync(self) -> None:
        """Main synchronization process."""
        if self.dry_run:
            logger.info("=== DRY RUN MODE - No changes will be made ===")

        logger.info("Starting Readwise to reMarkable sync...")
        logger.info(
            "Looking for documents tagged '%s' in locations: %s",
            self.config.tag,
            ", ".join(self.config.locations),
        )

        try:
            # Get documents from Readwise
            documents = self.readwise.get_documents(
                self.config.locations,
                self.config.tag,
            )
            logger.info("Found %d documents with tag '%s'", len(documents), self.config.tag)

            if not documents:
                logger.info("No documents to sync.")
                return

            # Filter out already exported documents
            new_documents = [
                doc for doc in documents if not self.tracker.is_exported(doc["id"])
            ]
            logger.info("Found %d new documents to sync", len(new_documents))

            if not new_documents:
                logger.info("All documents have already been exported.")
                return

            # Process each document
            for i, doc in enumerate(new_documents, 1):
                logger.info("Processing document %d/%d: %s", i, len(new_documents), doc["title"])

                try:
                    self._process_document(doc)
                except Exception as e:
                    logger.error("Failed to process document '%s': %s", doc["title"], e)
                    continue

            logger.info("Sync completed! Processed %d documents.", len(new_documents))

        except Exception as e:
            logger.error("Sync failed: %s", e)
            raise
        finally:
            # Clean up temp files
            self._cleanup_temp_files()

    def _process_document(self, doc: dict) -> None:
        """Process a single document."""
        doc_id = doc["id"]
        title = doc["title"]
        author = doc.get("author", "Unknown")
        category = doc.get("category", "article")
        source_url = doc.get("source_url", "")

        clean_title = DocumentConverter.clean_filename(title)

        # In dry-run mode, just show what would happen
        if self.dry_run:
            if category == "pdf":
                logger.info("[DRY RUN] Would download PDF from: %s", source_url or "(no URL)")
                logger.info("[DRY RUN] Would upload PDF: %s.pdf", clean_title)
            else:
                logger.info("[DRY RUN] Would fetch HTML content for: %s", title)
                logger.info("[DRY RUN] Would convert to EPUB: %s.epub", clean_title)
                logger.info("[DRY RUN] Would upload EPUB to folder: %s", self.config.remarkable_folder)
            logger.info("[DRY RUN] Would mark as exported: %s (ID: %s)", title, doc_id)
            return

        if category == "pdf":
            # Download PDF from source URL
            if not source_url:
                logger.warning("No source URL for PDF: %s", title)
                return

            pdf_path = self.temp_dir / f"{clean_title}.pdf"
            try:
                logger.info("Downloading PDF: %s", title)
                response = requests.get(source_url, timeout=30, stream=True)
                response.raise_for_status()

                with Path.open(pdf_path, "wb") as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        f.write(chunk)

                # Upload PDF directly to reMarkable
                upload_success = self.uploader.upload_file(pdf_path)
                if upload_success:
                    self.tracker.mark_exported(doc_id, title)
                    logger.info("Successfully synced PDF: %s", title)
                else:
                    logger.error("Failed to upload PDF: %s", title)
                return

            except Exception as e:
                logger.error("Failed to download PDF %s: %s", title, e)
                return

        # Get HTML content - need to fetch separately as initial list doesn't include it
        html_content = doc.get("html_content", "")
        if not html_content:
            logger.debug("Fetching HTML content for: %s", title)
            html_content = self.readwise.get_document_content(doc_id)
            if not html_content:
                logger.warning("No HTML content available for: %s", title)
                return

        # Convert to EPUB
        epub_path = self.temp_dir / f"{clean_title}.epub"
        try:
            self.converter.html_to_epub(html_content, title, author, epub_path)
        except Exception as e:
            logger.error("Failed to convert to EPUB: %s", e)
            return

        # Upload to reMarkable
        upload_success = self.uploader.upload_file(epub_path)
        if upload_success:
            self.tracker.mark_exported(doc_id, title)
            logger.info("Successfully synced: %s", title)
        else:
            logger.error("Failed to upload: %s", title)
            return  # Don't mark as exported if upload failed

    def _cleanup_temp_files(self) -> None:
        """Clean up temporary files."""
        try:
            for file_path in self.temp_dir.glob("*.epub"):
                file_path.unlink()
            for file_path in self.temp_dir.glob("*.pdf"):
                file_path.unlink()
        except Exception as e:
            logger.warning("Could not clean up temp files: %s", e)


def setup_logging(verbose: bool = False) -> None:
    """Configure logging for the application."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def cmd_sync(args: argparse.Namespace) -> int:
    """Run the Readwise to reMarkable sync."""
    try:
        sync = ReadwiseRemarkableSync(dry_run=args.dry_run)
        sync.sync()
        return 0
    except KeyboardInterrupt:
        logger.info("Sync interrupted by user.")
        return 0
    except Exception as e:
        logger.error("Error: %s", e)
        return 1


def cmd_highlights(args: argparse.Namespace) -> int:
    """Upload highlights from reMarkable to Readwise."""
    from highlights import HighlightUploader

    try:
        config = Config(validate=False)  # Only need the token
        with HighlightUploader(config.readwise_token) as uploader:
            success = uploader.sync_from_file(
                Path(args.file),
                dry_run=args.dry_run,
            )
            return 0 if success else 1
    except KeyboardInterrupt:
        logger.info("Upload interrupted by user.")
        return 0
    except Exception as e:
        logger.error("Error: %s", e)
        return 1


def main() -> int:
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Bidirectional sync between Readwise and reMarkable",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s sync                    Sync documents from Readwise to reMarkable
  %(prog)s sync --dry-run          Preview sync without making changes
  %(prog)s highlights hl.json      Upload highlights to Readwise
  %(prog)s highlights hl.json -n   Preview highlight upload
        """,
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="Enable verbose logging")

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Sync command (Readwise -> reMarkable)
    sync_parser = subparsers.add_parser(
        "sync",
        help="Sync documents from Readwise Reader to reMarkable",
    )
    sync_parser.add_argument(
        "-n", "--dry-run",
        action="store_true",
        help="Show what would be synced without making changes",
    )
    sync_parser.set_defaults(func=cmd_sync)

    # Highlights command (reMarkable -> Readwise)
    hl_parser = subparsers.add_parser(
        "highlights",
        help="Upload highlights from reMarkable to Readwise",
    )
    hl_parser.add_argument(
        "file",
        help="Path to remarking JSON export file (hl.json)",
    )
    hl_parser.add_argument(
        "-n", "--dry-run",
        action="store_true",
        help="Show what would be uploaded without making changes",
    )
    hl_parser.set_defaults(func=cmd_highlights)

    args = parser.parse_args()
    setup_logging(args.verbose)

    # Default to sync if no command given
    if args.command is None:
        args.dry_run = False
        args.func = cmd_sync

    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
