#!/usr/bin/env python3
"""
E2E test for admin navigation from the dashboard and the sidebar

Matches: Dashboard.vue (a card per screen, each with its button)
         AppSidebar.vue (n-menu items)
         router/index.js (/ redirects to /dashboard)
"""

from e2e.common.checks import verify_url
from e2e.common.fixtures import ADMIN_SCREENS, DASHBOARD_ITEM
from e2e.common.harness import launched_test, run_test
from e2e.common.page import open_page, open_sidebar_item
from e2e.common.widgets import open_dashboard_card


def test_dashboard_navigation():
    """Test each dashboard card and each sidebar item leads to its screen"""
    with launched_test("DASHBOARD NAVIGATION E2E TEST", "admin-web", signed_in_as="admin") as s:
        page = s.page
        dashboard_url = f"{s.base_url}/dashboard"

        # Step 1: The site root redirects to the dashboard
        print("1. Opening the site root...")
        open_page(page, s.base_url, "/")
        verify_url(page, dashboard_url)
        print("   [OK] / redirects to /dashboard")

        # Step 2: Each card opens its screen; the sidebar's Dashboard item comes back
        print("\n2. Following each dashboard card...")
        for screen in ADMIN_SCREENS:
            open_dashboard_card(page, screen.card)
            verify_url(page, f"{s.base_url}{screen.path}")
            open_sidebar_item(page, DASHBOARD_ITEM)
            verify_url(page, dashboard_url)
            print(f"   [OK] {screen.card} card -> {screen.path} -> back")

        # Step 3: Each sidebar item opens its screen
        print("\n3. Following each sidebar item...")
        for screen in ADMIN_SCREENS:
            open_sidebar_item(page, screen.sidebar)
            verify_url(page, f"{s.base_url}{screen.path}")
            print(f"   [OK] {screen.sidebar} -> {screen.path}")


if __name__ == "__main__":
    run_test(test_dashboard_navigation)
