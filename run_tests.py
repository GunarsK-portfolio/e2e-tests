#!/usr/bin/env python3
"""Runs every e2e/**/test_*.py in its own process, in a shuffled order, into report.json."""

import argparse
import contextlib
import json
import os
import random
import shutil
import signal
import subprocess
import sys
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from e2e.common.config import PROJECT_DIR, utf8_stdout
from e2e.common.results import logs_dir, record_key, records_dir, report_path, run_dirs

DEFAULT_TIMEOUT = 300
DEFAULT_WORKERS = 8
# A test slower than this many seconds is named in the summary
SLOW_TEST_S = 10
# The details a test's own record adds to its result
RECORD_KEYS = ("error", "traceback", "screenshots", "cleanup_errors")
TESTS_DIR = PROJECT_DIR / "e2e"
# Running tests; each has its own session on POSIX, so Ctrl+C never reaches them
LIVE_PROCS: set[subprocess.Popen[str]] = set()
# Set on Ctrl+C under LIVE_LOCK, so a test a worker starts meanwhile is killed too
STOPPING = threading.Event()
LIVE_LOCK = threading.Lock()


def banner(title: str) -> None:
    """Print a title between two rules; flushed, so a test's own output never precedes it."""
    print("\n" + "=" * 70)
    print(title)
    print("=" * 70, flush=True)


def terminate_tree(proc: subprocess.Popen[str]) -> None:
    """Kill a test and the Chromium and node driver it spawned, which outlive the Python child."""
    if sys.platform == "win32":
        subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(proc.pid)], check=False, capture_output=True
        )
    else:
        # pylint resolves these against the host it runs on, which may be Windows
        with contextlib.suppress(ProcessLookupError):
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)  # pylint: disable=no-member
    proc.kill()


class TestRunner:
    """Discovers, runs and reports the portfolio E2E suite"""

    def __init__(self, targets: list[Path], timeout: int, workers: int, max_failures: int) -> None:
        self.targets = targets
        self.timeout = timeout
        self.workers = workers
        self.max_failures = max_failures
        self.failed: list[str] = []
        self.results: list[dict[str, Any]] = []

    @property
    def stream(self) -> bool:
        """Stream test output live; only possible when nothing runs concurrently."""
        return self.workers == 1

    def discover(self) -> list[Path]:
        """Every test script among the chosen files and folders, ordered by path."""
        found: set[Path] = set()
        for target in self.targets:
            found.update([target] if target.is_file() else target.rglob("test_*.py"))
        return sorted(found)

    @staticmethod
    def test_id(path: Path) -> str:
        """Display id matching the file, e.g. 'skills / skills_crud'."""
        return f"{path.parent.name} / {path.stem.removeprefix('test_')}"

    def base_result(self, path: Path) -> dict[str, Any]:
        """A test's result record before it runs: its id, its path, not passed."""
        return {
            "id": self.test_id(path),
            "path": path.relative_to(PROJECT_DIR).as_posix(),
            "success": False,
        }

    def split_results(
        self,
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
        """The results as (passed, failed, not run)."""
        passed = [r for r in self.results if r["success"]]
        not_run = [r for r in self.results if r.get("not_run")]
        failed = [r for r in self.results if not r["success"] and not r.get("not_run")]
        return passed, failed, not_run

    def read_harness_record(self, path: Path) -> dict[str, Any]:
        """The record the test wrote about itself; empty if it died before writing one."""
        record_path = records_dir() / f"{record_key(path)}.json"
        try:
            record = json.loads(record_path.read_text(encoding="utf-8"))
            return record if isinstance(record, dict) else {}
        except (OSError, json.JSONDecodeError):
            return {}

    def run_gated(self, path: Path) -> dict[str, Any]:
        """Run one test unless the failure cap was reached; count its failure."""
        if self.max_failures and len(self.failed) >= self.max_failures:
            return {
                **self.base_result(path),
                "not_run": True,
                "error": f"Not run: stopped after {self.max_failures} failures",
            }
        result = self.run_one(path)
        if not result["success"]:
            self.failed.append(result["id"])
        return result

    def run_one(self, path: Path) -> dict[str, Any]:
        """Run one test file in its own process and return its result record."""
        test_id = self.test_id(path)
        env = os.environ.copy()
        env["PYTHONPATH"] = str(PROJECT_DIR)
        # A failure's message quotes page text, which the Windows code page cannot always decode
        env["PYTHONIOENCODING"] = "utf-8"
        started = time.monotonic()
        result = {**self.base_result(path), "returncode": -1}
        output = ""

        if self.stream:
            banner(f"Running: {test_id}")

        pipe = None if self.stream else subprocess.PIPE
        try:
            with subprocess.Popen(
                [sys.executable, str(path)],
                cwd=str(PROJECT_DIR),
                stdout=pipe,
                stderr=subprocess.STDOUT if pipe else None,
                encoding="utf-8",
                errors="replace",
                env=env,
                # Own process group on POSIX
                start_new_session=sys.platform != "win32",
            ) as proc:
                with LIVE_LOCK:
                    LIVE_PROCS.add(proc)
                    stopping = STOPPING.is_set()
                if stopping:
                    terminate_tree(proc)
                try:
                    stdout, _ = proc.communicate(timeout=self.timeout)
                except subprocess.TimeoutExpired:
                    terminate_tree(proc)
                    stdout, _ = proc.communicate()
                    result["error"] = f"Timed out after {self.timeout}s"
                else:
                    result["returncode"] = proc.returncode
                    result["success"] = proc.returncode == 0
                finally:
                    with LIVE_LOCK:
                        LIVE_PROCS.discard(proc)
                output = stdout or ""
        except Exception as err:
            result["error"] = f"{type(err).__name__}: {err}"
            output = traceback.format_exc()

        result["duration_s"] = round(time.monotonic() - started, 2)
        self.attach_details(result, path, output)
        self.report_one(result, output)
        return result

    def attach_details(self, result: dict[str, Any], path: Path, output: str) -> None:
        """Fold the test's own record and captured log into its result."""
        harness = self.read_harness_record(path)
        for key in RECORD_KEYS:
            if key in harness and key not in result:
                result[key] = harness[key]
        if not result["success"] and "error" not in result:
            result["error"] = f"Exit code: {result['returncode']}"

        if output:
            try:
                log_dir = logs_dir()
                log_dir.mkdir(parents=True, exist_ok=True)
                log_path = log_dir / f"{record_key(path)}.log"
                log_path.write_text(output, encoding="utf-8")
                result["log"] = str(log_path)
            except OSError as err:
                print(f"   [WARN] Could not write test log: {err}")

    def report_one(self, result: dict[str, Any], output: str) -> None:
        """Announce a finished test; replay its captured output only on failure."""
        status = "PASS" if result["success"] else "FAIL"
        print(f"[{status}] {result['id']} ({result['duration_s']}s)")
        if not result["success"]:
            if output and not self.stream:
                print(output)
            print(f"       {result['error']}")

    def run(self, shuffle_seed: int) -> bool:
        """Run the whole suite. Returns whether every test passed."""
        tests = self.discover()
        if not tests:
            print("[ERROR] No test files found")
            return False
        random.Random(shuffle_seed).shuffle(tests)

        for stale in run_dirs():
            shutil.rmtree(stale, ignore_errors=True)
        started = datetime.now(timezone.utc)

        banner("PORTFOLIO E2E TEST SUITE")
        print(f"Starting test run at: {started.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Total tests: {len(tests)}")
        print(f"Workers: {self.workers} | Per-test timeout: {self.timeout}s")
        cap = self.max_failures or "off"
        print(f"Order: shuffled, seed {shuffle_seed} | Max failures: {cap}")

        # One worker too, so Ctrl+C always lands here, outside the tests' threads
        with ThreadPoolExecutor(max_workers=self.workers) as pool:
            try:
                self.results = list(pool.map(self.run_gated, tests))
            except KeyboardInterrupt:
                pool.shutdown(wait=False, cancel_futures=True)
                with LIVE_LOCK:
                    STOPPING.set()
                    procs = list(LIVE_PROCS)
                for proc in procs:
                    terminate_tree(proc)
                raise

        finished = datetime.now(timezone.utc)
        self.write_report(shuffle_seed, started, finished)
        return self.print_summary(started, finished)

    def write_report(self, shuffle_seed: int, started: datetime, finished: datetime) -> None:
        """Write the machine-readable run report."""
        passed, failed, not_run = self.split_results()
        report = {
            "started_at": started.isoformat(),
            "finished_at": finished.isoformat(),
            "duration_s": round((finished - started).total_seconds(), 2),
            "workers": self.workers,
            "timeout_s": self.timeout,
            "shuffle_seed": shuffle_seed,
            "total": len(self.results),
            "max_failures": self.max_failures,
            "passed": len(passed),
            "failed": len(failed),
            "not_run": len(not_run),
            "tests": self.results,
        }
        path = report_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    def print_summary(self, started: datetime, finished: datetime) -> bool:
        """Print the run summary. Returns whether every test passed."""
        duration = (finished - started).total_seconds()
        passed, failed, not_run = self.split_results()

        banner("PORTFOLIO E2E TEST SUITE SUMMARY")
        print(f"\nTotal Tests: {len(self.results)}")
        print(f"Passed: {len(passed)}")
        print(f"Failed: {len(failed)}")
        print(f"Not run: {len(not_run)}")
        print(f"Duration: {duration:.2f} seconds")

        if failed:
            print("\nFailed Tests:")
            for result in failed:
                print(f"  - {result['id']} ({result['duration_s']}s): {result['error']}")
                for shot in result.get("screenshots", []):
                    print(f"      screenshot: {shot}")

        if not_run:
            print(f"\nNot Run (stopped after {self.max_failures} failures):")
            for result in not_run:
                print(f"  - {result['id']}")

        print("\nPassed Tests:")
        for result in passed:
            print(f"  - {result['id']} ({result['duration_s']}s)")

        slow = [r for r in self.results if r.get("duration_s", 0) > SLOW_TEST_S]
        if slow:
            names = ", ".join(f"{r['id']} ({r['duration_s']}s)" for r in slow)
            print(f"\nOver {SLOW_TEST_S} seconds: {names}")

        print(f"\nReport: {report_path()}")
        print("=" * 70)

        return not failed and not not_run


def parse_args() -> argparse.Namespace:
    """Parse and validate command line arguments"""
    parser = argparse.ArgumentParser(description="Run portfolio E2E tests")
    parser.add_argument(
        "paths",
        nargs="*",
        type=Path,
        default=[TESTS_DIR],
        help="Test files or folders to run (default: all of e2e/)",
    )
    parser.add_argument("--no-confirm", action="store_true", help="Skip confirmation prompt")
    parser.add_argument("--seed", type=int, help="Replay the shuffled order of this seed")
    parser.add_argument(
        "--workers",
        type=int,
        default=DEFAULT_WORKERS,
        help=f"Tests to run concurrently (default: {DEFAULT_WORKERS})",
    )
    parser.add_argument(
        "--max-failures",
        type=int,
        default=0,
        help="Start no new test after this many failures (default: 0, off)",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=DEFAULT_TIMEOUT,
        help=f"Per-test timeout in seconds (default: {DEFAULT_TIMEOUT})",
    )

    args = parser.parse_args()
    args.paths = [path.resolve() for path in args.paths]
    for path in args.paths:
        is_test = path.is_dir() or (path.is_file() and path.match("test_*.py"))
        if not (is_test and path.is_relative_to(TESTS_DIR)):
            parser.error(f"Not a test file or folder of e2e/: {path}")
    if args.workers < 1:
        parser.error("--workers must be at least 1")
    if args.timeout < 1:
        parser.error("--timeout must be at least 1")
    if args.max_failures < 0:
        parser.error("--max-failures must be 0 or more")
    return args


def main() -> int:
    """Main entry point"""
    utf8_stdout()
    args = parse_args()

    seed = random.randrange(2**32) if args.seed is None else args.seed

    if not args.no_confirm and sys.stdin.isatty():
        banner("PORTFOLIO E2E TEST SUITE")
        print("\nThis will run the portfolio E2E tests.")
        print("Requires the infrastructure stack running.")
        print("\nPress Enter to continue or Ctrl+C to cancel...")
        try:
            input()
        except KeyboardInterrupt:
            print("\n\nTest run cancelled.")
            return 1

    runner = TestRunner(
        targets=args.paths,
        timeout=args.timeout,
        workers=args.workers,
        max_failures=args.max_failures,
    )
    return 0 if runner.run(seed) else 1


if __name__ == "__main__":
    sys.exit(main())
