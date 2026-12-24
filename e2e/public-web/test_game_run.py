#!/usr/bin/env python3
"""
E2E test for a run of the game

Matches: Play.vue (the panel, the menu, leaving the page)
         PlayScene.ts, Orders, Input (walking up to an object, E)
         PortfolioPanel.vue (Who I am), TitleCard.vue (a place for the new run)
"""

from e2e.common.checks import (
    verify_count,
    verify_url,
    verify_visible,
)
from e2e.common.forms import choice, click_button
from e2e.common.game import (
    dungeon,
    enter_dungeon,
    goals,
    leave_panel,
    open_test_run,
    verify_game_gone,
    walk_to,
)
from e2e.common.harness import launched_test, run_test
from e2e.common.page import button, press_key
from e2e.common.widgets import confirm_dialog, wait_for_dialog

SIGN_TITLE = "Who I am"


def test_game_run():
    """Test reading the signpost, a new run, and leaving the game and coming back"""
    with launched_test("GAME RUN E2E TEST", "public-web") as s:
        page = s.page

        # Step 1: The hero walks up to the signpost, which opens its panel; Esc closes it
        print("1. Walking to the signpost...")
        open_test_run(page, s.base_url)
        walk_to(page, next(goal for goal in goals(page) if goal["name"] == "intro"))
        wait_for_dialog(page, title=SIGN_TITLE)
        leave_panel(page)
        print("   [OK] Its panel opened; Esc gave the keys back")

        # Step 2: Beside it, E reads it again
        print("\n2. Reading it by key...")
        press_key(page, "e")
        wait_for_dialog(page, title=SIGN_TITLE)
        confirm_dialog(page, "Close")
        print("   [OK] E opened the panel; Close closed it")

        # Step 3: A new run starts from the title card, in the place chosen there
        print("\n3. Starting a new run...")
        click_button(page, "Menu")
        click_button(wait_for_dialog(page, title="Menu"), "New run")
        press_key(choice(page, "Crypt"), "ArrowLeft")
        enter_dungeon(page, "swamp")
        print("   [OK] The title card came back; Enter started the new run in the Swamp")

        # Step 4: Leaving takes the game away, and coming back shows the title card
        print("\n4. Leaving and coming back...")
        click_button(page, "Plain version")
        verify_url(page, f"{s.base_url}/resume")
        verify_game_gone(page)
        click_button(page, "Play the dungeon")
        verify_visible(button(page, "Enter"))
        verify_count(dungeon(page), 1)
        print("   [OK] No game on the resume; one new game behind the title card")


if __name__ == "__main__":
    run_test(test_game_run)
