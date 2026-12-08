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


def logs_dir() -> Path:
    """Folder of the run's captured test logs."""
    return results_dir() / "logs"


def report_path() -> Path:
    """The run's machine-readable report."""
    return results_dir() / "report.json"


def screenshots_dir() -> Path:
    """Folder of this run's screenshots."""
    return Path(get_config()["screenshot_dir"]) / SCREENSHOT_ROOT


def clean_artifacts() -> None:
    """Delete only what a run writes; results_dir() comes from the environment."""
    for target in (screenshots_dir(), logs_dir(), AUTH_DIR):
        shutil.rmtree(target, ignore_errors=True)
        print(f"Removed {target}")
    report = report_path()
    report.unlink(missing_ok=True)
    print(f"Removed {report}")


def record_key(script_path: Path) -> str:
    """Group-qualified file stem for one test, e.g. 'skills__test_skills_crud'.

    Group-qualified because two suites may hold a same-named test file.
    """
    resolved = script_path.resolve()
    return f"{resolved.parent.name}__{resolved.stem}"
