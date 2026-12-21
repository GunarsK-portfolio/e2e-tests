#!/usr/bin/env python3
"""
E2E test for the miniatures pages

Matches: Miniatures.vue (theme cards)
         MiniatureTheme.vue (title, miniature cards)
         MiniatureProject.vue (title, facts, back link to its theme)
         LinkCard.vue, PageHeader.vue, AppFields.vue
"""

import re

from e2e.common.checks import verify_count, verify_text, verify_url, verify_visible
from e2e.common.fixtures import SEEDED_MINIATURE, SEEDED_THEME
from e2e.common.forms import click_button
from e2e.common.harness import launched_test, run_test
from e2e.common.page import back_link, button, heading, open_page, press
from e2e.common.widgets import card_titles, fact

# The seeded themes, and the seeded theme's miniatures (database/seeds/R__005_*, R__006_*)
SEEDED_THEMES = 6
MINIATURES = [SEEDED_MINIATURE, "Shallan Davar", "Dalinar Kholin"]
FACTS = {
    "Scale": "32mm",
    "Manufacturer": "Custom 3D Print",
    "Completed": "Jan 2024",
    "Time spent": "15.5 hours",
    "Difficulty": "Advanced",
}
THEME_URL = re.compile(r"/miniatures/themes/\d+$")
MINIATURE_URL = re.compile(r"/miniatures/projects/\d+$")


def test_miniatures_gallery():
    """Test the themes, one theme's miniatures, and one miniature's details"""
    with launched_test("MINIATURES GALLERY E2E TEST", "public-web") as s:
        page = s.page

        # Step 1: The themes page lists the seeded themes
        print("1. Opening the themes...")
        open_page(page, s.base_url, "/miniatures")
        verify_count(card_titles(page), SEEDED_THEMES, at_least=True)
        verify_visible(button(page, SEEDED_THEME))
        print("   [OK] Seeded themes listed")

        # Step 2: A theme lists its miniatures in order
        print("\n2. Opening a theme...")
        click_button(page, SEEDED_THEME)
        verify_url(page, THEME_URL)
        theme_url = page.url
        verify_visible(heading(page, 1, SEEDED_THEME))
        verify_text(card_titles(page), MINIATURES)
        print(f"   [OK] '{SEEDED_THEME}' lists its {len(MINIATURES)} miniatures")

        # Step 3: A miniature shows its details
        print("\n3. Opening a miniature...")
        click_button(page, SEEDED_MINIATURE)
        verify_url(page, MINIATURE_URL)
        verify_visible(heading(page, 1, SEEDED_MINIATURE))
        for label, value in FACTS.items():
            verify_text(fact(page, label), value)
        print("   [OK] Scale, maker, date, time and difficulty shown")

        # Step 4: The back link names the theme and returns to it
        print("\n4. Going back to the theme...")
        verify_text(back_link(page), SEEDED_THEME)
        press(back_link(page))
        verify_url(page, theme_url)
        verify_visible(heading(page, 1, SEEDED_THEME))
        print("   [OK] Back on the theme")


if __name__ == "__main__":
    run_test(test_miniatures_gallery)
