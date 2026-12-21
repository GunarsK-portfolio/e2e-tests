"""Domain helpers for E2E tests: API calls, the admin list path, and the rows a test sets up."""

import re
from collections.abc import Callable
from dataclasses import dataclass

from playwright.sync_api import APIResponse, Locator, Page

from e2e.common.checks import (
    verify_absent,
    verify_button_shown,
    verify_count,
    verify_editable,
    verify_field_errors,
    verify_row_actions,
    verify_value,
)
from e2e.common.config import get_config
from e2e.common.forms import click_button, field_input, fill_input
from e2e.common.page import click_tab, open_page, reload_page
from e2e.common.selectors import FILE_INPUT
from e2e.common.widgets import card, confirm_dialog, find_row, list_row, wait_for_dialog

# The session's on_cleanup: registers a teardown callback
OnCleanup = Callable[[Callable[[], None]], None]

# Each API's base URL setting, and the site whose Origin its requests carry
APIS = {
    "admin": ("admin_api_url", "admin_web_url"),
    "auth": ("auth_url", "admin_web_url"),
    "messaging": ("messaging_api_url", "admin_web_url"),
    "message": ("message_api_url", "public_web_url"),
}

# ========================================
# API HELPERS
# ========================================


def api_request(
    page: Page, method: str, path: str, data: dict | None = None, api: str = "admin"
) -> APIResponse:
    """Call an API as the page's session, with the Origin auth-service's CSRF check requires."""
    config = get_config()
    url_key, origin_key = APIS[api]
    return page.context.request.fetch(
        f"{config[url_key]}{path}",
        method=method,
        data=data,
        headers={"Origin": config[origin_key]},
    )


def api_ok(
    page: Page, method: str, path: str, data: dict | None = None, api: str = "admin"
) -> APIResponse:
    """Call an API as api_request does; raise with the answer when the API refuses."""
    response = api_request(page, method, path, data, api)
    if not response.ok:
        raise AssertionError(f"{method} {path} failed: {response.status} {response.text()}")
    return response


def delete_row(page: Page, path: str, api: str = "admin") -> None:
    """Delete a row through its API."""
    api_ok(page, "DELETE", path, api=api)
    print(f"   [CLEANUP] Deleted {path}")


# ========================================
# ADMIN LIST PATH
# ========================================


@dataclass(frozen=True)
class ListScreen:
    """One admin list: its page, its API and its controls' names; noun names a row's actions."""

    path: str
    api_path: str
    add_button: str
    add_title: str
    edit_title: str
    delete_title: str
    noun: str
    search: str
    name_label: str
    tab: str | None = None
    name_key: str = "name"
    api: str = "admin"


def open_list(page: Page, base_url: str, screen: ListScreen) -> None:
    """Open the list's page, on its tab when it sits in one."""
    open_page(page, base_url, screen.path)
    if screen.tab:
        click_tab(page, screen.tab)


def reload_list(page: Page, screen: ListScreen) -> None:
    """Reload the open list's page, back on its tab when it sits in one."""
    reload_page(page)
    if screen.tab:
        click_tab(page, screen.tab)


def find_listed(page: Page, screen: ListScreen, name: str) -> Locator:
    """Search the open list for a row by its name; returns the row once it shows."""
    return find_row(page, screen.search, name)


def listed_ids(page: Page, screen: ListScreen, name: str) -> list[int]:
    """The ids of the list's rows carrying this name, read through the API."""
    rows = api_ok(page, "GET", screen.api_path, api=screen.api).json()
    return [row["id"] for row in rows if row[screen.name_key] == name]


def drop_listed(page: Page, screen: ListScreen, name: str) -> None:
    """Delete through the API every row of the list carrying this name; none is fine."""
    for row_id in listed_ids(page, screen, name):
        delete_row(page, f"{screen.api_path}/{row_id}", screen.api)


def create_row(page: Page, screen: ListScreen, body: dict, on_cleanup: OnCleanup) -> int:
    """Create a list's row through its API, registering its teardown. Returns its id."""
    row_id: int = api_ok(page, "POST", screen.api_path, body, screen.api).json()["id"]
    on_cleanup(lambda: delete_row(page, f"{screen.api_path}/{row_id}", screen.api))
    print(f"   [FIXTURE] {screen.noun} '{body[screen.name_key]}' created (id={row_id})")
    return row_id


def open_add_dialog(page: Page, screen: ListScreen) -> Locator:
    """Open the open list's add dialog; returns it."""
    click_button(page, screen.add_button)
    return wait_for_dialog(page, title=screen.add_title)


def type_new_name(
    page: Page, dialog: Locator, screen: ListScreen, name: str, on_cleanup: OnCleanup
) -> None:
    """Type a row's new name into its dialog, registering the teardown of that name first."""
    on_cleanup(lambda: drop_listed(page, screen, name))
    fill_input(dialog, screen.name_label, name)


def create_listed(
    page: Page,
    base_url: str,
    screen: ListScreen,
    name: str,
    fill: Callable[[Locator], None],
    required: int,
    on_cleanup: OnCleanup,
) -> Locator:
    """List path, leg one: refuse an empty form (required flags), create, find; returns the row."""
    open_list(page, base_url, screen)
    dialog = open_add_dialog(page, screen)
    click_button(dialog, "Create")
    verify_field_errors(dialog, required)
    print(f"   [OK] Empty form refused: {required} fields flagged")

    type_new_name(page, dialog, screen, name, on_cleanup)
    fill(dialog)
    confirm_dialog(page, "Create")
    row = find_listed(page, screen, name)
    print(f"   [OK] '{name}' created and found")
    return row


def edit_listed(
    page: Page,
    screen: ListScreen,
    name: str,
    new_name: str,
    edit: Callable[[Locator], None],
    on_cleanup: OnCleanup,
) -> Locator:
    """List path, leg two: rename, edit (every other field), reload, find; returns the row."""
    click_button(find_listed(page, screen, name), f"Edit {screen.noun}")
    dialog = wait_for_dialog(page, title=screen.edit_title)
    verify_value(field_input(dialog, screen.name_label), name)
    type_new_name(page, dialog, screen, new_name, on_cleanup)
    edit(dialog)
    confirm_dialog(page, "Update")
    print(f"   [OK] Renamed to '{new_name}'")

    reload_list(page, screen)
    row = find_listed(page, screen, new_name)
    print("   [OK] Found again after a reload")
    return row


def delete_listed(page: Page, screen: ListScreen, name: str) -> None:
    """List path, last leg: delete through the confirm dialog, then gone from the list."""
    click_button(find_listed(page, screen, name), f"Delete {screen.noun}")
    wait_for_dialog(page, title=screen.delete_title)
    confirm_dialog(page, "Delete")
    verify_absent(list_row(page, name))
    print(f"   [OK] '{name}' deleted and gone from the list")


# ========================================
# ROLE ACCESS
# ========================================


def verify_list_access(
    page: Page, base_url: str, screen: ListScreen, name: str, editable: bool
) -> None:
    """Open the list at a row; an editor sees Add, Edit and Delete, a reader View alone."""
    open_list(page, base_url, screen)
    row = find_listed(page, screen, name)
    verify_button_shown(page, screen.add_button, editable)
    verify_row_actions(row, screen.noun, editable)
    print(f"   [OK] {screen.path} {screen.noun} list: {'editable' if editable else 'read-only'}")


def verify_profile_access(page: Page, base_url: str, editable: bool) -> None:
    """Open the profile; an editor can type, save and upload, a reader only reads."""
    open_page(page, base_url, "/profile")
    name = field_input(page, "Full Name")
    verify_value(name, re.compile(r"\S"))
    verify_editable(name, editable)
    verify_button_shown(page, "Save Changes", editable)
    verify_count(card(page, "Avatar").locator(FILE_INPUT), 1 if editable else 0)
    print(f"   [OK] Profile: {'editable' if editable else 'read-only'}")


def verify_api_refused(
    page: Page, method: str, path: str, data: dict | None = None, api: str = "admin"
) -> None:
    """Assert the API answers 403 Forbidden to this call from the page's session."""
    response = api_request(page, method, path, data, api)
    if response.status != 403:
        raise AssertionError(f"{method} {path}: expected 403, got {response.status}")
    print(f"   [OK] {method} {path} refused")


# ========================================
# PROFILE HELPERS
# ========================================

# Starts every value a test types into shared data, so a killed run's leftovers show
E2E_MARKER = "E2E"
# A value the profile test typed: the marker, a field label and a hex suffix
TYPED_BY_TEST = re.compile(rf"^{E2E_MARKER} .+ [0-9a-f]{{8}}$")


def restore_profile(page: Page, profile: dict) -> None:
    """Write a profile read earlier back through the API."""
    api_ok(page, "PUT", "/portfolio/profile", profile)
    print("   [CLEANUP] Profile restored")


def read_profile(page: Page, on_cleanup: OnCleanup) -> dict:
    """Read the profile and register its restore; a killed run's typed values fail it."""
    profile: dict = api_ok(page, "GET", "/portfolio/profile").json()
    for key, value in profile.items():
        if isinstance(value, str) and TYPED_BY_TEST.match(value):
            raise AssertionError(f"Profile field '{key}' holds a killed run's value: {value!r}")
    on_cleanup(lambda: restore_profile(page, profile))
    return profile


# ========================================
# MESSAGE HELPERS
# ========================================

# The contact message a test sends: its sender and its text
CONTACT = {"name": "E2E Sender", "email": "e2e@example.com", "message": "Sent by an E2E test."}


def send_contact_message(page: Page, subject: str) -> None:
    """Send a contact message through the public site's API; no route deletes one."""
    api_ok(page, "POST", "/contact", {**CONTACT, "subject": subject}, api="message")
    print(f"   [FIXTURE] Message '{subject}' sent")
