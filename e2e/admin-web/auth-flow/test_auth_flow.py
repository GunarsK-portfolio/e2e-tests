#!/usr/bin/env python3
"""
E2E test for admin sign-in and sign-out

Matches: Login.vue (Username, Password, Login, n-alert on a refused sign-in)
         stores/auth.js (login lands on /dashboard, logout on /login)
         router/index.js (a signed-out visit redirects to /login)
         AppSidebar.vue (username, Logout)
"""

from e2e.common.checks import verify_text_visible, verify_url
from e2e.common.domain import api_ok
from e2e.common.fixtures import (
    credentials,
    login_user,
    open_second_page,
    submit_login,
    unique_suffix,
)
from e2e.common.forms import click_button
from e2e.common.harness import launched_test, run_test
from e2e.common.page import expand_sidebar, open_page


def test_auth_flow():
    """Test the signed-out redirect, a refused and an accepted sign-in, and logout"""
    username, password = credentials("admin")

    with launched_test("AUTH FLOW E2E TEST", "admin-web") as s:
        page = s.page
        login_url = f"{s.base_url}/login"
        dashboard_url = f"{s.base_url}/dashboard"

        # Step 1: A signed-out visit lands on the login form
        print("1. Opening the dashboard signed out...")
        open_page(page, s.base_url, "/dashboard")
        verify_url(page, login_url)
        print("   [OK] Redirected to /login")

        # Step 2: A wrong password is refused with its error
        print("\n2. Signing in with a wrong password...")
        submit_login(page, username, f"E2E wrong {unique_suffix()}")
        verify_text_visible(page, "Invalid username or password")
        verify_url(page, login_url)
        print("   [OK] Refused, still on /login")

        # Step 3: The right password lands on the dashboard, signed in as the account
        print("\n3. Signing in...")
        login_user(page, username, password)
        verify_url(page, dashboard_url)
        expand_sidebar(page)
        verify_text_visible(page, username)
        print(f"   [OK] On /dashboard as {username}")

        # Step 4: A second session of the same account
        print("\n4. Opening a second session...")
        second = open_second_page(page, signed_in_as="admin")

        # Step 5: Logout ends on the login form and signs this browser out
        print("\n5. Logging out...")
        click_button(page, "Logout")
        verify_url(page, login_url)
        open_page(page, s.base_url, "/dashboard")
        verify_url(page, login_url)
        print("   [OK] Logged out; the dashboard redirects to /login")

        # Step 6: The other session still refreshes its token
        print("\n6. Checking the second session...")
        api_ok(second, "POST", "/refresh", api="auth")
        open_page(second, s.base_url, "/dashboard")
        verify_url(second, dashboard_url)
        print("   [OK] Logout ended only its own session")


if __name__ == "__main__":
    run_test(test_auth_flow)
