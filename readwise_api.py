#!/usr/bin/env python3
"""Readwise Reader API client with rate limiting."""

import logging
import time
from typing import Any

import requests

logger = logging.getLogger(__name__)


class ReadwiseAPI:
    """Readwise Reader API client with rate limiting."""

    def __init__(self, access_token: str) -> None:
        self.access_token = access_token
        self.base_url = "https://readwise.io/api/v3"
        self._session: requests.Session | None = None

        # Rate limiting: 20 requests per minute = 3.1 seconds between requests
        self.min_request_interval = 3.1
        self.last_request_time = 0.0

    @property
    def session(self) -> requests.Session:
        """Lazy-loaded session with proper headers."""
        if self._session is None:
            self._session = requests.Session()
            self._session.headers.update(
                {
                    "Authorization": f"Token {self.access_token}",
                    "Content-Type": "application/json",
                },
            )
        return self._session

    def close(self) -> None:
        """Close the session and release resources."""
        if self._session is not None:
            self._session.close()
            self._session = None

    def __enter__(self) -> "ReadwiseAPI":
        """Context manager entry."""
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Context manager exit - close session."""
        self.close()

    def _rate_limit(self) -> None:
        """Implement rate limiting for Readwise API."""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time

        if time_since_last < self.min_request_interval:
            sleep_time = self.min_request_interval - time_since_last
            time.sleep(sleep_time)

        self.last_request_time = time.time()

    def _make_request(self, method: str, url: str, **kwargs: Any) -> requests.Response:
        """Make a rate-limited request with exponential backoff on errors."""
        max_retries = 5
        base_delay = 2

        for attempt in range(max_retries):
            self._rate_limit()

            try:
                response = self.session.request(method, url, **kwargs)

                if response.status_code == 429:  # Rate limited
                    retry_after = int(
                        response.headers.get("Retry-After", base_delay * (2**attempt)),
                    )
                    logger.warning("Readwise API rate limited. Waiting %d seconds...", retry_after)
                    time.sleep(retry_after)
                    continue

                response.raise_for_status()
                return response

            except requests.exceptions.RequestException as e:
                if attempt == max_retries - 1:
                    raise

                delay = base_delay * (2**attempt)
                logger.warning("Readwise API request failed (attempt %d): %s", attempt + 1, e)
                logger.debug("Retrying in %d seconds...", delay)
                time.sleep(delay)

        msg = "Max retries exceeded for Readwise API"
        raise Exception(msg)

    def get_documents(self, locations: list[str], tag: str) -> list[dict[str, Any]]:
        """Fetch documents with specified locations and tag."""
        all_documents = []

        for location in locations:
            logger.debug("Fetching documents from location: %s", location)
            page_cursor = None

            while True:
                params = {"location": location, "tag": tag, "withHtmlContent": "false"}

                if page_cursor:
                    params["pageCursor"] = page_cursor

                response = self._make_request(
                    "GET",
                    f"{self.base_url}/list/",
                    params=params,
                )
                data = response.json()

                # Filter documents by tag
                for doc in data.get("results", []):
                    doc_tags = doc.get("tags", {})
                    if isinstance(doc_tags, dict):
                        # Convert dict format to list for easier checking
                        tag_list = list(doc_tags.keys())
                    else:
                        tag_list = doc_tags if isinstance(doc_tags, list) else []

                    if tag in tag_list:
                        all_documents.append(doc)

                page_cursor = data.get("nextPageCursor")
                if not page_cursor:
                    break

        return all_documents

    def get_document_content(self, doc_id: str) -> str:
        """Get the HTML content of a specific document."""
        params = {"id": doc_id, "withHtmlContent": "true"}
        response = self._make_request("GET", f"{self.base_url}/list/", params=params)
        data = response.json()

        if data.get("results"):
            return data["results"][0].get("html_content", "")

        return ""
