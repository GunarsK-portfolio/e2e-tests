"""The run's settings, from the environment, then .env, then defaults."""

import functools
import io
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Any

PROJECT_DIR = Path(__file__).resolve().parent.parent.parent

# Longest wait (ms) for helpers that swallow their timeout
SPINNER_WAIT_MS = 10000


def _load_env_file() -> dict[str, str]:
    """Load variables from the repo's .env file"""
    env_file = PROJECT_DIR / ".env"
    env_vars = {}

    if env_file.exists():
        try:
            with open(env_file, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith("#") and "=" in line:
                        key, value = line.split("=", 1)
                        # Strip an inline comment preceded by whitespace; a URL keeps its fragment
                        value = re.sub(r"\s+#.*$", "", value)
                        env_vars[key.strip()] = value.strip().strip("\"'")
        except Exception as e:
            print(f"[WARN] Could not read .env file: {e}")

    return env_vars


def _parse_int(value: str | None, default: int) -> int:
    """Parse an integer, returning default when unset or malformed"""
    try:
        return int(value or default)
    except ValueError:
        return default


def _parse_bool(value: str) -> bool:
    """Parse a boolean setting"""
    return value.lower() in ("true", "1", "yes", "on")


def utf8_stdout() -> None:
    """Print UTF-8 whatever the code page: a failure's message quotes page text."""
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")


@functools.cache
def get_config() -> dict[str, Any]:
    """The run's settings: environment first, then .env, then defaults (loaded once)"""
    env_vars = _load_env_file()

    def value(key: str, default: str | None = None) -> str | None:
        return os.getenv(key, env_vars.get(key, default))

    admin_web_url = value("TEST_ADMIN_WEB_URL", "http://localhost:81")
    public_web_url = value("TEST_PUBLIC_WEB_URL", "http://localhost:80")
    timeout = _parse_int(value("TEST_TIMEOUT"), 30000)

    return {
        # Authentication - Admin user
        "admin_username": value("TEST_ADMIN_USERNAME"),
        "admin_password": value("TEST_ADMIN_PASSWORD"),
        # Authentication - Demo user (read-only)
        "demo_username": value("TEST_DEMO_USERNAME", "demo"),
        "demo_password": value("TEST_DEMO_PASSWORD", "demo123"),
        # URLs
        "admin_web_url": admin_web_url,
        "public_web_url": public_web_url,
        # APIs; an empty value means the path behind its site
        "auth_url": value("TEST_AUTH_URL") or f"{admin_web_url}/auth/v1",
        "admin_api_url": value("TEST_ADMIN_API_URL") or f"{admin_web_url}/admin-api/v1",
        "messaging_api_url": value("TEST_MESSAGING_API_URL") or f"{admin_web_url}/messaging-api/v1",
        "message_api_url": value("TEST_MESSAGE_API_URL") or f"{public_web_url}/message/v1",
        # Test behavior
        "headless": _parse_bool(value("TEST_HEADLESS") or "false"),
        # An empty value means the system temp directory
        "screenshot_dir": value("TEST_SCREENSHOT_DIR") or tempfile.gettempdir(),
        # Results dir, relative to the repo; empty falls back to test-results
        "results_dir": str(PROJECT_DIR / (value("TEST_RESULTS_DIR") or "test-results")),
        "slow_mo": _parse_int(value("TEST_SLOW_MO"), 0),
        "timeout": timeout,
        # Playwright reads a timeout of 0 as no limit, so only a positive one shortens the wait
        "spinner_wait": min(SPINNER_WAIT_MS, timeout) if timeout > 0 else SPINNER_WAIT_MS,
        "cpu_throttle": _parse_int(value("TEST_CPU_THROTTLE"), 1),
        # Browser options
        "ignore_https_errors": _parse_bool(value("TEST_IGNORE_HTTPS_ERRORS") or "false"),
    }
