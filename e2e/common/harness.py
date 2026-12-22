"""E2E test lifecycle: browser, sign-in, failure screenshots, cleanups, result record, teardown."""

import json
import sys
import traceback
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from playwright.sync_api import Browser, Page, sync_playwright

from e2e.common.config import get_config, utf8_stdout
from e2e.common.fixtures import api_login
from e2e.common.page import new_browser_context, take_screenshot
from e2e.common.results import record_key, records_dir

# A phone's browser context: coarse pointer, no hover, a phone's screen
PHONE: dict[str, Any] = {
    "has_touch": True,
    "is_mobile": True,
    "viewport": {"width": 390, "height": 844},
}

# The apps a test drives, each by the setting that holds its URL
APPS = {"admin-web": "admin_web_url", "public-web": "public_web_url"}


def app_url(app: str) -> str:
    """The base URL of 'admin-web' or 'public-web'."""
    url: str = get_config()[APPS[app]]
    return url


class TestSession:
    """Holds the page for a running test, its app's URL and its cleanup callbacks."""

    def __init__(self, page: Page, base_url: str) -> None:
        self.page = page
        self.base_url = base_url
        self._cleanups: list[Callable[[], None]] = []

    def on_cleanup(self, cleanup: Callable[[], None]) -> None:
        """Register a teardown callback, run LIFO before the browser closes."""
        self._cleanups.append(cleanup)

    def run_cleanups(self) -> list[str]:
        """Run every cleanup newest-first; returns the reason of each one that failed."""
        failures = []
        for cleanup in reversed(self._cleanups):
            try:
                cleanup()
            except Exception as err:
                print(f"   [CLEANUP FAIL] {err}")
                traceback.print_exc()
                failures.append(f"{type(err).__name__}: {err}")
        return failures


def screenshot_pages(browser: Browser, key: str) -> list[str]:
    """Screenshot every open page of the test, as the failing step may be on any; returns paths."""
    pages = [page for context in browser.contexts for page in context.pages]
    shots = []
    for index, page in enumerate(pages):
        suffix = f"_{index}" if index else ""
        try:
            shots.append(take_screenshot(page, f"{key}_error{suffix}"))
        except Exception as err:
            print(f"   [WARN] Could not capture failure screenshot: {err}")
    return shots


def write_record(key: str, record: dict[str, Any]) -> None:
    """Persist a failed test's details so the runner reports more than an exit code."""
    try:
        target_dir = records_dir()
        target_dir.mkdir(parents=True, exist_ok=True)
        (target_dir / f"{key}.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    except OSError as err:
        print(f"   [WARN] Could not write test record: {err}")


@contextmanager
def launched_test(
    title: str, app: str, signed_in_as: str | None = None, key: str | None = None
) -> Iterator[TestSession]:
    """A browser session on app, signed in as the seeded 'admin' or 'demo' if asked; yields it.

    key names the record and screenshots of a failure; without one the script's own name does.
    """
    config = get_config()
    key = key or record_key(Path(sys.argv[0]))
    record: dict[str, Any] = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=config["headless"], slow_mo=config["slow_mo"])
        print(f"\n=== {title} ===\n")
        session: TestSession | None = None
        failed_cleanups: list[str] = []
        try:
            session = TestSession(new_browser_context(browser).new_page(), app_url(app))
            if signed_in_as:
                api_login(session.page, signed_in_as)
            yield session
        except Exception as e:
            print(f"\n[ERROR] {e}")
            record["error"] = f"{type(e).__name__}: {e}"
            record["traceback"] = traceback.format_exc()
            record["screenshots"] = screenshot_pages(browser, key)
            raise
        finally:
            if session is not None:
                failed_cleanups = session.run_cleanups()
            if failed_cleanups:
                record["cleanup_errors"] = failed_cleanups
                record.setdefault("error", f"Cleanup failed: {failed_cleanups[0]}")
            if record:
                write_record(key, record)
            browser.close()
        if failed_cleanups:
            raise AssertionError(f"Cleanup failed: {failed_cleanups[0]}")


def run_test(test_fn: Callable[[], None]) -> None:
    """__main__ entrypoint: run a test function, exit non-zero on failure."""
    utf8_stdout()
    try:
        test_fn()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
