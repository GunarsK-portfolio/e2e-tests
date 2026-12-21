#!/usr/bin/env python3
"""
E2E test for the skills and skill types lists

Matches: Skills.vue (Skills and Skill Types tabs: search, tables, Add/Edit Skill and
         Add/Edit Skill Type modals, delete confirms)
"""

from playwright.sync_api import Locator

from e2e.common.checks import verify_contains
from e2e.common.domain import create_listed, delete_listed, edit_listed, open_list
from e2e.common.fixtures import SKILL_TYPES, SKILLS, unique_suffix
from e2e.common.forms import click_switch, fill_input, select_option
from e2e.common.harness import launched_test, run_test


def fill_skill_type(dialog: Locator) -> None:
    """Fill the Add Skill Type form below the name."""
    fill_input(dialog, "Description", "Made by an E2E test.")


def edit_skill_type(dialog: Locator) -> None:
    """Change the type's description."""
    fill_input(dialog, "Description", "Edited by an E2E test.")


def edit_skill(dialog: Locator) -> None:
    """Show the skill on the public site."""
    click_switch(dialog, "Visible")


def test_skills_crud():
    """Test both lists: a skill type, then a skill of that type, each through the list path"""
    suffix = unique_suffix()
    type_name = f"E2E Type {suffix}"
    type_renamed = f"E2E Type Edited {suffix}"
    skill = f"E2E Skill {suffix}"
    skill_renamed = f"E2E Skill Edited {suffix}"

    def fill_skill(dialog: Locator) -> None:
        select_option(dialog, "Skill Type", type_renamed)
        click_switch(dialog, "Visible")

    with launched_test("SKILLS E2E TEST", "admin-web", signed_in_as="admin") as s:
        page = s.page

        # Step 1: Refuse an empty skill type form, then create the type
        print("1. Creating a skill type...")
        row = create_listed(
            page, s.base_url, SKILL_TYPES, type_name, fill_skill_type, 1, s.on_cleanup
        )
        verify_contains(row, "Made by an E2E test.")
        print("   [OK] Description shown")

        # Step 2: Edit the type; the change survives a reload
        print("\n2. Editing the skill type...")
        row = edit_listed(page, SKILL_TYPES, type_name, type_renamed, edit_skill_type, s.on_cleanup)
        verify_contains(row, "Edited by an E2E test.")
        print("   [OK] New description shown")

        # Step 3: Refuse an empty skill form, then create a hidden skill of the new type
        print("\n3. Creating a skill...")
        row = create_listed(page, s.base_url, SKILLS, skill, fill_skill, 2, s.on_cleanup)
        verify_contains(row, type_renamed)
        verify_contains(row, "No")
        print("   [OK] Type and hidden state shown")

        # Step 4: Edit the skill; the change survives a reload
        print("\n4. Editing the skill...")
        row = edit_listed(page, SKILLS, skill, skill_renamed, edit_skill, s.on_cleanup)
        verify_contains(row, "Yes")
        print("   [OK] Visible state shown")

        # Step 5: Delete the skill, then its type
        print("\n5. Deleting the skill and its type...")
        delete_listed(page, SKILLS, skill_renamed)
        open_list(page, s.base_url, SKILL_TYPES)
        delete_listed(page, SKILL_TYPES, type_renamed)


if __name__ == "__main__":
    run_test(test_skills_crud)
