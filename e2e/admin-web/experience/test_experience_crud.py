#!/usr/bin/env python3
"""
E2E test for the work experience list

Matches: WorkExperience.vue (search, table, Add/Edit Work Experience modal, delete confirm)
"""

from playwright.sync_api import Locator

from e2e.common.checks import verify_contains, verify_editable
from e2e.common.domain import create_listed, delete_listed, edit_listed
from e2e.common.fixtures import EXPERIENCE, unique_suffix
from e2e.common.forms import field_input, fill_input, tick_checkbox
from e2e.common.harness import launched_test, run_test
from e2e.common.widgets import fill_date


def fill_experience(dialog: Locator) -> None:
    """Fill the Add Work Experience form below the company: a past job."""
    fill_input(dialog, "Position", "E2E Engineer")
    fill_input(dialog, "Description", "Built by an E2E test.")
    fill_date(dialog, "Start Date", "2021-03")
    fill_date(dialog, "End Date", "2023-08")


def edit_experience(dialog: Locator) -> None:
    """Change the position and make it the current job, which locks the end date."""
    fill_input(dialog, "Position", "E2E Lead")
    tick_checkbox(dialog, "Currently working here")
    verify_editable(field_input(dialog, "End Date"), editable=False)
    print("   [OK] A current job locks the end date")


def test_experience_crud():
    """Test the work experience list: validation, create, period, current job, reload, delete"""
    suffix = unique_suffix()
    company = f"E2E Company {suffix}"
    renamed = f"E2E Company Edited {suffix}"

    with launched_test("EXPERIENCE E2E TEST", "admin-web", signed_in_as="admin") as s:
        page = s.page

        # Step 1: Refuse an empty form, then create the job
        print("1. Creating a job...")
        row = create_listed(page, s.base_url, EXPERIENCE, company, fill_experience, 3, s.on_cleanup)

        # Step 2: The row shows the position, the period and the past status
        print("\n2. Verifying the row...")
        verify_contains(row, "E2E Engineer")
        verify_contains(row, "2021-03 - 2023-08")
        verify_contains(row, "Past")
        print("   [OK] Position, period and Past status shown")

        # Step 3: Make it the current job; the change survives a reload
        print("\n3. Editing the job...")
        row = edit_listed(page, EXPERIENCE, company, renamed, edit_experience, s.on_cleanup)
        verify_contains(row, "E2E Lead")
        verify_contains(row, "2021-03 - Present")
        verify_contains(row, "Current")
        print("   [OK] New position, open period and Current status shown")

        # Step 4: Delete the job
        print("\n4. Deleting the job...")
        delete_listed(page, EXPERIENCE, renamed)


if __name__ == "__main__":
    run_test(test_experience_crud)
