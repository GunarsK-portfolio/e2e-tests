#!/usr/bin/env python3
"""
Walks whole levels of the game: the hero reads every object and finds every room outside the lair.
Names each place he could not reach and each error of the page. `task bot:run -- fighter 1 2 3`
"""

import argparse
import sys
from concurrent.futures import ThreadPoolExecutor

from playwright.sync_api import ConsoleMessage, Page

from e2e.common.checks import verify_absent, verify_contains, verify_visible
from e2e.common.config import utf8_stdout
from e2e.common.game import Goal, enter_dungeon, goals, leave_panel, open_test_run, walk_to
from e2e.common.harness import launched_test
from e2e.common.page import take_screenshot
from e2e.common.selectors import SPINNER
from e2e.common.widgets import load_failure, toasts, topmost_dialog

HEROES = ("wizard", "fighter")
# Levels played side by side
WORKERS = 4
# Pictures for each one the screen times, so a level takes seconds
HURRY = 10


def finish_reading(page: Page, goal: Goal) -> None:
    """Check what the object gave: coffee from a shrine, else a loaded panel, closed again."""
    if goal["name"] == "shrine":
        verify_contains(toasts(page), "Fresh coffee")
        return
    panel = topmost_dialog(page)
    verify_visible(panel)
    verify_absent(panel.locator(SPINNER))
    verify_absent(load_failure(panel))
    leave_panel(page)


def walk_level(page: Page, name: str, errors: list[str]) -> None:
    """Walk to everything the open level holds, the shortest way first; adds each miss to errors."""
    missed: list[Goal] = []
    reached = 0
    while left := [goal for goal in goals(page) if goal not in missed]:
        try:
            walk_to(page, left[0], HURRY)
        except AssertionError as error:
            errors.append(str(error))
            missed.append(left[0])
            take_screenshot(page, f"{name}_{len(missed)}")
            continue
        reached += 1
        if left[0]["list"] == "objects":
            finish_reading(page, left[0])
    status = "WARN" if missed else "OK"
    print(f"   [{status}] {name}: {reached} objects and rooms reached, {len(missed)} missed")


def play(hero: str, seed: int) -> list[str]:
    """Play one level in its own browser; returns what went wrong."""
    name = f"bot_{hero}_{seed}"
    errors: list[str] = []

    def note(message: ConsoleMessage) -> None:
        if message.type == "error":
            errors.append(f"console: {message.text}")

    try:
        with launched_test(f"{hero}, seed {seed}", "public-web") as s:
            s.page.on("console", note)
            s.page.on("pageerror", lambda error: errors.append(f"page: {error}"))
            try:
                open_test_run(s.page, s.base_url, seed, hero)
                enter_dungeon(s.page)
                walk_level(s.page, name, errors)
            except Exception:
                # The harness names its screenshot after this file, the same for every level
                take_screenshot(s.page, f"{name}_stopped")
                raise
    except Exception as error:
        errors.append(f"stopped: {error}")
    return errors


def main() -> None:
    """Play every seed with the class; exits non-zero when any level had trouble."""
    parser = argparse.ArgumentParser(description="Walk whole levels of the game")
    parser.add_argument("hero", choices=HEROES)
    parser.add_argument("seeds", nargs="+", type=int, metavar="seed")
    args = parser.parse_args()
    utf8_stdout()

    with ThreadPoolExecutor(WORKERS) as pool:
        results = list(pool.map(lambda seed: play(args.hero, seed), args.seeds))

    print()
    for seed, errors in zip(args.seeds, results, strict=True):
        print(f"[{'ERROR' if errors else 'OK'}] {args.hero}, seed {seed}")
        for error in errors:
            print(f"   {error}")
    sys.exit(1 if any(results) else 0)


if __name__ == "__main__":
    main()
