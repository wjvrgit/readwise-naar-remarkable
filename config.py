#!/usr/bin/env python3
"""Configuration management for the Readwise to reMarkable sync tool."""

import configparser
import logging
import shutil
import sys
from pathlib import Path

logger = logging.getLogger(__name__)


class ConfigError(Exception):
    """Configuration error."""

    pass


class Config:
    """Configuration management for the sync tool."""

    VALID_LOCATIONS = {"new", "later", "shortlist", "archive", "feed"}

    def __init__(self, config_path: Path | None = None, validate: bool = True) -> None:
        if config_path is None:
            config_path = Path(__file__).parent / "config.cfg"

        self.config_path = config_path
        self.config = configparser.ConfigParser()
        self.load_config()

        if validate:
            self.validate()

    def load_config(self) -> None:
        """Load configuration from config.cfg file."""
        if not self.config_path.exists():
            self.create_default_config()

        self.config.read(self.config_path)

    def validate(self) -> None:
        """Validate configuration values."""
        errors: list[str] = []

        # Validate Readwise token
        token = self.readwise_token
        if not token or token == "your_readwise_access_token_here":
            errors.append("Readwise access token is not configured. Edit config.cfg and add your token.")
        elif len(token) < 20:
            errors.append("Readwise access token appears to be invalid (too short).")

        # Validate locations
        invalid_locations = set(self.locations) - self.VALID_LOCATIONS
        if invalid_locations:
            errors.append(
                f"Invalid locations: {', '.join(invalid_locations)}. "
                f"Valid options: {', '.join(sorted(self.VALID_LOCATIONS))}"
            )

        # Validate rmapi availability
        rmapi = self.rmapi_path
        if not shutil.which(rmapi):
            errors.append(
                f"rmapi not found at '{rmapi}'. "
                "Please install rmapi (https://github.com/juruen/rmapi) or update the path in config.cfg"
            )

        if errors:
            for error in errors:
                logger.error("Config error: %s", error)
            raise ConfigError("\n".join(errors))

    def create_default_config(self) -> None:
        """Create a default configuration file."""
        default_config = """[readwise]
access_token = your_readwise_access_token_here

[remarkable]
rmapi_path = rmapi
folder = Readwise

[sync]
locations = new,later,shortlist
tag = remarkable
"""
        with Path.open(self.config_path, "w") as f:
            f.write(default_config)

        logger.info("Created default config at %s", self.config_path)
        logger.info("Please edit the config file with your settings and run again.")
        sys.exit(1)

    @property
    def readwise_token(self) -> str:
        return self.config.get("readwise", "access_token")

    @property
    def rmapi_path(self) -> str:
        return self.config.get("remarkable", "rmapi_path", fallback="rmapi")

    @property
    def remarkable_folder(self) -> str:
        return self.config.get("remarkable", "folder", fallback="Readwise")

    @property
    def locations(self) -> list[str]:
        locations_str = self.config.get(
            "sync",
            "locations",
            fallback="new,later,shortlist",
        )
        return [loc.strip() for loc in locations_str.split(",")]

    @property
    def tag(self) -> str:
        return self.config.get("sync", "tag", fallback="remarkable")
