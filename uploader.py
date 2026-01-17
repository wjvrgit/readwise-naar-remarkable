#!/usr/bin/env python3
"""reMarkable uploader using rmapi."""

import logging
import os
import subprocess
from pathlib import Path

logger = logging.getLogger(__name__)


class RemarkableUploader:
    """Handles uploading files to reMarkable using rmapi."""

    def __init__(self, rmapi_path: str, folder: str) -> None:
        self.rmapi_path = rmapi_path
        self.folder = folder
        self._ensure_rmapi_available()
        self._ensure_folder_exists()

    def _ensure_rmapi_available(self) -> None:
        """Check if rmapi is available."""
        try:
            subprocess.run(
                [self.rmapi_path, "version"],
                capture_output=True,
                check=True,
            )
        except (subprocess.CalledProcessError, FileNotFoundError):
            msg = (
                "rmapi not found or not working. Please install rmapi "
                "and ensure it's in PATH or set the correct path in config."
            )
            raise RuntimeError(msg)

    def _ensure_folder_exists(self) -> None:
        """Ensure the target folder exists on reMarkable."""
        try:
            # Check if folder exists
            result = subprocess.run(
                [self.rmapi_path, "find", self.folder],
                capture_output=True,
                text=True,
                check=False,
            )

            if result.returncode != 0 or not result.stdout.strip():
                # Create folder
                logger.info("Creating folder '%s' on reMarkable...", self.folder)
                subprocess.run([self.rmapi_path, "mkdir", self.folder], check=True)
        except subprocess.CalledProcessError as e:
            logger.warning("Could not ensure folder exists: %s", e)

    def upload_file(self, file_path: Path) -> bool:
        """Upload a file to reMarkable."""
        try:
            logger.debug("Uploading %s to reMarkable...", file_path.name)

            # Change to temp directory to ensure relative path upload
            original_cwd = Path.cwd()
            try:
                os.chdir(file_path.parent)
                cmd = [self.rmapi_path, "put", file_path.name, self.folder]
                subprocess.run(cmd, capture_output=True, text=True, check=True)
            finally:
                os.chdir(original_cwd)

            logger.debug("Successfully uploaded %s", file_path.name)
            return True

        except subprocess.CalledProcessError as e:
            logger.error("Failed to upload %s: %s", file_path.name, e)
            if e.stderr:
                logger.error("Error output: %s", e.stderr)
            return False
