#!/usr/bin/env python3
"""
E2E test for the miniature projects list and a miniature's public page

Matches: MiniaturesProjects.vue (search, table, Add/Edit Project modal, Project Images,
         delete confirm)
         Miniatures.vue (Projects tab)
         public-web MiniatureProject.vue, PhotoGallery.vue, AppTooltip.vue
"""

from playwright.sync_api import Locator

from e2e.common.checks import (
    verify_attribute,
    verify_contains,
    verify_count,
    verify_text,
    verify_text_visible,
)
from e2e.common.domain import create_listed, create_row, delete_listed, edit_listed, listed_ids
from e2e.common.fixtures import (
    MINIATURES,
    PAINTS,
    THEMES,
    open_second_page,
    png_file,
    unique_suffix,
)
from e2e.common.forms import add_option, fill_input, select_option, upload_files
from e2e.common.harness import app_url, launched_test, run_test
from e2e.common.page import button, heading, image, open_page, press, tab_to
from e2e.common.widgets import (
    confirm_dialog,
    enlarge_photo,
    expand_section,
    fact,
    fill_date,
    photo_thumbs,
)

# A seeded technique (database/migrations/R__seed_techniques.sql)
TECHNIQUE = "Wet Blending"
# The miniature's paint, less its name; its swatch is named '<name>, <manufacturer>'
PAINT = {"manufacturer": "E2E", "paintType": "Base", "colorHex": "#336699"}


def test_projects_crud():
    """Test the miniatures list: validation, create, photos, edit, reload, public page, delete"""
    suffix = unique_suffix()
    name = f"E2E Miniature {suffix}"
    renamed = f"E2E Miniature Edited {suffix}"
    theme = f"E2E Miniature Theme {suffix}"
    paint = f"E2E Swatch {suffix}"

    def fill_miniature(dialog: Locator) -> None:
        select_option(dialog, "Theme", theme)
        fill_input(dialog, "Description", "An E2E miniature.")
        details = expand_section(dialog, "Project Details")
        fill_input(details, "Scale", "28mm")
        select_option(details, "Difficulty", "Advanced")
        fill_input(details, "Time Spent (hours)", "12.5")
        used = expand_section(dialog, "Techniques & Paints")
        add_option(used, "Painting Techniques", TECHNIQUE)
        add_option(used, "Paints Used", paint)
        fill_date(expand_section(dialog, "Metadata"), "Completed Date", "2024-03-20")

    def edit_miniature(dialog: Locator) -> None:
        fill_input(expand_section(dialog, "Project Details"), "Scale", "32mm")
        photos = expand_section(dialog, "Project Images")
        for count in (1, 2):
            upload_files(photos, [png_file(f"photo-{count}.png")])
            verify_count(image(photos, f"{renamed} project image"), count)
        print("   [OK] Two photos added")

    with launched_test("MINIATURE PROJECTS E2E TEST", "admin-web", signed_in_as="admin") as s:
        page = s.page

        # Step 1: Its theme and paint come first, so their cleanups run after its own
        print("1. Creating its theme and paint...")
        create_row(page, THEMES, {"name": theme}, s.on_cleanup)
        create_row(page, PAINTS, {**PAINT, "name": paint}, s.on_cleanup)

        # Step 2: Refuse an empty form, then create the miniature
        print("\n2. Creating a miniature...")
        row = create_listed(page, s.base_url, MINIATURES, name, fill_miniature, 1, s.on_cleanup)
        verify_contains(row, theme)
        verify_contains(row, "28mm")
        verify_contains(row, "Advanced")
        print("   [OK] Theme, scale and difficulty shown")

        # Step 3: Add photos and edit the miniature; the change survives a reload
        print("\n3. Editing the miniature...")
        row = edit_listed(page, MINIATURES, name, renamed, edit_miniature, s.on_cleanup)
        verify_contains(row, "32mm")
        print("   [OK] New scale shown")

        # Step 4: Its public page shows the gallery, facts, technique and paint
        print("\n4. Opening its public page...")
        public = open_second_page(page)
        (miniature_id,) = listed_ids(page, MINIATURES, renamed)
        open_page(public, app_url("public-web"), f"/miniatures/projects/{miniature_id}")
        verify_text(heading(public, 1), renamed)
        verify_text(fact(public, "Scale"), "32mm")
        verify_text(fact(public, "Time spent"), "12.5 hours")
        verify_text_visible(public, TECHNIQUE)
        print("   [OK] Name, facts and technique shown")

        verify_count(photo_thumbs(public), 2)
        first, second = (button(public, f"{renamed} {number}") for number in (1, 2))
        verify_attribute(first, "aria-pressed", "true")
        press(second)
        verify_attribute(second, "aria-pressed", "true")
        verify_attribute(first, "aria-pressed", "false")
        enlarge_photo(public, renamed)
        confirm_dialog(public, "Close")
        print("   [OK] Thumbnail picks the photo, the photo enlarges")

        swatch = f"{paint}, {PAINT['manufacturer']}"
        tab_to(button(public, swatch), f"Swatch '{swatch}'")
        verify_text_visible(public, swatch)
        print("   [OK] Paint swatch reached by keyboard, its tooltip names it")

        # Step 5: Delete the miniature
        print("\n5. Deleting the miniature...")
        delete_listed(page, MINIATURES, renamed)


if __name__ == "__main__":
    run_test(test_projects_crud)
