#!/usr/bin/env python3
"""
E2E test for the portfolio projects list

Matches: PortfolioProjects.vue (search, table, Add/Edit Project modal, slug, delete confirm)
         MarkdownEditor.vue (Long Description)
         ImageUpload.vue, ImageFile.vue (Project Image)
"""

from playwright.sync_api import Locator

from e2e.common.checks import (
    verify_contains,
    verify_editable,
    verify_text_visible,
    verify_value,
    verify_visible,
)
from e2e.common.domain import (
    create_listed,
    delete_listed,
    edit_listed,
    find_listed,
    open_add_dialog,
    type_new_name,
)
from e2e.common.fixtures import PROJECTS, png_file, unique_suffix
from e2e.common.forms import (
    attach_files,
    click_button,
    click_switch,
    field_input,
    fill_input,
    fill_rich_text,
    rich_text,
    select_option,
)
from e2e.common.harness import launched_test, run_test
from e2e.common.page import button
from e2e.common.widgets import confirm_dialog, expand_section, fill_date

LONG_DESCRIPTION = ["Built end to end.", "Shipped and kept running."]


def test_portfolio_projects_crud():
    """Test the projects list: validation, slug, taken slug, image, edit, ongoing, reload, delete"""
    suffix = unique_suffix()
    name = f"E2E Project {suffix}"
    renamed = f"E2E Project Edited {suffix}"
    rival = f"E2E Project Rival {suffix}"
    slug = f"e2e-project-{suffix}"
    role = f"Role {suffix}"

    def fill_project(dialog: Locator) -> None:
        verify_value(field_input(dialog, "Slug"), slug)
        print("   [OK] Slug filled from the title")
        select_option(dialog, "Category", "Web Application")
        fill_input(dialog, "Role", role)
        fill_input(dialog, "Short Description", "An E2E project.")
        fill_rich_text(dialog, "Long Description (Markdown)", LONG_DESCRIPTION)
        links = expand_section(dialog, "Links & Media")
        fill_input(links, "GitHub URL", "https://github.com/example/e2e")
        attach_files(links, "Project Image", [png_file("project.png")])
        verify_visible(button(links, "Remove Image"))
        print("   [OK] Image uploaded")
        timeline = expand_section(dialog, "Timeline")
        fill_date(timeline, "Start Date", "2024-01-15")
        fill_date(timeline, "End Date", "2024-06-30")

    def edit_project(dialog: Locator) -> None:
        verify_value(field_input(dialog, "Slug"), slug)
        print("   [OK] A saved slug stays when the title changes")
        verify_contains(rich_text(dialog, "Long Description (Markdown)"), LONG_DESCRIPTION[-1])
        verify_visible(button(expand_section(dialog, "Links & Media"), "Remove Image"))
        print("   [OK] Long description and image kept")
        select_option(dialog, "Category", "Mobile Application")
        timeline = expand_section(dialog, "Timeline")
        click_switch(timeline, "Ongoing")
        verify_editable(field_input(timeline, "End Date"), editable=False)
        print("   [OK] Ongoing locks the end date")

    with launched_test("PORTFOLIO PROJECTS E2E TEST", "admin-web", signed_in_as="admin") as s:
        page = s.page

        # Step 1: Refuse an empty form, then create the project
        print("1. Creating a project...")
        row = create_listed(page, s.base_url, PROJECTS, name, fill_project, 2, s.on_cleanup)
        verify_contains(row, "Web Application")
        verify_contains(row, role)
        verify_contains(row, "2024-01-15 - 2024-06-30")
        print("   [OK] Category, role and period shown")
        find_listed(page, PROJECTS, role)
        print("   [OK] Found by role")

        # Step 2: A second project with the same slug is refused with the API's reason
        print("\n2. Reusing the slug...")
        dialog = open_add_dialog(page, PROJECTS)
        type_new_name(page, dialog, PROJECTS, rival, s.on_cleanup)
        fill_input(dialog, "Slug", slug)
        click_button(dialog, "Create")
        verify_text_visible(page, "slug already exists")
        confirm_dialog(page, "Cancel")
        print("   [OK] Taken slug refused")

        # Step 3: Edit the project; the change survives a reload
        print("\n3. Editing the project...")
        row = edit_listed(page, PROJECTS, name, renamed, edit_project, s.on_cleanup)
        verify_contains(row, "Mobile Application")
        verify_contains(row, "2024-01-15 - Present")
        print("   [OK] New category and ongoing period shown")

        # Step 4: Delete the project
        print("\n4. Deleting the project...")
        delete_listed(page, PROJECTS, renamed)


if __name__ == "__main__":
    run_test(test_portfolio_projects_crud)
