"""Tests for config module."""

import tempfile
from pathlib import Path

import pytest

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from config import Config, ConfigError


class TestConfig:
    """Tests for Config class."""

    def test_load_existing_config(self, tmp_path: Path) -> None:
        """Test loading an existing config file."""
        config_file = tmp_path / "config.cfg"
        config_file.write_text("""[readwise]
access_token = test_token_12345678901234567890

[remarkable]
rmapi_path = /usr/bin/rmapi
folder = TestFolder

[sync]
locations = new,later
tag = test-tag
""")

        config = Config(config_file, validate=False)

        assert config.readwise_token == "test_token_12345678901234567890"
        assert config.rmapi_path == "/usr/bin/rmapi"
        assert config.remarkable_folder == "TestFolder"
        assert config.locations == ["new", "later"]
        assert config.tag == "test-tag"

    def test_default_values(self, tmp_path: Path) -> None:
        """Test that default values are used when not specified."""
        config_file = tmp_path / "config.cfg"
        config_file.write_text("""[readwise]
access_token = test_token_12345678901234567890
""")

        config = Config(config_file, validate=False)

        assert config.rmapi_path == "rmapi"
        assert config.remarkable_folder == "Readwise"
        assert config.tag == "remarkable"

    def test_locations_parsing(self, tmp_path: Path) -> None:
        """Test that locations are parsed correctly with whitespace."""
        config_file = tmp_path / "config.cfg"
        config_file.write_text("""[readwise]
access_token = test_token_12345678901234567890

[sync]
locations = new , later , archive
""")

        config = Config(config_file, validate=False)

        assert config.locations == ["new", "later", "archive"]

    def test_validation_fails_for_placeholder_token(self, tmp_path: Path) -> None:
        """Test that validation fails for placeholder token."""
        config_file = tmp_path / "config.cfg"
        config_file.write_text("""[readwise]
access_token = your_readwise_access_token_here
""")

        with pytest.raises(ConfigError) as exc_info:
            Config(config_file, validate=True)

        assert "not configured" in str(exc_info.value)

    def test_validation_fails_for_short_token(self, tmp_path: Path) -> None:
        """Test that validation fails for too short token."""
        config_file = tmp_path / "config.cfg"
        config_file.write_text("""[readwise]
access_token = short
""")

        with pytest.raises(ConfigError) as exc_info:
            Config(config_file, validate=True)

        assert "invalid" in str(exc_info.value).lower()

    def test_validation_fails_for_invalid_locations(self, tmp_path: Path) -> None:
        """Test that validation fails for invalid locations."""
        config_file = tmp_path / "config.cfg"
        config_file.write_text("""[readwise]
access_token = test_token_12345678901234567890

[sync]
locations = new,invalid_location,later
""")

        with pytest.raises(ConfigError) as exc_info:
            Config(config_file, validate=True)

        assert "invalid_location" in str(exc_info.value).lower()

    def test_valid_locations(self) -> None:
        """Test that all valid locations are defined."""
        expected_locations = {"new", "later", "shortlist", "archive", "feed"}
        assert Config.VALID_LOCATIONS == expected_locations
