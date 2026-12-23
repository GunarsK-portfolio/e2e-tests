"""Game helpers for the E2E tests and the bot: a test run, its start, its goals, a fight."""

import re
from typing import Any

from playwright.sync_api import Locator, Page

from e2e.common.checks import verify_absent, verify_attribute, verify_focused
from e2e.common.config import get_config
from e2e.common.forms import click_button
from e2e.common.page import open_page, press_key
from e2e.common.selectors import GLOBE_BY_NAME

# How the bot walks, and a test that is not about the way
HURRY = 10

# What is left to read, to find and to fight, the shortest way first; the lair last, once it is open
GOALS = """() => {
  const { level, run, fight, heroSystem } = window.__game;
  const { hero } = heroSystem;
  const wayTo = (point) => {
    hero.stop();
    hero.goTo(point);
    return hero.path.length;
  };
  const middleOf = (x, y) => ({ x: x + 0.5, y: y + 0.5 });
  const isInLair = ({ x, y }) =>
    level.room[Math.floor(y) * level.width + Math.floor(x)] === level.lair.index;
  const isRead = (object) => run.objectsRead.has(object) || run.shrines.has(object);
  const all = [
    ...level.objects.map((object, index) => ({
      list: 'objects', index, name: object.content, at: middleOf(object.x, object.y),
      isLeft: object.content && !object.hidden && !isRead(object) })),
    ...level.rooms.map(({ role, cx, cy }, index) => ({
      list: 'rooms', index, name: role, at: middleOf(cx, cy),
      isLeft: !run.roomsFound.has(index) })),
    ...fight.monsters.map((monster, index) => ({
      list: 'monsters', index, name: monster.kind, at: monster, isLeft: monster.isAlive })),
  ];
  const left = all.filter(({ isLeft, at }) => isLeft && (run.isSealOpen || !isInLair(at)))
    .map((goal) => ({ ...goal, way: wayTo(goal.at) + (isInLair(goal.at) ? 1000 : 0) }));
  hero.stop();
  return left.sort((a, b) => a.way - b.way).map(({ list, index, name }) => ({ list, index, name }));
}"""

# For a function of { list, index, hurry }: the goal, whether it is reached, how to set off for it,
# the next step of the game, in a hurry mostly undrawn, and where the hero stands
TO_GOAL = """
  const { game, level, run, fight, heroSystem } = window.__game;
  const { hero } = heroSystem;
  const goal = (list === 'monsters' ? fight : level)[list]?.[index];
  const isDone = {
    objects: () => goal.hidden || run.objectsRead.has(goal) || run.shrines.has(goal),
    rooms: () => run.roomsFound.has(index),
    monsters: () => !goal.isAlive,
  }[list];
  const setOff = () => list === 'objects' ? heroSystem.goUse(goal)
    : heroSystem.goTo(list === 'rooms' ? { x: goal.cx + 0.5, y: goal.cy + 0.5 } : goal);
  const goOn = (step) => step % hurry
    ? window.__game.update(performance.now(), 100) : new Promise(requestAnimationFrame);
  const place = () => `${hero.x.toFixed(1)}, ${hero.y.toFixed(1)}`;
"""

# Walks the hero to a goal; answers where he stopped short of it, else null
WALK = f"async ({{ list, index, limit, hurry }}) => {{{TO_GOAL}" """
  setOff();
  // A limit of 0 is none, as in Playwright
  const end = limit ? performance.now() + limit : Infinity;
  for (let step = 1; !isDone() && hero.path.length && performance.now() < end; step++)
    await goOn(step);
  return isDone() ? null : place();
}"""

# An object, a room or a monster: its list, its index there, and its name
Goal = dict[str, Any]


def dungeon(page: Page) -> Locator:
    """The game's canvas."""
    return page.get_by_role("application", name="The dungeon", exact=True)


def globe(page: Page, name: str) -> Locator:
    """The HUD's globe of this name: Health, Mana or Stamina."""
    return page.locator(GLOBE_BY_NAME.format(name=name))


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
    """What is left to read, to find and to fight, the shortest way first."""
    found: list[Goal] = page.evaluate(GOALS)
    return found


def walk_to(page: Page, goal: Goal, hurry: int = 1) -> None:
    """Walk the hero to a goal, where he reads the object or finds the room.

    Of every hurry steps the screen shows one and the rest pass at once, 100 ms each.
    """
    limit = get_config()["timeout"]
    stopped = page.evaluate(WALK, {**goal, "limit": limit, "hurry": hurry})
    if stopped:
        place = f"{goal['list']} {goal['index']} ({goal['name']})"
        raise AssertionError(f"{place} not reached, the hero stands at {stopped}")


def attack(page: Page) -> None:
    """Hold the first ability's key until a kill brings experience and nothing is awake."""
    experience = page.get_by_role("meter", name="Experience", exact=True)
    before = experience.get_attribute("aria-valuenow")
    page.keyboard.down("1")
    verify_attribute(experience, "aria-valuenow", re.compile(rf"^(?!{before}$)"))
    page.wait_for_function("() => !window.__game.fight.monsters.some((m) => m.isAwake)")
    page.keyboard.up("1")


def set_run(page: Page, **values: int) -> None:
    """Set numbers of the run, such as its health."""
    page.evaluate("(values) => { Object.assign(window.__game.run, values) }", values)
