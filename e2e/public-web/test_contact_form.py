#!/usr/bin/env python3
"""
E2E test for the contact form

Matches: Contact.vue (Name, Email, Subject, Message, Send)
         AppField.vue (errors), useForm.ts (focus on the first invalid field)
         AppToasts.vue (the sent confirmation)
"""

from e2e.common.checks import (
    verify_attribute,
    verify_contains,
    verify_count,
    verify_field_errors,
    verify_focused,
    verify_value,
)
from e2e.common.domain import CONTACT
from e2e.common.fixtures import unique_suffix
from e2e.common.forms import field_input, fill_input, submit_form
from e2e.common.harness import launched_test, run_test
from e2e.common.page import open_page
from e2e.common.widgets import toasts

# messaging-api's subject limit, which the form mirrors
SUBJECT_MAX = 500


def test_contact_form():
    """Test the contact form: empty form, a too-long subject, one message sent"""
    subject = f"E2E Contact {unique_suffix()}"

    with launched_test("CONTACT FORM E2E TEST", "public-web") as s:
        page = s.page

        # Step 1: An empty form flags every field and focuses the first
        print("1. Sending an empty form...")
        open_page(page, s.base_url, "/contact")
        submit_form(page)
        verify_field_errors(page, 4)
        verify_focused(field_input(page, "Name"))
        print("   [OK] 4 fields flagged; focus on Name")

        # Step 2: A subject over the limit is the only field flagged
        print("\n2. Sending a too-long subject...")
        fill_input(page, "Name", CONTACT["name"])
        fill_input(page, "Email", CONTACT["email"])
        fill_input(page, "Subject", "x" * (SUBJECT_MAX + 1))
        fill_input(page, "Message", CONTACT["message"])
        submit_form(page)
        verify_field_errors(page, 1)
        verify_attribute(field_input(page, "Subject"), "aria-invalid", "true")
        verify_focused(field_input(page, "Subject"))
        print("   [OK] Subject flagged alone")

        # Step 3: A valid message is sent, confirmed, and the form cleared
        print("\n3. Sending the message...")
        fill_input(page, "Subject", subject)
        submit_form(page)
        verify_count(toasts(page), 1)
        verify_contains(toasts(page), "Message sent.")
        verify_value(field_input(page, "Subject"), "")
        print(f"   [OK] '{subject}' sent; form cleared")


if __name__ == "__main__":
    run_test(test_contact_form)
