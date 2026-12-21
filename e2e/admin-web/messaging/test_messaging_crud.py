#!/usr/bin/env python3
"""
E2E test for the admin's view of contact messages

Matches: MessagingMessages.vue (search, table, View message, Message Details modal)
         Messaging.vue (Messages tab)
"""

from e2e.common.checks import verify_contains
from e2e.common.domain import CONTACT, send_contact_message
from e2e.common.fixtures import unique_suffix
from e2e.common.forms import click_button
from e2e.common.harness import launched_test, run_test
from e2e.common.page import click_tab, open_page
from e2e.common.widgets import confirm_dialog, find_row, wait_for_dialog

# The sender send_contact_message writes, as the list and the modal show it
SENDER = f"{CONTACT['name']} <{CONTACT['email']}>"


def test_messaging_crud():
    """Test a sent message is found by its subject and opens in its details modal"""
    subject = f"E2E Message {unique_suffix()}"

    with launched_test("MESSAGING E2E TEST", "admin-web", signed_in_as="admin") as s:
        page = s.page

        # Step 1: Send a message through the public contact API
        print("1. Sending a contact message...")
        send_contact_message(page, subject)

        # Step 2: Find it in the Messages tab by its subject
        print("\n2. Searching the Messages tab...")
        open_page(page, s.base_url, "/messaging")
        click_tab(page, "Messages")
        row = find_row(page, "Search messages", subject)
        verify_contains(row, SENDER)
        print("   [OK] Found with its sender")

        # Step 3: Its details modal shows the subject, sender and content; Close shuts it
        print("\n3. Viewing the message...")
        click_button(row, "View message")
        details = wait_for_dialog(page, title="Message Details")
        for shown in (subject, SENDER, CONTACT["message"]):
            verify_contains(details, shown)
        confirm_dialog(page, "Close")
        print("   [OK] Details shown, then closed")


if __name__ == "__main__":
    run_test(test_messaging_crud)
