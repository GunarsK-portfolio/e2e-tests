"""Retrying checks for E2E tests; a test calls these instead of writing expect()."""

import re
from collections.abc import Callable, Sequence

from playwright.sync_api import Locator, Page, expect

from e2e.common.page import Scope, button, heading, sidebar_items, wait_for_spinner_gone
from e2e.common.selectors import FIELD_ERROR

TextMatch = str | re.Pattern[str]
# One match per element, in order
TextMatches = TextMatch | Sequence[str] | Sequence[re.Pattern[str]]
UrlMatch = str | re.Pattern[str] | Callable[[str], bool]

# ========================================
# ELEMENT CHECKS
# ========================================


def verify_visible(locator: Locator) -> None:
    """Assert the element is visible."""
    expect(locator).to_be_visible()


def verify_hidden(locator: Locator) -> None:
    """Assert the element is hidden or gone."""
    expect(locator).to_be_hidden()


def verify_absent(locator: Locator) -> None:
    """Assert nothing matches."""
    expect(locator).to_have_count(0)


def verify_count(locator: Locator, count: int, at_least: bool = False) -> None:
    """Assert exactly count matches, or at least count visible ones."""
    if at_least:
        expect(locator.nth(count - 1)).to_be_visible()
    else:
        expect(locator).to_have_count(count)


def verify_text(locator: Locator, text: TextMatches) -> None:
    """Assert the element's whole text (a list checks each match in order)."""
    expect(locator).to_have_text(text)


def verify_contains(locator: Locator, text: TextMatches) -> None:
    """Assert the element's text contains text (a list checks each match in order)."""
    expect(locator).to_contain_text(text)


def verify_value(locator: Locator, value: TextMatch) -> None:
    """Assert an input or textarea holds value."""
    expect(locator).to_have_value(value)


def verify_attribute(locator: Locator, name: str, value: TextMatch) -> None:
    """Assert an attribute's value."""
    expect(locator).to_have_attribute(name, value)


def verify_in_viewport(locator: Locator) -> None:
    """Assert the element is in the viewport."""
    expect(locator).to_be_in_viewport()


def verify_editable(locator: Locator, editable: bool = True) -> None:
    """Assert the input is (or is not) editable."""
    if editable:
        expect(locator).to_be_editable()
    else:
        expect(locator).not_to_be_editable()


def verify_enabled(locator: Locator) -> None:
    """Assert the control is enabled."""
    expect(locator).to_be_enabled()


def verify_checked(locator: Locator) -> None:
    """Assert the checkbox or radio is checked."""
    expect(locator).to_be_checked()


def verify_focused(locator: Locator) -> None:
    """Assert the element holds the keyboard focus."""
    expect(locator).to_be_focused()


def verify_field_errors(scope: Scope, count: int) -> None:
    """Assert exactly count fields under scope show a visible validation error."""
    error_fields = scope.locator(FIELD_ERROR)
    expect(error_fields).to_have_count(count)
    for i in range(count):
        expect(error_fields.nth(i)).to_be_visible()


# ========================================
# PAGE CHECKS
# ========================================


def verify_text_visible(scope: Scope, text: str) -> None:
    """Assert this exact text is visible."""
    expect(scope.get_by_text(text, exact=True).first).to_be_visible()


def verify_url(page: Page, url: UrlMatch) -> None:
    """Wait until the page sits at url (exact URL, glob, regex or predicate) and settles."""
    if isinstance(url, str) and "*" not in url:
        expect(page).to_have_url(url)
    else:
        page.wait_for_url(url)
    wait_for_spinner_gone(page)


def verify_not_found(page: Page) -> None:
    """Assert the public site's 404 page shows."""
    expect(heading(page, 1, "Page not found")).to_be_visible()


def verify_request_count(asked: list[str], count: int) -> None:
    """Assert a routed URL was asked exactly count times; check after the page shows the answer."""
    if len(asked) != count:
        raise AssertionError(f"Expected {count} requests, got {len(asked)}: {asked}")


# ========================================
# ROLE ACCESS CHECKS
# ========================================


def verify_button_shown(scope: Scope, label: str, shown: bool) -> None:
    """Assert the button shows, or none exists; on settled screens: a busy n-button has no name."""
    if shown:
        expect(button(scope, label).first).to_be_visible()
    else:
        expect(button(scope, label)).to_have_count(0)


def verify_row_actions(row: Locator, noun: str, editable: bool) -> None:
    """Assert a list row offers Edit and Delete of its noun to an editor, else View alone."""
    verify_button_shown(row, f"View {noun}", not editable)
    verify_button_shown(row, f"Edit {noun}", editable)
    verify_button_shown(row, f"Delete {noun}", editable)


def verify_sidebar_items(page: Page, labels: list[str]) -> None:
    """Assert admin's sidebar holds exactly these items, top to bottom."""
    expect(sidebar_items(page)).to_have_text(labels)
