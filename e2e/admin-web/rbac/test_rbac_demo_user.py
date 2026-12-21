#!/usr/bin/env python3
"""
E2E test for what the demo role cannot do: read-only content, no messaging

Matches: AppSidebar.vue and Dashboard.vue (no Messaging; View / View Profile buttons)
         Skills.vue, WorkExperience.vue, Certifications.vue, PortfolioProjects.vue,
         MiniaturesProjects.vue, MiniaturesThemes.vue, MiniaturesPaints.vue
           (no Add button, View instead of Edit and Delete)
         Profile.vue (disabled fields, no Save Changes, no avatar upload)
         router/index.js (/messaging redirects to /403), Forbidden.vue
"""

from e2e.common.checks import verify_text_visible, verify_url
from e2e.common.domain import verify_api_refused, verify_list_access, verify_profile_access
from e2e.common.fixtures import (
    ADMIN_SCREENS,
    RECIPIENTS,
    SEEDED_LISTS,
    THEMES,
    verify_screen_access,
)
from e2e.common.harness import launched_test, run_test
from e2e.common.page import open_page

# The demo role reads every screen but Messaging (database/migrations/R__003_seed_role_scopes.sql)
DEMO_SCREENS = [screen for screen in ADMIN_SCREENS if screen.path != "/messaging"]


def test_rbac_demo_user():
    """Test the demo role reads content but edits nothing and never reaches messaging"""
    with launched_test("RBAC DEMO USER E2E TEST", "admin-web", signed_in_as="demo") as s:
        page = s.page

        # Step 1: No Messaging in the sidebar or on the dashboard; cards offer View
        print("1. Checking the sidebar and the dashboard...")
        verify_screen_access(page, s.base_url, DEMO_SCREENS, editable=False)

        # Step 2: No list offers Add, and a seeded row offers View alone
        print("\n2. Checking every list...")
        for screen, row in SEEDED_LISTS:
            verify_list_access(page, s.base_url, screen, row, editable=False)

        # Step 3: The profile is read-only
        print("\n3. Checking the profile...")
        verify_profile_access(page, s.base_url, editable=False)

        # Step 4: Messaging is forbidden, in the app and at the API
        print("\n4. Opening messaging...")
        open_page(page, s.base_url, "/messaging")
        verify_url(page, f"{s.base_url}/403")
        verify_text_visible(page, "Access Forbidden")
        print("   [OK] /messaging redirects to /403")
        verify_api_refused(page, "GET", "/messages", api="messaging")
        verify_api_refused(page, "GET", RECIPIENTS.api_path, api=RECIPIENTS.api)

        # Step 5: The API refuses writes; an empty body could never save even if let through
        print("\n5. Writing through the API...")
        verify_api_refused(page, "POST", THEMES.api_path, {})
        verify_api_refused(page, "PUT", "/portfolio/profile", {})


if __name__ == "__main__":
    run_test(test_rbac_demo_user)
