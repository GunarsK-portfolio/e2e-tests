#!/usr/bin/env python3
"""
E2E test for the game's title card, the site's home page

Matches: Play.vue (Plain version, the start of a run)
         TitleCard.vue (class and place pickers, Enter), ChoiceGroup.vue (arrow keys)
         useGameSave.ts, theme.js (the plain choice, the class and the last place remembered)
         SiteLinks.vue (Play the dungeon)
"""

from e2e.common.checks import verify_checked, verify_focused, verify_url, verify_visible
from e2e.common.forms import choice, click_button
from e2e.common.game import dungeon
from e2e.common.harness import launched_test, run_test
from e2e.common.page import button, open_page, press_key


def test_game_title():
    """Test the way past the game, the pickers, the start and what the site remembers"""
    with launched_test("GAME TITLE E2E TEST", "public-web") as s:
        page = s.page
        resume = f"{s.base_url}/resume"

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
        verify_url(page, f"{s.base_url}/")
        print("   [OK] Plain choice remembered; the header link opened the game")

        # Step 3: The arrow keys move the class and the place
        print("\n3. Choosing a class and a place by keyboard...")
        verify_checked(choice(page, "Wizard"))
        press_key(choice(page, "Wizard"), "ArrowRight")
        verify_checked(choice(page, "Fighter"))
        verify_focused(choice(page, "Fighter"))
        press_key(choice(page, "Crypt"), "ArrowRight")
        verify_checked(choice(page, "Castle"))
        verify_focused(choice(page, "Castle"))
        print("   [OK] Wizard first; the arrow key chose the Fighter, and the Castle")

        # Step 4: "Enter" starts the run
        print("\n4. Entering...")
        press_key(button(page, "Enter"), "Enter")
        verify_focused(dungeon(page))
        verify_visible(button(page, "Menu"))
        print("   [OK] The dungeon has the keys; the menu button shows")

        # Step 5: Playing clears the plain choice; the class stays, the place is another one
        print("\n5. Opening the site again...")
        open_page(page, s.base_url, "/")
        verify_checked(choice(page, "Fighter"))
        verify_checked(choice(page, "Castle"), checked=False)
        print("   [OK] The game opens again, with the Fighter chosen, in another place")


if __name__ == "__main__":
    run_test(test_game_title)
