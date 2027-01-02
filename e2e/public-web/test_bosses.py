#!/usr/bin/env python3
"""
E2E test for the bosses' pages

Matches: Bosses.vue (the eight links, facts, Fight it)
         SpriteStage.vue (the animations, Pause and Play)
         PhotoGallery.vue (the second photo, enlarged)
         Play.vue (/?fight=), TargetReadout.vue
         FigurePanel.vue (a beaten boss's painted figure, kept)
"""

from e2e.common.checks import (
    verify_absent,
    verify_attribute,
    verify_contains,
    verify_count,
    verify_focused,
    verify_not_found,
    verify_text,
    verify_url,
    verify_visible,
)
from e2e.common.forms import click_button
from e2e.common.game import (
    PHOTOS,
    dungeon,
    leave_panel,
    open_test_run,
    readout,
    set_run,
    verify_figures,
    win_figure,
)
from e2e.common.harness import launched_test, run_test
from e2e.common.page import button, current_link, heading, navigation, open_page
from e2e.common.widgets import (
    confirm_dialog,
    enlarge_photo,
    fact,
    load_failure,
    photo_thumbs,
    wait_for_dialog,
)


def test_bosses():
    """Test the bosses' links, their animations and photos, a fight and what it wins"""
    with launched_test("BOSSES E2E TEST", "public-web") as s:
        page = s.page

        # Step 1: The header leads to the first boss
        print("1. Opening the bosses from the header...")
        open_page(page, s.base_url, "/contact")
        click_button(navigation(page, "Main"), "Bosses")
        verify_url(page, f"{s.base_url}/bosses")
        bosses = navigation(page, "Bosses")
        verify_text(current_link(bosses), "The Code Reviewer")
        print("   [OK] The Code Reviewer is the first")

        # Step 2: A link leads to another; its sprite plays what is asked for until it is paused
        print("\n2. Playing an animation of another...")
        click_button(bosses, "Merge Conflict")
        verify_url(page, f"{s.base_url}/bosses/conflict")
        verify_visible(heading(page, 1, "Merge Conflict"))
        verify_text(current_link(bosses), "Merge Conflict")
        # The other two photos come once the sprite is in, or has failed
        verify_count(photo_thumbs(page), PHOTOS)
        verify_absent(load_failure(page))
        click_button(page, "Attack")
        verify_attribute(button(page, "Attack"), "aria-pressed", "true")
        verify_attribute(button(page, "Idle"), "aria-pressed", "false")
        click_button(page, "Pause")
        verify_visible(button(page, "Play"))
        print("   [OK] Merge Conflict attacks, and stands still")

        # Step 3: No page for one that is none
        print("\n3. Opening a boss that is none...")
        open_page(page, s.base_url, "/bosses/nobody")
        verify_not_found(page)
        print("   [OK] 404 page shown")

        # Step 4: An address of its own, and the miniature's photos
        print("\n4. Looking at a miniature...")
        open_page(page, s.base_url, "/bosses/angel")
        verify_text(fact(page, "Painted"), "Apr 2025")
        click_button(page, "The Deadline 2")
        verify_attribute(button(page, "The Deadline 2"), "aria-pressed", "true")
        enlarge_photo(page, "The Deadline")
        confirm_dialog(page, "Close")
        print("   [OK] The second photo of The Deadline enlarges")

        # Step 5: "Fight it" puts the hero in front of that boss, which wakes as it sees him
        print("\n5. Fighting it...")
        click_button(page, "Fight it")
        verify_url(page, f"{s.base_url}/?fight=angel")
        verify_focused(dungeon(page))
        verify_contains(readout(page), "The Deadline")
        print("   [OK] The Deadline stands before him")

        # Step 6: A beaten boss leaves its painted figure, and the next visit still has it
        print("\n6. Winning a figure...")
        open_test_run(page, s.base_url, boss="creep")
        set_run(page, health=1000)
        win_figure(page, "creep")
        verify_count(photo_thumbs(wait_for_dialog(page, title="Scope Creep")), PHOTOS)
        leave_panel(page)
        open_page(page, s.base_url, "/bosses")
        verify_figures(page, ["creep"])
        print("   [OK] The figure of Scope Creep is his")


if __name__ == "__main__":
    run_test(test_bosses)
