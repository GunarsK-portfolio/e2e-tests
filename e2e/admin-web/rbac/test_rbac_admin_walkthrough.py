#!/usr/bin/env python3
"""
E2E test for what the admin role reaches: every screen, editable

Matches: AppSidebar.vue (every item), Dashboard.vue (every card, Manage / Edit Profile)
         Skills.vue, WorkExperience.vue, Certifications.vue, PortfolioProjects.vue,
         MiniaturesProjects.vue, MiniaturesThemes.vue, MiniaturesPaints.vue,
         MessagingRecipients.vue (Add button, Edit and Delete row actions)
         Profile.vue (editable fields, Save Changes, avatar upload)
"""

from e2e.common.domain import create_row, verify_list_access, verify_profile_access
from e2e.common.fixtures import (
    ADMIN_SCREENS,
    RECIPIENTS,
    SEEDED_LISTS,
    unique_suffix,
    verify_screen_access,
)
from e2e.common.harness import launched_test, run_test


def test_rbac_admin_walkthrough():
    """Test the admin sees every screen and may edit each list and the profile"""
    recipient = f"e2e-access-{unique_suffix()}@example.com"

    with launched_test("RBAC ADMIN WALKTHROUGH E2E TEST", "admin-web", signed_in_as="admin") as s:
        page = s.page

        # Step 1: Every sidebar item and every dashboard card, each offering to manage
        print("1. Checking the sidebar and the dashboard...")
        verify_screen_access(page, s.base_url, ADMIN_SCREENS, editable=True)

        # Step 2: Every list offers Add, and Edit and Delete on a row; the recipient is its own
        print("\n2. Checking every list...")
        body = {"email": recipient, "name": "E2E Recipient", "isActive": False}
        create_row(page, RECIPIENTS, body, s.on_cleanup)
        for screen, row in (*SEEDED_LISTS, (RECIPIENTS, recipient)):
            verify_list_access(page, s.base_url, screen, row, editable=True)

        # Step 3: The profile is editable
        print("\n3. Checking the profile...")
        verify_profile_access(page, s.base_url, editable=True)


if __name__ == "__main__":
    run_test(test_rbac_admin_walkthrough)
