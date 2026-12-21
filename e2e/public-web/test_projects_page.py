#!/usr/bin/env python3
"""
E2E test for the projects pages

Matches: Projects.vue (project cards)
         ProjectDetail.vue (title, facts, Live demo, back link)
         LinkCard.vue, PageHeader.vue, AppFields.vue
         useApiData.ts (an unknown slug opens the 404 page)
"""

from e2e.common.checks import (
    verify_attribute,
    verify_count,
    verify_not_found,
    verify_text,
    verify_url,
    verify_visible,
)
from e2e.common.fixtures import SEEDED_PROJECT_SLUG, SEEDED_PROJECT_TITLE, unique_suffix
from e2e.common.forms import click_button
from e2e.common.harness import launched_test, run_test
from e2e.common.page import back_link, button, heading, open_page, press
from e2e.common.widgets import card_titles, fact

# The seeded project's facts (database/seeds/R__seed_portfolio_projects.sql)
FACTS = {"Dates": "May 2023 - Mar 2024", "Team size": "4", "Role": "Backend Lead"}
LIVE_URL = "https://shop.example.com"
SEEDED_PROJECTS = 4


def test_projects_page():
    """Test the projects list, a detail page by slug, the way back, and an unknown slug"""
    missing = f"/projects/no-such-project-{unique_suffix()}"

    with launched_test("PROJECTS E2E TEST", "public-web") as s:
        page = s.page

        # Step 1: The list shows the seeded projects
        print("1. Opening the projects list...")
        open_page(page, s.base_url, "/projects")
        verify_count(card_titles(page), SEEDED_PROJECTS, at_least=True)
        verify_visible(button(page, SEEDED_PROJECT_TITLE))
        print("   [OK] Seeded projects listed")

        # Step 2: A card opens the project's page by its slug
        print("\n2. Opening a project...")
        click_button(page, SEEDED_PROJECT_TITLE)
        verify_url(page, f"{s.base_url}/projects/{SEEDED_PROJECT_SLUG}")
        verify_visible(heading(page, 1, SEEDED_PROJECT_TITLE))
        for label, value in FACTS.items():
            verify_text(fact(page, label), value)
        verify_attribute(button(page, "Live demo"), "href", LIVE_URL)
        print("   [OK] Title, facts and live link shown")

        # Step 3: The back link returns to the list
        print("\n3. Going back to the list...")
        press(back_link(page))
        verify_url(page, f"{s.base_url}/projects")
        verify_visible(button(page, SEEDED_PROJECT_TITLE))
        print("   [OK] Back on the list")

        # Step 4: An unknown slug shows the 404 page at its own address
        print("\n4. Opening an unknown slug...")
        open_page(page, s.base_url, missing)
        verify_not_found(page)
        verify_url(page, f"{s.base_url}{missing}")
        print("   [OK] 404 page shown")


if __name__ == "__main__":
    run_test(test_projects_page)
