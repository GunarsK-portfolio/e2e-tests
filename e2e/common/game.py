"""Game helpers for the E2E tests and the bot: a test run, its start, walking to what it holds."""

from typing import Any

from playwright.sync_api import Locator, Page

from e2e.common.checks import verify_absent, verify_focused
from e2e.common.config import get_config
from e2e.common.forms import click_button
from e2e.common.page import open_page, press_key

# What is left to read or to find outside the lair, the shortest way first
GOALS = """() => {
  const { level, run, heroSystem } = window.__game;
  const { hero } = heroSystem;
  const wayTo = (x, y) => {
    hero.stop();
    hero.goTo({ x: x + 0.5, y: y + 0.5 });
    return hero.path.length;
  };
  const objects = level.objects.map((object, index) => ({ object, index }))
    .filter(({ object }) => object.content && !object.hidden)
    .filter(({ object }) => !run.objectsRead.has(object) && !run.shrines.has(object))
    .filter(({ object: { x, y } }) => level.room[y * level.width + x] !== level.lair.index)
    .map(({ object, index }) => (
      { list: 'objects', index, name: object.kind, way: wayTo(object.x, object.y) }));
  const rooms = level.rooms
    .filter((room) => room !== level.lair && !run.roomsFound.has(room.index))
    .map(({ index, role, cx, cy }) => ({ list: 'rooms', index, name: role, way: wayTo(cx, cy) }));
  hero.stop();
  return [...objects, ...rooms].sort((a, b) => a.way - b.way)
    .map(({ list, index, name }) => ({ list, index, name }));
}"""

# Walks the hero to a goal; answers where he stopped short of it, else null
WALK = """async ({ list, index, limit, hurry }) => {
  const { game, level, run, heroSystem } = window.__game;
  const { hero } = heroSystem;
  const goal = level[list][index];
  const isDone = list === 'rooms'
    ? () => run.roomsFound.has(index)
    : () => run.objectsRead.has(goal) || run.shrines.has(goal);
  if (list === 'rooms') heroSystem.goTo({ x: goal.cx + 0.5, y: goal.cy + 0.5 });
  else heroSystem.goUse(goal);
  // A limit of 0 is none, as in Playwright
  const end = limit ? performance.now() + limit : Infinity;
  for (let step = 1; !isDone() && hero.path.length && performance.now() < end; step++) {
    if (step % hurry) game.step(performance.now(), 100);
    else await new Promise(requestAnimationFrame);
  }
  return isDone() ? null : `${hero.x.toFixed(1)}, ${hero.y.toFixed(1)}`;
}"""

# An object to read or a room to find: its list and index in the level, and its name
Goal = dict[str, Any]


def dungeon(page: Page) -> Locator:
    """The game's canvas."""
    return page.get_by_role("application", name="The dungeon", exact=True)


def open_test_run(page: Page, base_url: str, seed: int, hero: str = "wizard") -> None:
    """Open the title card of the level this seed makes, for the 'wizard' or the 'fighter'."""
    open_page(page, base_url, f"/?seed={seed}&class={hero}")


def enter_dungeon(page: Page) -> None:
    """Press Enter on the title card, live once the art has loaded; the canvas takes the keys."""
    click_button(page, "Enter")
    verify_focused(dungeon(page))


def leave_panel(page: Page) -> None:
    """Press Esc in an open panel; the canvas has the focus a moment before the game runs again."""
    press_key(page, "Escape")
    page.wait_for_function("() => !window.__game.game.isPaused")
    verify_focused(dungeon(page))


def verify_game_gone(page: Page) -> None:
    """Assert leaving a test run took its canvas away and destroyed the game behind it."""
    verify_absent(dungeon(page))
    page.wait_for_function("() => !window.__game")


def goals(page: Page) -> list[Goal]:
    """The objects to read and the rooms to find outside the lair, the shortest way first."""
    found: list[Goal] = page.evaluate(GOALS)
    return found


def walk_to(page: Page, goal: Goal, hurry: int = 1) -> None:
    """Walk the hero to a goal, where he reads the object or finds the room.

    Of every hurry pictures the screen times one and the rest follow at once, 100 ms apart.
    """
    limit = get_config()["timeout"]
    stopped = page.evaluate(WALK, {**goal, "limit": limit, "hurry": hurry})
    if stopped:
        place = f"{goal['list']} {goal['index']} ({goal['name']})"
        raise AssertionError(f"{place} not reached, the hero stands at {stopped}")
