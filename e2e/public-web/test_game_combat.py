#!/usr/bin/env python3
"""
E2E test for a fight in the game

Matches: AbilityBar.vue (a locked ability, the potion), ResourceOrb.vue, ExperienceBar.vue
         Input, Orders, Fight (1 held, Q)
"""

import re

from e2e.common.checks import verify_attribute
from e2e.common.game import (
    HURRY,
    attack,
    globe,
    goals,
    open_test_run,
    set_run,
    walk_to,
)
from e2e.common.harness import launched_test, run_test
from e2e.common.page import button, press_key


def test_game_combat():
    """Test a locked ability, killing monsters for experience, and a potion"""
    with launched_test("GAME COMBAT E2E TEST", "public-web") as s:
        page = s.page

        # Step 1: The fighter learns his second ability at level 2; until then its key does nothing
        print("1. Pressing a locked ability...")
        open_test_run(page, s.base_url, "fighter")
        verify_attribute(button(page, "Second Wind, level 2"), "aria-disabled", "true")
        press_key(page, "2")
        print("   [OK] Second Wind is locked")

        # Step 2: The nearest room with monsters; by then the key would have cost stamina
        print("\n2. Walking up to monsters...")
        rooms = (goal for goal in goals(page) if goal["list"] == "rooms")
        walk_to(page, next(room for room in rooms if room["hasMonsters"]), HURRY)
        verify_attribute(globe(page, "Stamina"), "aria-valuetext", "20 / 20")
        print("   [OK] In their room, with all his stamina")

        # Step 3: Holding 1 strikes again and again; fights differ, so he has health for the worst,
        # and a level far from the next one, which would fill it to his own
        print("\n3. Fighting them...")
        set_run(page, level=3, experience=900, health=1000)
        # They may have bitten him already
        verify_attribute(globe(page, "Health"), "aria-valuenow", re.compile(r"^\d{3,4}$"))
        attack(page)
        print("   [OK] They fell and brought experience")

        # Step 4: Q drinks a potion
        print("\n4. Drinking a potion...")
        set_run(page, health=1)
        verify_attribute(globe(page, "Health"), "aria-valuenow", "1")
        press_key(page, "q")
        verify_attribute(globe(page, "Health"), "aria-valuenow", re.compile(r"^\d\d$"))
        print("   [OK] It healed him")


if __name__ == "__main__":
    run_test(test_game_combat)
