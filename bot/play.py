#!/usr/bin/env python3
"""
Plays whole runs of the game, from the entrance to the hoard: the hero reads every object, finds
every room and fights every monster. Tells how each boss fought, and names each place he got stuck
at, each fight without an end, the loot he could not reach and each error of the page.
`task bot:run -- fighter 1 2 --setting all`

In front of one boss he only fights it. `task bot:run -- fighter 1 2 --boss creep`
"""

import argparse
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import suppress

from playwright.sync_api import ConsoleMessage
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import Page

from e2e.common.checks import verify_absent, verify_visible
from e2e.common.config import utf8_stdout
from e2e.common.game import (
    BOSSES,
    HURRY,
    PLACES,
    TO_GOAL,
    Goal,
    goals,
    leave_panel,
    open_test_run,
)
from e2e.common.harness import launched_test
from e2e.common.page import take_screenshot
from e2e.common.selectors import SPINNER
from e2e.common.widgets import load_failure, toasts, topmost_dialog, wait_for_dialog

HEROES = ("wizard", "fighter")
# Levels played side by side
WORKERS = 4
# Seconds of the game he waits for the seal or the hoard before he has nothing left to do
PATIENCE = 15

# Plays on to a goal, or for a second without one: what is awake in sight comes first, then loot.
# Answers how it ended, with what and where, and keeps the run's numbers in window.__bot
PLAY = f"async ({{ list, index, label, hurry, bosses }}) => {{{TO_GOAL}" """
  const bot = (window.__bot ??=
    { full: 0, deaths: 0, topUps: 0, levelAtLair: 0, met: new Map(), givenUp: new Set(),
      lengths: {} });
  // Cells from a body to the nearest wall or furniture, up to seven
  const roomAround = ({ x, y }) => {
    let least = 7;
    for (let cx = Math.floor(x) - 7; cx <= x + 7; cx++)
      for (let cy = Math.floor(y) - 7; cy <= y + 7; cy++)
        if (!fight.walk(cx, cy))
          least = Math.min(least, Math.hypot(
            Math.max(cx - x, 0, x - cx - 1), Math.max(cy - y, 0, y - cy - 1)));
    return least;
  };
  const farTo = ({ x, y }) => Math.hypot(x - hero.x, y - hero.y);
  const nearest = (things) => things.sort((a, b) => farTo(a) - farTo(b))[0];
  // Round a boss while one of its attacks comes: a fifth of a second after it began, until the part
  // of its length in which it mostly has struck is over. The first time he can only guess that
  const evade = () => {
    const boss = nearest(fight.monsters.filter((it) => it.actor && farTo(it) < 9));
    const act = boss?.actor.act;
    if (!act) return false;
    const { name } = act.attack;
    if (act.time < 0.2 || act.time > 0.55 * (bot.lengths[name] ?? 2.5)) {
      bot.lengths[name] = Math.max(act.time, bot.lengths[name] ?? 0);
      return false;
    }
    const far = Math.max(1, farTo(boss));
    const from = Math.atan2(hero.y - boss.y, hero.x - boss.x);
    const spots = [1, -1].map((side) => side * (bot.side ??= 1)).flatMap((side) =>
      [1.6, 1, 0.5].map((cells) => ({ side,
        x: boss.x + Math.cos(from + (side * cells) / far) * far,
        y: boss.y + Math.sin(from + (side * cells) / far) * far })));
    const spot = spots.find(({ x, y }) => fight.walk(Math.floor(x), Math.floor(y)));
    if (!spot) return false;
    bot.side = spot.side;
    heroSystem.goTo(spot);
    return true;
  };
  const answer = (how, what) => ({ how, what, at: place() });
  const start = run.time;
  const isOver = isDone ?? (() => run.time > start + 1);
  let busy = {};
  let sentTo;
  let { time, health } = run;
  for (let step = 1; !isOver(); await goOn(step++)) {
    // How long each boss was awake, what he lost meanwhile, and how near it came to a wall
    for (const boss of fight.monsters.filter((it) => it.isAwake && bosses.includes(it.kind))) {
      const met = bot.met.get(boss) ?? { name: boss.name, seconds: 0, lost: 0, closest: Infinity };
      met.seconds += run.time - time;
      met.lost += Math.max(0, health - run.health);
      met.closest = Math.min(met.closest, roomAround(boss));
      bot.met.set(boss, met);
    }
    ({ time, health } = run);
    if (game.isPaused) { bot.deaths++; return answer('died'); }
    if (!fight.isHeroUp) continue;

    if (run.roomsFound.has(level.lair.index)) bot.levelAtLair ||= run.level;
    // Each level fills it
    bot.full = Math.max(bot.full, run.health);
    if (run.health < 0.35 * bot.full) heroSystem.act('potion');
    if (run.health < 0.3 * bot.full) {
      run.health = Math.round(0.6 * bot.full);
      bot.topUps++;
    }
    health = run.health;

    // One across the water that knows no way to him is for later, unless he can hit it from here
    const foe = nearest(fight.seen.filter((it) => it.isAwake &&
      (fight.ways.next(it, it.radius) || fight.canReach(heroSystem.abilities[0], it))));
    // One he set off for he may lose sight of on the way
    const drop = nearest(fight.loot.drops.filter((it) => !bot.givenUp.has(it) &&
      (it === sentTo || fight.isSeen(it)) && (it.kind !== 'potion' || run.potions < 4)));
    // What he is busy with, the trouble if nothing changes, what would change, after how long
    const [what, trouble, state, limit] =
      foe ? [foe, 'stalemate', fight.monsters.reduce((sum, { health }) => sum + health, 0), 20]
      : [drop ?? goal, drop ? 'loot out of reach' : 'stuck', place(), 3];
    if (trouble !== busy.trouble || state !== busy.state)
      busy = { trouble, state, since: run.time };
    if (run.time > 900) throw new Error(`No end after 15 minutes: ${trouble} at ${place()}`);
    if (run.time > busy.since + limit) {
      // Left alive it would come back as the next goal, and stop the bolts at those behind it
      foe ? foe.enter('dead') : bot.givenUp.add(drop);
      return answer(trouble, what === goal ? label : what.kind);
    }

    if (foe && evade()) sentTo = undefined;
    else if (foe) {
      sentTo = undefined;
      const others = heroSystem.abilities.slice(1)
        .filter((id) => id !== 'step' && fight.isReady(id));
      if (others.length && Math.random() < 0.2)
        heroSystem.act(others[Math.floor(Math.random() * others.length)], foe);
      else heroSystem.hold(foe);
    } else if (sentTo !== what || !hero.path.length) {
      sentTo = what;
      if (drop) heroSystem.goUse(drop);
      else if (goal) setOff();
      // The hoard comes only once he is off its cell
      else heroSystem.goTo([[2, 0], [0, 2], [-2, 0], [0, -2]]
        .map(([x, y]) => ({ x: hero.x + x, y: hero.y + y }))
        .find(({ x, y }) => fight.walk(Math.floor(x), Math.floor(y))) ?? hero);
    }
  }
  // A mimic's chest has nothing to read
  return answer(list === 'objects' && !goal.hidden ? 'read' : 'done');
}"""


def finish_reading(page: Page, goal: Goal) -> None:
    """Check what the object gave: coffee, loot on the floor, else a loaded panel, closed again."""
    if goal["name"] == "loot":
        return
    if goal["name"] == "shrine":
        verify_visible(toasts(page).filter(has_text="Fresh coffee").first)
        return
    panel = topmost_dialog(page)
    verify_visible(panel)
    verify_absent(panel.locator(SPINNER))
    verify_absent(load_failure(panel))
    leave_panel(page)


def play_run(page: Page, name: str, errors: list[str], boss: str | None) -> None:
    """Play the open level until the hoard is read, or until this boss has fallen.

    Adds each trouble to errors.
    """
    missed: list[str] = []
    waited = 0
    is_over = False
    while not is_over:
        left = [it for it in goals(page) if it["label"] not in missed]
        if boss:
            left = [it for it in left if it["list"] == "monsters" and it["name"] == boss]
            if not left:
                return
        goal: Goal = next(iter(left), {})
        waited = 0 if goal else waited + 1
        if waited > PATIENCE:
            raise AssertionError("Nothing left to do, and the hoard is not open")
        end = page.evaluate(PLAY, {**goal, "hurry": HURRY, "bosses": BOSSES})
        match end["how"]:
            case "done":
                pass
            case "read":
                finish_reading(page, goal)
                is_over = goal["name"] == "contact"
            case "died":
                wait_for_dialog(page, title="You died")
                leave_panel(page)
            case trouble:
                errors.append(f"{trouble}: {end['what']}, the hero at {end['at']}")
                take_screenshot(page, f"{name}_{len(errors)}")
                if trouble == "stuck":
                    missed.append(goal["label"])


def play(hero: str, place: str, boss: str | None, seed: int) -> tuple[str, list[str]]:
    """Play one level in its own browser; returns its title and numbers, and what went wrong."""
    title = f"{hero}, {place}, {f'{boss}, ' if boss else ''}seed {seed}"
    name = f"bot_{hero}_{place}_{f'{boss}_' if boss else ''}{seed}"
    numbers = "not finished"
    errors: list[str] = []

    def note(message: ConsoleMessage) -> None:
        if message.type == "error":
            errors.append(f"console: {message.text}")

    try:
        with launched_test(title, "public-web", key=name) as s:
            s.page.on("console", note)
            s.page.on("pageerror", lambda error: errors.append(f"page: {error}"))
            open_test_run(s.page, s.base_url, hero, place, seed, boss)
            try:
                play_run(s.page, name, errors, boss)
            finally:
                # A page that broke may have none, and why it broke is what counts
                with suppress(PlaywrightError, KeyError):
                    bot = s.page.evaluate(
                        "() => ({ ...window.__bot, met: [...window.__bot.met.values()],"
                        " time: window.__game.run.time, place: window.__game.level.setting })"
                    )
                    # The place may be a stand-in for one without this boss
                    where = (
                        f"in the {bot['place']}"
                        if boss
                        else f"level {bot['levelAtLair']} at the lair"
                    )
                    numbers = (
                        f"{bot['time']:.0f} s, {where}, "
                        f"{bot['deaths']} deaths, {bot['topUps']} top-ups"
                    ) + "".join(
                        f"; {met['name']} {met['seconds']:.0f} s, {met['lost']:.0f} health, "
                        f"{met['closest']:.2f} cells from a wall"
                        for met in bot["met"]
                    )
    except Exception as error:
        errors.append(f"stopped: {error}")
    return f"{title}: {numbers}", errors


def main() -> None:
    """Play every seed of the places with the class; exits non-zero when any had trouble."""
    parser = argparse.ArgumentParser(description="Play whole runs of the game")
    parser.add_argument("hero", choices=HEROES)
    parser.add_argument("seeds", nargs="+", type=int, metavar="seed")
    parser.add_argument("--setting", choices=[*PLACES, "all"], default="crypt")
    parser.add_argument("--boss", choices=[*BOSSES, "all"], help="Only fight this one")
    args = parser.parse_args()
    places = PLACES if args.setting == "all" else [args.setting]
    bosses = BOSSES if args.boss == "all" else [args.boss]
    # A seed given twice is one level
    seeds = dict.fromkeys(args.seeds)
    levels = [(place, boss, seed) for place in places for boss in bosses for seed in seeds]
    utf8_stdout()

    with ThreadPoolExecutor(WORKERS) as pool:
        results = list(pool.map(lambda level: play(args.hero, *level), levels))

    print()
    for summary, errors in results:
        print(f"[{'ERROR' if errors else 'OK'}] {summary}")
        for error in errors:
            print(f"   {error}")
    sys.exit(1 if any(errors for _, errors in results) else 0)


if __name__ == "__main__":
    main()
