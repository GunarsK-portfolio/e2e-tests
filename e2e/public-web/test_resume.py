#!/usr/bin/env python3
"""
E2E test for the resume page

Matches: Resume.vue (sections, years of experience, project links, Save as PDF)
         AppFields.vue (Years of experience)
         routes.ts (/ shows the resume)
"""

from datetime import date, datetime, timezone

from playwright.sync_api import Page

from e2e.common.checks import verify_enabled, verify_text, verify_url, verify_visible
from e2e.common.fixtures import SEEDED_PROJECT_SLUG, SEEDED_PROJECT_TITLE
from e2e.common.forms import click_button
from e2e.common.harness import launched_test, run_test
from e2e.common.page import button, heading, open_page
from e2e.common.widgets import fact

SECTIONS = ["Experience", "Projects", "Skills", "Certifications"]
# The earliest seeded job's start (database/seeds/R__seed_work_experience.sql)
FIRST_JOB = date(2017, 9, 1)


def verify_resume(page: Page) -> None:
    """Assert every section shows, in order, and the PDF can be saved."""
    verify_text(heading(page, 2), SECTIONS)
    verify_enabled(button(page, "Save as PDF"))


def test_resume():
    """Test the resume: sections in order, years, a project link, Save as PDF, the / alias"""
    today = datetime.now(timezone.utc).date()
    years = today.year - FIRST_JOB.year - (today < FIRST_JOB.replace(year=today.year))

    with launched_test("RESUME E2E TEST", "public-web") as s:
        page = s.page

        # Step 1: Every section loads, in order, and the PDF can be saved
        print("1. Opening the resume...")
        open_page(page, s.base_url, "/resume")
        verify_resume(page)
        print("   [OK] Sections in order; Save as PDF enabled")

        # Step 2: Years of experience count from the earliest job
        print("\n2. Verifying the years of experience...")
        verify_text(fact(page, "Years of experience"), str(years))
        print(f"   [OK] {years} years")

        # Step 3: A project's title opens its page by slug
        print("\n3. Opening a project...")
        click_button(page, SEEDED_PROJECT_TITLE)
        verify_url(page, f"{s.base_url}/projects/{SEEDED_PROJECT_SLUG}")
        verify_visible(heading(page, 1, SEEDED_PROJECT_TITLE))
        print(f"   [OK] '{SEEDED_PROJECT_TITLE}' opened at its slug")

        # Step 4: / shows the same page and stays at /
        print("\n4. Opening the site root...")
        open_page(page, s.base_url, "/")
        verify_resume(page)
        verify_url(page, f"{s.base_url}/")
        print("   [OK] / shows the resume")


if __name__ == "__main__":
    run_test(test_resume)
