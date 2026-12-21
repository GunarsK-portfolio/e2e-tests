#!/usr/bin/env python3
"""
E2E test for the miniature paints list

Matches: MiniaturesPaints.vue (search, table, Add/Edit Paint modal, delete confirm)
         Miniatures.vue (Paints tab)
"""

from playwright.sync_api import Locator

from e2e.common.checks import verify_contains, verify_visible
from e2e.common.domain import create_listed, delete_listed, edit_listed
from e2e.common.fixtures import PAINTS, unique_suffix
from e2e.common.forms import fill_input, select_option
from e2e.common.harness import launched_test, run_test
from e2e.common.page import image
from e2e.common.widgets import fill_color


def fill_paint(dialog: Locator) -> None:
    """Fill the Add Paint form's fields below the name."""
    fill_input(dialog, "Manufacturer", "E2E Paints")
    select_option(dialog, "Paint Type", "Layer")
    fill_color(dialog, "Color (Hex)", "#AA5500")


def edit_paint(dialog: Locator) -> None:
    """Change the type and the colour in the Edit Paint form."""
    select_option(dialog, "Paint Type", "Shade")
    fill_color(dialog, "Color (Hex)", "#0055AA")


def test_paints_crud():
    """Test the paints list: validation, create, colour, edit, reload, delete"""
    suffix = unique_suffix()
    name = f"E2E Paint {suffix}"
    renamed = f"E2E Paint Edited {suffix}"

    with launched_test("PAINTS E2E TEST", "admin-web", signed_in_as="admin") as s:
        page = s.page

        # Step 1: Refuse an empty form, then create the paint
        print("1. Creating a paint...")
        row = create_listed(page, s.base_url, PAINTS, name, fill_paint, 4, s.on_cleanup)

        # Step 2: The row shows the paint's maker, type and colour
        print("\n2. Verifying the row...")
        verify_contains(row, "E2E Paints")
        verify_contains(row, "Layer")
        verify_visible(image(row, "Color: #AA5500"))
        print("   [OK] Maker, type and colour swatch shown")

        # Step 3: Edit the paint; the change survives a reload
        print("\n3. Editing the paint...")
        row = edit_listed(page, PAINTS, name, renamed, edit_paint, s.on_cleanup)
        verify_contains(row, "Shade")
        verify_visible(image(row, "Color: #0055AA"))
        print("   [OK] New type and colour shown")

        # Step 4: Delete the paint
        print("\n4. Deleting the paint...")
        delete_listed(page, PAINTS, renamed)


if __name__ == "__main__":
    run_test(test_paints_crud)
