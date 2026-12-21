#!/usr/bin/env python3
"""
E2E test for the contact form recipients list

Matches: MessagingRecipients.vue (search, table, Add/Edit Recipient modal, delete confirm)
         Messaging.vue (Recipients tab)
"""

from playwright.sync_api import Locator

from e2e.common.checks import verify_contains, verify_field_errors
from e2e.common.domain import create_listed, delete_listed, edit_listed
from e2e.common.fixtures import RECIPIENTS, unique_suffix
from e2e.common.forms import click_button, click_switch, fill_input
from e2e.common.harness import launched_test, run_test


def edit_recipient(dialog: Locator) -> None:
    """Switch the recipient off."""
    click_switch(dialog, "Active")


def test_recipients_crud():
    """Test the recipients list: validation, create, deactivate, reload, delete"""
    suffix = unique_suffix()
    email = f"e2e-{suffix}@example.com"
    renamed = f"e2e-edited-{suffix}@example.com"
    name = f"E2E Recipient {suffix}"

    def fill_recipient(dialog: Locator) -> None:
        fill_input(dialog, "Name", name)
        fill_input(dialog, "Email", "not-an-email")
        click_button(dialog, "Create")
        verify_field_errors(dialog, 1)
        print("   [OK] Malformed email refused")
        fill_input(dialog, "Email", email)

    with launched_test("RECIPIENTS E2E TEST", "admin-web", signed_in_as="admin") as s:
        page = s.page

        # Step 1: Refuse an empty form, then create the recipient
        print("1. Creating a recipient...")
        row = create_listed(page, s.base_url, RECIPIENTS, email, fill_recipient, 2, s.on_cleanup)

        # Step 2: The row shows the name and the active status
        print("\n2. Verifying the row...")
        verify_contains(row, name)
        verify_contains(row, "Active")
        print("   [OK] Name and Active status shown")

        # Step 3: Change the email and switch it off; the change survives a reload
        print("\n3. Editing the recipient...")
        row = edit_listed(page, RECIPIENTS, email, renamed, edit_recipient, s.on_cleanup)
        verify_contains(row, "Inactive")
        print("   [OK] Inactive status shown")

        # Step 4: Delete the recipient
        print("\n4. Deleting the recipient...")
        delete_listed(page, RECIPIENTS, renamed)


if __name__ == "__main__":
    run_test(test_recipients_crud)
