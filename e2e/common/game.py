"""Game helpers for the E2E tests and the bot: a test run, its start, its goals, a fight."""

import re
from typing import Any

from playwright.sync_api import Locator, Page

from e2e.common.checks import verify_absent, verify_attribute, verify_focused
from e2e.common.config import get_config
from e2e.common.forms import click_button
from e2e.common.page import open_page, press_key
from e2e.common.selectors import GLOBE_BY_NAME, READOUT

# How the bot walks, and a test that is not about the way
HURRY = 30

# The places of a run, as its address names them
PLACES = ("crypt", "castle", "mines", "forest", "city", "swamp")

# The painted miniatures it calls bosses
BOSSES = ("reviewer", "opinion", "check", "conflict", "creep", "monolith", "angel", "dragon")
# Photos of each of them
PHOTOS = 3

# The running game, and what there is to do in it: where each goal is and whether it is left
GAME = """
  const { game, level, run, fight, heroSystem } = window.__game;
  const { hero } = heroSystem;
  const middleOf = (x, y) => ({ x: x + 0.5, y: y + 0.5 });
  const lists = {
    objects: {
      all: level.objects, nameOf: ({ content }) => content, placeOf: ({ x, y }) => middleOf(x, y),
      isLeft: (it) => fight.canUse(it) && !run.objectsRead.has(it) && !run.shrines.has(it) },
    rooms: {
      all: level.rooms, nameOf: ({ role }) => role, placeOf: ({ cx, cy }) => middleOf(cx, cy),
      isLeft: ({ index }) => !run.roomsFound.has(index) },
    monsters: {
      all: fight.monsters, nameOf: ({ kind }) => kind, placeOf: (monster) => monster,
      isLeft: ({ isAlive }) => isAlive },
  };
"""

# What is left to read, to find and to fight, the shortest way first; the lair last, once it is open
GOALS = f"""() => {{{GAME}""" """
  const wayTo = (point) => (hero.goTo(point) ? hero.path.length : 0);
  const roomAt = ({ x, y }) => level.room[Math.floor(y) * level.width + Math.floor(x)];
  const left = [];
  for (const [list, { all, nameOf, placeOf, isLeft }] of Object.entries(lists))
    all.forEach((goal, index) => {
      const at = placeOf(goal);
      const isInLair = roomAt(at) === level.lair.index;
      if (!isLeft(goal) || (isInLair && !run.isSealOpen)) return;
      const name = nameOf(goal);
      left.push({ list, index, name, label: `${list} ${index} (${name})`,
        way: wayTo(at) + (isInLair ? 1000 : 0),
        hasMonsters: fight.monsters.some((it) => it.isAlive && roomAt(it) === roomAt(at)) });
    });
  hero.stop();
  return left.sort((a, b) => a.way - b.way);
}"""

# For a function of { list, index, hurry }: the goal, whether it is reached, and the steps there
TO_GOAL = f"{GAME}" """
  const goal = lists[list]?.all[index];
  const isDone = goal && (() => !lists[list].isLeft(goal));
  const setOff = () => list === 'objects'
    ? heroSystem.goUse(goal) : heroSystem.goTo(lists[list].placeOf(goal));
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

# An object, a room or a monster: its list, index, name, label, and whether its room has monsters
Goal = dict[str, Any]


def dungeon(page: Page) -> Locator:
    """The game's canvas."""
    return page.get_by_role("application", name="The dungeon", exact=True)


def globe(page: Page, name: str) -> Locator:
    """The HUD's globe of this name: Health, Mana or Stamina."""
    return page.locator(GLOBE_BY_NAME.format(name=name))


def readout(page: Page) -> Locator:
    """The HUD's readout: what is pointed at, or whom he fights."""
    return page.locator(READOUT)


def enter_dungeon(page: Page, place: str) -> None:
    """Press Enter on a test run's title card, live once the art is in; check the level's place."""
    click_button(page, "Enter")
    verify_focused(dungeon(page))
    page.wait_for_function("(place) => window.__game.level.setting === place", arg=place)


def open_test_run(
    page: Page,
    base_url: str,
    hero: str = "wizard",
    place: str = "crypt",
    seed: int = 1,
    boss: str | None = None,
) -> None:
    """Enter the level this seed makes in this place, as the 'wizard' or the 'fighter'.

    In front of a boss there is no title card, and the first place that has it stands in for one
    that has not.
    """
    fight = f"&fight={boss}" if boss else ""
    open_page(page, base_url, f"/?seed={seed}&class={hero}&setting={place}{fight}")
    if boss:
        verify_focused(dungeon(page))
        # It joins the fight in the first picture after the start
        page.wait_for_function(
            "(boss) => window.__game.fight.monsters.some(({ kind }) => kind === boss)", arg=boss
        )
    else:
        enter_dungeon(page, place)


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
        raise AssertionError(f"{goal['label']} not reached, the hero stands at {stopped}")


def attack(page: Page) -> None:
    """Hold the first ability's key until a kill brings experience and nothing is awake."""
    experience = page.get_by_role("meter", name="Experience", exact=True)
    before = experience.get_attribute("aria-valuenow")
    page.keyboard.down("1")
    verify_attribute(experience, "aria-valuenow", re.compile(rf"^(?!{before}$)"))
    page.wait_for_function("() => !window.__game.fight.monsters.some((m) => m.isAwake)")
    page.keyboard.up("1")


def win_figure(page: Page, boss: str) -> None:
    """Strike down the boss in front of him with one blow, and pick up its painted figure."""
    page.evaluate(
        "(boss) => { window.__game.fight.monsters.find(({ kind }) => kind === boss).health = 1 }",
        boss,
    )
    page.keyboard.down("1")
    figure = page.wait_for_function(
        "(boss) => window.__game.fight.loot.drops.find(({ kind }) => kind === boss)", arg=boss
    )
    page.keyboard.up("1")
    page.evaluate("(figure) => window.__game.heroSystem.goUse(figure)", figure)


def verify_figures(page: Page, bosses: list[str]) -> None:
    """Assert these are the figures the site remembers he has won."""
    page.wait_for_function(
        "(bosses) => String(JSON.parse(localStorage.getItem('game')).figures) === String(bosses)",
        arg=bosses,
    )


def set_run(page: Page, **values: int) -> None:
    """Set numbers of the run, such as its health."""
    page.evaluate("(values) => { Object.assign(window.__game.run, values) }", values)
