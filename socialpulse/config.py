"""
Configuration management module for SocialPulse-CLI.

Handles loading, saving, and accessing configuration settings.
Configuration is stored as JSON in ~/.socialpulse/config.json.
"""

import json
import os
from typing import Any, Dict, List, Optional


# ---------------------------------------------------------------------------
# Default configuration values
# ---------------------------------------------------------------------------
DEFAULT_CONFIG = {
    "subreddits": [
        "programming",
        "technology",
        "python",
        "machinelearning",
        "webdev",
    ],
    "hn_limit": 30,
    "gh_trending": True,
    "ph_enabled": True,
    "score_threshold": 5,
    "cluster_threshold": 0.3,
    "cache_hours": 6,
    "sources": ["reddit", "hackernews", "github", "producthunt"],
    "output_format": "md",
    "history_days": 7,
    "request_timeout": 15,
    "user_agent": "SocialPulse-CLI/1.0.0 (https://github.com/socialpulse)",
}


class ConfigError(Exception):
    """Raised when there is an error loading or saving configuration."""

    pass


class ConfigManager:
    """Manages SocialPulse configuration.

    Loads configuration from ~/.socialpulse/config.json on initialization.
    Falls back to defaults for any missing keys. Supports get/set/save
    operations with type-safe accessors.

    Attributes:
        config_dir: Path to the configuration directory (~/.socialpulse).
        config_path: Path to the configuration file.
        data: The current configuration dictionary.
    """

    def __init__(self, config_dir: Optional[str] = None) -> None:
        """Initialize ConfigManager.

        Args:
            config_dir: Optional override for the config directory path.
                        Defaults to ~/.socialpulse.
        """
        self.config_dir = config_dir or os.path.join(
            os.path.expanduser("~"), ".socialpulse"
        )
        self.config_path = os.path.join(self.config_dir, "config.json")
        self.data: Dict[str, Any] = {}
        self._load()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get(self, key: str, default: Any = None) -> Any:
        """Get a configuration value by key.

        Args:
            key: The configuration key to look up.
            default: Default value if key is not found.

        Returns:
            The configuration value, or the default.
        """
        return self.data.get(key, default)

    def set(self, key: str, value: Any) -> None:
        """Set a configuration value.

        Args:
            key: The configuration key to set.
            value: The value to assign.
        """
        self.data[key] = value

    def save(self) -> None:
        """Persist the current configuration to disk as JSON.

        Raises:
            ConfigError: If the configuration file cannot be written.
        """
        try:
            os.makedirs(self.config_dir, exist_ok=True)
            with open(self.config_path, "w", encoding="utf-8") as fh:
                json.dump(self.data, fh, indent=2, ensure_ascii=False)
        except (OSError, IOError) as exc:
            raise ConfigError(
                f"Failed to save configuration to {self.config_path}: {exc}"
            ) from exc

    def get_subreddits(self) -> List[str]:
        """Get the list of configured subreddits.

        Returns:
            List of subreddit names (without the 'r/' prefix).
        """
        return list(self.data.get("subreddits", DEFAULT_CONFIG["subreddits"]))

    def get_sources(self) -> List[str]:
        """Get the list of enabled data sources.

        Returns:
            List of source identifier strings.
        """
        return list(self.data.get("sources", DEFAULT_CONFIG["sources"]))

    def get_timeout(self) -> int:
        """Get the HTTP request timeout in seconds.

        Returns:
            Timeout value in seconds.
        """
        return int(self.data.get("request_timeout", DEFAULT_CONFIG["request_timeout"]))

    def get_user_agent(self) -> str:
        """Get the User-Agent string for HTTP requests.

        Returns:
            User-Agent header value.
        """
        return str(
            self.data.get("user_agent", DEFAULT_CONFIG["user_agent"])
        )

    def reset(self) -> None:
        """Reset configuration to default values."""
        self.data = dict(DEFAULT_CONFIG)

    def to_dict(self) -> Dict[str, Any]:
        """Return a shallow copy of the configuration dictionary.

        Returns:
            A copy of the current configuration.
        """
        return dict(self.data)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _load(self) -> None:
        """Load configuration from disk, merging with defaults.

        If the config file does not exist, defaults are used and the file
        is created automatically.
        """
        if os.path.isfile(self.config_path):
            try:
                with open(self.config_path, "r", encoding="utf-8") as fh:
                    file_data = json.load(fh)
                # Merge: defaults as base, file overrides on top
                merged = dict(DEFAULT_CONFIG)
                merged.update(file_data)
                self.data = merged
            except (json.JSONDecodeError, OSError, IOError) as exc:
                raise ConfigError(
                    f"Failed to load configuration from {self.config_path}: {exc}"
                ) from exc
        else:
            # No config file yet -- use defaults and create one
            self.data = dict(DEFAULT_CONFIG)
            self.save()
