#!/usr/bin/env python3
"""Upload reMarkable highlights to Readwise.

This module handles the reverse sync: extracting highlights from reMarkable
(via remarking) and uploading them to Readwise.

Requires: remarking (https://github.com/lucasrla/remarking) to export highlights.
"""

import json
import logging
from pathlib import Path
from typing import Any

import requests

logger = logging.getLogger(__name__)


class HighlightUploader:
    """Upload reMarkable highlights to Readwise."""

    READWISE_HIGHLIGHTS_URL = "https://readwise.io/api/v2/highlights/"

    def __init__(self, readwise_token: str) -> None:
        self.readwise_token = readwise_token
        self._session: requests.Session | None = None

    @property
    def session(self) -> requests.Session:
        """Lazy-loaded session with proper headers."""
        if self._session is None:
            self._session = requests.Session()
            self._session.headers.update(
                {
                    "Authorization": f"Token {self.readwise_token}",
                    "Content-Type": "application/json",
                },
            )
        return self._session

    def close(self) -> None:
        """Close the session and release resources."""
        if self._session is not None:
            self._session.close()
            self._session = None

    def __enter__(self) -> "HighlightUploader":
        """Context manager entry."""
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Context manager exit - close session."""
        self.close()

    def load_highlights_from_file(self, highlights_file: Path) -> list[dict[str, Any]]:
        """Load highlights from a remarking JSON export file.

        Args:
            highlights_file: Path to the hl.json file from remarking

        Returns:
            List of highlight dictionaries ready for Readwise
        """
        if not highlights_file.exists():
            raise FileNotFoundError(f"Highlights file not found: {highlights_file}")

        with open(highlights_file, encoding="utf-8") as f:
            data = json.load(f)

        highlights = []
        documents = {doc["id"]: doc for doc in data.get("documents", [])}

        for hl in data.get("highlights", []):
            text = hl.get("text", "").strip()
            if not text:
                continue

            doc_id = hl.get("document_id")
            doc = documents.get(doc_id, {})
            doc_name = doc.get("name", "Unknown Document")

            highlight_entry = {
                "text": text,
                "title": doc_name,
                "source_type": "remarkable",
                "category": "books",
            }

            # Add page number if available
            page_number = hl.get("page_number")
            if page_number is not None:
                highlight_entry["location_type"] = "page"
                highlight_entry["location"] = page_number

            # Add note if available
            note = hl.get("note", "").strip()
            if note:
                highlight_entry["note"] = note

            highlights.append(highlight_entry)

        return highlights

    def upload_highlights(
        self,
        highlights: list[dict[str, Any]],
        dry_run: bool = False,
    ) -> bool:
        """Upload highlights to Readwise.

        Args:
            highlights: List of highlight dictionaries
            dry_run: If True, don't actually upload

        Returns:
            True if upload was successful (or dry run)
        """
        if not highlights:
            logger.info("No highlights to upload")
            return True

        if dry_run:
            logger.info("[DRY RUN] Would upload %d highlights to Readwise:", len(highlights))
            for i, hl in enumerate(highlights[:5], 1):
                text_preview = hl["text"][:50] + "..." if len(hl["text"]) > 50 else hl["text"]
                logger.info("[DRY RUN]   %d. '%s' from '%s'", i, text_preview, hl["title"])
            if len(highlights) > 5:
                logger.info("[DRY RUN]   ... and %d more", len(highlights) - 5)
            return True

        logger.info("Uploading %d highlights to Readwise...", len(highlights))

        payload = {"highlights": highlights}

        try:
            response = self.session.post(
                self.READWISE_HIGHLIGHTS_URL,
                json=payload,
                timeout=30,
            )
            response.raise_for_status()

            logger.info("Successfully uploaded %d highlights to Readwise", len(highlights))
            return True

        except requests.exceptions.RequestException as e:
            logger.error("Failed to upload highlights: %s", e)
            if hasattr(e, "response") and e.response is not None:
                try:
                    error_detail = e.response.json()
                    logger.error("API error details: %s", error_detail)
                except (json.JSONDecodeError, ValueError):
                    logger.error("Response text: %s", e.response.text)
            return False

    def sync_from_file(
        self,
        highlights_file: Path,
        dry_run: bool = False,
    ) -> bool:
        """Load highlights from file and upload to Readwise.

        Args:
            highlights_file: Path to the remarking JSON export
            dry_run: If True, don't actually upload

        Returns:
            True if successful
        """
        try:
            highlights = self.load_highlights_from_file(highlights_file)
            logger.info("Found %d highlights in %s", len(highlights), highlights_file)
            return self.upload_highlights(highlights, dry_run=dry_run)
        except FileNotFoundError as e:
            logger.error("Highlights file not found: %s", e)
            return False
        except json.JSONDecodeError as e:
            logger.error("Invalid JSON in highlights file: %s", e)
            return False
