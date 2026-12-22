#!/usr/bin/env python3
"""
E2E test for the public site's error states

Matches: ErrorPage.vue (404 and 403 pages, Go to the home page)
         LoadState.vue (a failed load shown in place, Try again)
         useApiData.ts (a 500 is not retried)
         Play.vue (the home page: Plain version)
"""

from e2e.common.checks import (
    verify_absent,
    verify_contains,
    verify_count,
    verify_hidden,
    verify_not_found,
    verify_request_count,
    verify_url,
    verify_visible,
)
from e2e.common.fixtures import unique_suffix
from e2e.common.forms import click_button
from e2e.common.harness import launched_test, run_test
from e2e.common.page import button, fail_requests, heading, open_page
from e2e.common.widgets import card_titles, load_failure, toasts

PROJECTS_API = "**/api/v1/projects"


def test_error_pages():
    """Test the 404 and 403 pages, and an API failure shown in place"""
    suffix = unique_suffix()
    reason = f"E2E failure {suffix}"

    with launched_test("ERROR PAGES E2E TEST", "public-web") as s:
        page = s.page

        # Step 1: An unknown address shows the 404 page, which leads home
        print("1. Opening an unknown address...")
        open_page(page, s.base_url, f"/no-such-page-{suffix}")
        verify_not_found(page)
        click_button(page, "Go to the home page")
        verify_url(page, f"{s.base_url}/")
        verify_visible(button(page, "Plain version"))
        print("   [OK] 404 page shown; its button leads home")

        # Step 2: /forbidden shows the 403 page
        print("\n2. Opening /forbidden...")
        open_page(page, s.base_url, "/forbidden")
        verify_visible(heading(page, 1, "Access forbidden"))
        print("   [OK] 403 page shown")

        # Step 3: A 500 is asked once and shown in place, without a toast
        print("\n3. Failing the projects API...")
        asked = fail_requests(page, PROJECTS_API, 500, reason)
        open_page(page, s.base_url, "/projects")
        failure = load_failure(page)
        verify_contains(failure, reason)
        verify_visible(button(failure, "Try again"))
        verify_request_count(asked, 1)
        verify_absent(toasts(page))
        print("   [OK] One request; failure shown in place; no toast")

        # Step 4: Try again loads the list
        print("\n4. Trying again...")
        click_button(failure, "Try again")
        verify_hidden(failure)
        verify_count(card_titles(page), 1, at_least=True)
        verify_request_count(asked, 2)
        print("   [OK] List loaded on the second try")


if __name__ == "__main__":
    run_test(test_error_pages)
