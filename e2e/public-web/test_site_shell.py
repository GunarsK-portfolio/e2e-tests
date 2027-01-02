#!/usr/bin/env python3
"""
E2E test for the public site's shell

Matches: App.vue (skip link)
         AppHeader.vue (theme button, phone menu)
         SiteLinks.vue (nav links, current page)
         AppDialog.vue (the Menu dialog: Close, Esc, focus return)
         useTheme.ts (the stored theme)
"""

from e2e.common.checks import (
    verify_absent,
    verify_attribute,
    verify_focused,
    verify_hidden,
    verify_in_viewport,
    verify_text,
    verify_url,
    verify_visible,
)
from e2e.common.fixtures import open_second_page
from e2e.common.forms import click_button
from e2e.common.harness import PHONE, launched_test, run_test
from e2e.common.page import (
    button,
    current_link,
    document_root,
    links,
    main_region,
    navigation,
    open_page,
    press_key,
    reload_page,
)
from e2e.common.widgets import confirm_dialog, wait_for_dialog

NAV = ["Resume", "Projects", "Miniatures", "Bosses", "Contact", "Play the dungeon"]
MENU_BUTTON = "Open navigation menu"


def test_site_shell():
    """Test the skip link, header nav, theme choice and the phone menu"""
    with launched_test("SITE SHELL E2E TEST", "public-web") as s:
        page = s.page

        # Step 1: The skip link is the first stop and moves focus to the content
        print("1. Using the skip link...")
        open_page(page, s.base_url, "/resume")
        press_key(page, "Tab")
        skip = button(page, "Skip to content")
        verify_focused(skip)
        verify_in_viewport(skip)
        press_key(page, "Enter")
        verify_focused(main_region(page))
        print("   [OK] Skip link shown on focus; focus moved to main")

        # Step 2: The header lists the pages and marks the open one
        print("\n2. Verifying the header links...")
        header = navigation(page, "Main")
        verify_text(links(header), NAV)
        verify_text(current_link(header), "Resume")
        click_button(header, "Projects")
        verify_url(page, f"{s.base_url}/projects")
        verify_text(current_link(header), "Projects")
        print("   [OK] Links in order; current page follows navigation")

        # Step 3: The theme choice survives a reload
        print("\n3. Switching the theme...")
        click_button(page, "Switch to dark theme")
        verify_attribute(document_root(page), "data-theme", "dark")
        reload_page(page)
        verify_visible(button(page, "Switch to light theme"))
        verify_attribute(document_root(page), "data-theme", "dark")
        print("   [OK] Dark theme kept after a reload")

        # Step 4: On a phone the menu opens by tap, closes, and navigates
        print("\n4. Using the phone menu by tap...")
        phone = open_second_page(page, **PHONE)
        open_page(phone, s.base_url, "/contact")
        verify_absent(navigation(phone, "Main"))
        click_button(phone, MENU_BUTTON)
        menu = wait_for_dialog(phone, title="Menu")
        verify_text(links(menu), NAV)
        verify_text(current_link(menu), "Contact")
        confirm_dialog(phone, "Close")
        click_button(phone, MENU_BUTTON)
        menu = wait_for_dialog(phone, title="Menu")
        click_button(menu, "Miniatures")
        verify_hidden(menu)
        verify_url(phone, f"{s.base_url}/miniatures")
        print("   [OK] Menu lists the pages, closes, and its link navigates")

        # Step 5: The menu works by keyboard; Esc hands focus back to its button
        print("\n5. Using the phone menu by keyboard...")
        opener = button(phone, MENU_BUTTON)
        press_key(opener, "Enter")
        menu = wait_for_dialog(phone, title="Menu")
        verify_text(current_link(menu), "Miniatures")
        press_key(phone, "Escape")
        verify_hidden(menu)
        verify_focused(opener)
        print("   [OK] Enter opens, Esc closes, focus returns")


if __name__ == "__main__":
    run_test(test_site_shell)
