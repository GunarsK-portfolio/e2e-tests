#!/usr/bin/env python3
"""
E2E test for the game's title card, the site's home page

Matches: Play.vue (Plain version, the start of a run)
         TitleCard.vue (class picker, Enter), ChoiceGroup.vue (arrow keys)
         useGameSave.ts, theme.js (the plain choice and the class remembered)
         SiteLinks.vue (Play the dungeon)
"""

from e2e.common.checks import verify_checked, verify_focused, verify_url, verify_visible
from e2e.common.forms import choice, click_button
from e2e.common.game import dungeon
from e2e.common.harness import launched_test, run_test
from e2e.common.page import button, open_page, press_key


def test_game_title():
    """Test the way past the game, the class picker, the start and what the site remembers"""
    with launched_test("GAME TITLE E2E TEST", "public-web") as s:
        page = s.page
        home, resume = f"{s.base_url}/", f"{s.base_url}/resume"

        # Step 1: "Plain version" is the first stop and leads to the resume
        print("1. Leaving for the plain version...")
        open_page(page, s.base_url, "/")
        plain = button(page, "Plain version")
        verify_visible(plain)
        press_key(page, "Tab")
        verify_focused(plain)
        press_key(page, "Enter")
        verify_url(page, resume)
        print("   [OK] First tab stop; the resume opened")

        # Step 2: The site opens on the resume from then on, and its header leads back to the game
        print("\n2. Coming back to the site...")
        open_page(page, s.base_url, "/")
        verify_url(page, resume)
        click_button(page, "Play the dungeon")
        verify_url(page, home)
        verify_visible(plain)
        print("   [OK] Plain choice remembered; the header link opened the game")

        # Step 3: The arrow keys move the class
        print("\n3. Choosing a class by keyboard...")
        verify_checked(choice(page, "Wizard"))
        press_key(choice(page, "Wizard"), "ArrowRight")
        verify_checked(choice(page, "Fighter"))
        verify_focused(choice(page, "Fighter"))
        print("   [OK] Wizard first; the arrow key chose the Fighter")

        # Step 4: "Enter" starts the run
        print("\n4. Entering...")
        press_key(button(page, "Enter"), "Enter")
        verify_focused(dungeon(page))
        verify_visible(button(page, "Menu"))
        print("   [OK] The dungeon has the keys; the menu button shows")

        # Step 5: Playing clears the plain choice, and the class stays
        print("\n5. Opening the site again...")
        open_page(page, s.base_url, "/")
        verify_url(page, home)
        verify_checked(choice(page, "Fighter"))
        print("   [OK] The game opens again, with the Fighter chosen")


if __name__ == "__main__":
    run_test(test_game_title)
