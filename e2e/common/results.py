"""Where a test run writes its results; the tests, the runner and `task clean` share it."""

import shutil
from pathlib import Path

from e2e.common.config import get_config

# Folder holding the run's screenshots
SCREENSHOT_ROOT = "e2e-screenshots"


def results_dir() -> Path:
    """Root of the run's report, records and captured logs."""
    return Path(get_config()["results_dir"])


def logs_dir() -> Path:
    """Folder of the run's captured test logs."""
    return results_dir() / "logs"


def records_dir() -> Path:
    """Folder of the records the tests write about themselves."""
    return results_dir() / "records"


def report_path() -> Path:
    """The run's machine-readable report."""
    return results_dir() / "report.json"


def screenshots_dir() -> Path:
    """Folder of this run's screenshots."""
    return Path(get_config()["screenshot_dir"]) / SCREENSHOT_ROOT


def run_dirs() -> tuple[Path, Path]:
    """The folders every run clears before it starts: its logs and its records."""
    return logs_dir(), records_dir()


def clean_artifacts() -> None:
    """Delete only what a run writes; results_dir() comes from the environment."""
    for target in (screenshots_dir(), *run_dirs()):
        shutil.rmtree(target, ignore_errors=True)
        print(f"Removed {target}")
    report = report_path()
    report.unlink(missing_ok=True)
    print(f"Removed {report}")


def record_key(script_path: Path) -> str:
    """Folder-qualified stem, e.g. 'skills__test_skills_crud': two folders may share a name."""
    resolved = script_path.resolve()
    return f"{resolved.parent.name}__{resolved.stem}"
