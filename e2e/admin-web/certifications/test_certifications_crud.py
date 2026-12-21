#!/usr/bin/env python3
"""
E2E test for the certifications list

Matches: Certifications.vue (search, table, Add/Edit Certification modal, delete confirm)
"""

from playwright.sync_api import Locator

from e2e.common.checks import verify_contains, verify_field_errors, verify_visible
from e2e.common.domain import create_listed, delete_listed, edit_listed
from e2e.common.fixtures import CERTIFICATIONS, unique_suffix
from e2e.common.forms import click_button, fill_input
from e2e.common.harness import launched_test, run_test
from e2e.common.page import button
from e2e.common.widgets import expand_section, fill_date


def edit_certification(dialog: Locator) -> None:
    """Change the issuer and move the expiry into the past."""
    fill_input(dialog, "Issuer", "E2E Authority Edited")
    fill_date(dialog, "Issue Date", "2020-01-15")
    fill_date(dialog, "Expiry Date", "2021-01-15")


def test_certifications_crud():
    """Test the certifications list: validation, create, status, edit, reload, delete"""
    suffix = unique_suffix()
    name = f"E2E Certification {suffix}"
    renamed = f"E2E Certification Edited {suffix}"

    def fill_certification(dialog: Locator) -> None:
        fill_input(dialog, "Issuer", "E2E Authority")
        fill_date(dialog, "Issue Date", "2024-06-01")
        fill_date(dialog, "Expiry Date", "2024-01-01")
        click_button(dialog, "Create")
        verify_field_errors(dialog, 1)
        print("   [OK] Expiry before issue refused")
        fill_date(dialog, "Expiry Date", "2030-06-01")
        expand_section(dialog, "Credential Details")
        # The credential ID is unique, so a killed run's row never blocks the next
        fill_input(dialog, "Credential ID", f"E2E-CERT-{suffix}")
        fill_input(dialog, "Credential URL", "https://example.com/verify")

    with launched_test("CERTIFICATIONS E2E TEST", "admin-web", signed_in_as="admin") as s:
        page = s.page

        # Step 1: Refuse an empty form, then create the certification
        print("1. Creating a certification...")
        row = create_listed(
            page, s.base_url, CERTIFICATIONS, name, fill_certification, 3, s.on_cleanup
        )

        # Step 2: The row shows the issuer, a valid status and the verify link
        print("\n2. Verifying the row...")
        verify_contains(row, "E2E Authority")
        verify_contains(row, "Valid")
        verify_visible(button(row, "Verify"))
        print("   [OK] Issuer, Valid status and Verify link shown")

        # Step 3: Edit the certification; the change survives a reload
        print("\n3. Editing the certification...")
        row = edit_listed(page, CERTIFICATIONS, name, renamed, edit_certification, s.on_cleanup)
        verify_contains(row, "E2E Authority Edited")
        verify_contains(row, "Expired")
        print("   [OK] New issuer and Expired status shown")

        # Step 4: Delete the certification
        print("\n4. Deleting the certification...")
        delete_listed(page, CERTIFICATIONS, renamed)


if __name__ == "__main__":
    run_test(test_certifications_crud)
