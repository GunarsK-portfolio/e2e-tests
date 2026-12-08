"""
Where a test run writes its results.

The tests, the runner and `task clean` share this layout, so it lives in one place.
"""

import shutil
from pathlib import Path

from e2e.auth.auth_manager import AUTH_DIR
from e2e.common.config import get_config

# Folder holding the run's screenshots
SCREENSHOT_ROOT = "e2e-screenshots"


def results_dir() -> Path:
    """Root of the run's report and captured logs."""
    return Path(get_config()["results_dir"])


def screenshots_dir() -> Path:
    """Folder of this run's screenshots."""
    return Path(get_config()["screenshot_dir"]) / SCREENSHOT_ROOT


def clean_artifacts() -> None:
    """Delete the screenshots, reports and saved session a run leaves behind."""
    for target in (screenshots_dir(), results_dir(), AUTH_DIR):
        shutil.rmtree(target, ignore_errors=True)
        print(f"Removed {target}")


def record_key(script_path: Path) -> str:
    """Group-qualified file stem for one test, e.g. 'skills__test_skills_crud'.

    Group-qualified because two suites may hold a same-named test file.
    """
    resolved = script_path.resolve()
    return f"{resolved.parent.name}__{resolved.stem}"
