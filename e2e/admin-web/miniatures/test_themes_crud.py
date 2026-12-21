#!/usr/bin/env python3
"""
E2E test for the miniature themes list

Matches: MiniaturesThemes.vue (search, table, Add/Edit Theme modal, delete confirm)
         ImageCropperModal.vue (Crop Cover Image)
         ImageFile.vue (cover preview, Remove Image)
         Miniatures.vue (Themes tab)
"""

from playwright.sync_api import Locator

from e2e.common.checks import verify_absent, verify_contains, verify_text, verify_visible
from e2e.common.domain import create_listed, delete_listed, edit_listed, find_listed
from e2e.common.fixtures import THEMES, png_file, unique_suffix
from e2e.common.forms import attach_files, click_button, fill_input
from e2e.common.harness import launched_test, run_test
from e2e.common.page import image
from e2e.common.widgets import confirm_crop, list_cell

COVER_PREVIEW = "Cover image preview"


def upload_cover(dialog: Locator, name: str) -> None:
    """Crop and upload a cover; its preview shows in the form."""
    attach_files(dialog, "Cover Image", [png_file(name, 600, 300)])
    confirm_crop(dialog.page, "Crop Cover Image", "Upload Cover Image")
    verify_visible(image(dialog, COVER_PREVIEW))


def test_themes_crud():
    """Test the themes list: validation, create with a cover, cover swap, edit, reload, delete"""
    suffix = unique_suffix()
    name = f"E2E Theme {suffix}"
    renamed = f"E2E Theme Edited {suffix}"
    description = f"Theme description {suffix}"
    new_description = f"Theme description edited {suffix}"

    def fill_theme(dialog: Locator) -> None:
        fill_input(dialog, "Description", description)
        upload_cover(dialog, "cover.png")
        fill_input(dialog, "Display Order", "99")

    def edit_theme(dialog: Locator) -> None:
        verify_visible(image(dialog, COVER_PREVIEW))
        click_button(dialog, "Remove Image")
        verify_absent(image(dialog, COVER_PREVIEW))
        print("   [OK] Cover removed")
        upload_cover(dialog, "cover-new.png")
        print("   [OK] New cover uploaded")
        fill_input(dialog, "Description", new_description)

    with launched_test("THEMES E2E TEST", "admin-web", signed_in_as="admin") as s:
        page = s.page

        # Step 1: Refuse an empty form, then create the theme with its cover
        print("1. Creating a theme...")
        row = create_listed(page, s.base_url, THEMES, name, fill_theme, 1, s.on_cleanup)
        verify_contains(row, description)
        verify_text(list_cell(row, "displayOrder"), "99")
        print("   [OK] Description and order shown")

        # Step 2: The search finds the theme by its description too
        print("\n2. Searching by description...")
        find_listed(page, THEMES, description)
        print("   [OK] Found by description")

        # Step 3: Swap the cover and edit the theme; the change survives a reload
        print("\n3. Editing the theme...")
        row = edit_listed(page, THEMES, name, renamed, edit_theme, s.on_cleanup)
        verify_contains(row, new_description)
        print("   [OK] New description shown")

        # Step 4: Delete the theme
        print("\n4. Deleting the theme...")
        delete_listed(page, THEMES, renamed)


if __name__ == "__main__":
    run_test(test_themes_crud)
