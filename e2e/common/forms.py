"""Form control helpers for E2E tests: inputs, selects, uploads, buttons, switches, choices."""

import re

from playwright.sync_api import FilePayload, Locator

from e2e.common.checks import verify_absent, verify_contains, verify_count, verify_value
from e2e.common.page import (
    Scope,
    button,
    exact_text,
    press,
    wait_for_spinner_gone,
    wait_visible,
)
from e2e.common.selectors import (
    FIELD_BY_LABEL,
    FIELD_NATIVE,
    FILE_INPUT,
    INPUT_BY_ARIA,
    RICH_TEXT,
    SELECT_FILTER,
    SELECT_MENU,
    SELECT_OPTION,
    SELECT_TAG,
    SELECT_TRIGGER,
    SUBMIT_BUTTON,
)

# ========================================
# INPUT HELPERS
# ========================================


def field(scope: Scope, label: str) -> Locator:
    """The form field (n-form-item or AppField) carrying this exact label."""
    return scope.locator(FIELD_BY_LABEL.format(label=label)).first


def field_input(scope: Scope, label: str) -> Locator:
    """The native input or textarea of the form field carrying this label."""
    return field(scope, label).locator(FIELD_NATIVE).first


def aria_input(scope: Scope, aria_label: str) -> Locator:
    """The input or textarea carrying this aria-label."""
    return scope.locator(INPUT_BY_ARIA.format(aria=aria_label)).first


def _fill(input_el: Locator, value: str, name: str) -> None:
    """Wait for an input, fill it and wait for the value to land."""
    wait_visible(input_el, f"Input '{name}'").click()
    input_el.fill(value)
    verify_value(input_el, value)


def fill_input(scope: Scope, label: str, value: str) -> None:
    """Fill an input or textarea by its label text. Pass a Locator to scope."""
    _fill(field_input(scope, label), value, label)


def fill_input_by_aria(scope: Scope, aria_label: str, value: str) -> None:
    """Fill an input or textarea by its aria-label attribute."""
    _fill(aria_input(scope, aria_label), value, aria_label)


def rich_text(scope: Scope, label: str) -> Locator:
    """The MarkdownEditor surface of the form field carrying this label."""
    return field(scope, label).locator(RICH_TEXT).first


def fill_rich_text(scope: Scope, label: str, paragraphs: list[str]) -> None:
    """Replace the text of the MarkdownEditor carrying this label, one Enter apart."""
    editor = wait_visible(rich_text(scope, label), f"Editor '{label}'")
    editor.click()
    editor.press("ControlOrMeta+a")
    editor.press_sequentially("\n".join(paragraphs))
    verify_contains(editor, paragraphs[-1])


def upload_files(scope: Locator, files: list[FilePayload]) -> None:
    """Hand files to the one upload picker under a scope."""
    scope.locator(FILE_INPUT).set_input_files(files)


def attach_files(scope: Scope, label: str, files: list[FilePayload]) -> None:
    """Hand files to the picker of the upload field carrying this label."""
    upload_files(field(scope, label), files)


# ========================================
# SELECT HELPERS
# ========================================


def _open_select(select: Locator) -> Locator:
    """Open an n-select; returns its option menu once it shows."""
    select.locator(SELECT_TRIGGER).first.click()
    menu = select.page.locator(SELECT_MENU)
    wait_visible(menu.first, "Select menu")
    return menu


def select_option(scope: Scope, label: str, option: str) -> None:
    """Open the n-select of the field carrying this label; pick the option with this exact text."""
    menu = _open_select(field(scope, label))
    menu.locator(SELECT_OPTION).filter(has_text=exact_text(option)).first.click()
    verify_absent(menu)


def add_option(scope: Scope, label: str, option: str) -> None:
    """Add the option holding this text to the filterable multiple n-select carrying this label."""
    select = field(scope, label)
    menu = _open_select(select)
    search = select.locator(SELECT_FILTER).first
    search.fill(option)
    menu.locator(SELECT_OPTION).filter(has_text=option).first.click()
    search.press("Escape")
    verify_absent(menu)
    verify_count(select.locator(SELECT_TAG).filter(has_text=option), 1)


# ========================================
# BUTTON HELPERS
# ========================================


def submit_form(scope: Scope) -> None:
    """Click the form submit button (button[type=submit])"""
    submit = scope.locator(SUBMIT_BUTTON).first
    submit.click()
    wait_for_spinner_gone(submit.page)


def click_button(scope: Scope, label: str) -> None:
    """Press a button or link by its exact accessible name: a tap on a phone, else a click."""
    press(button(scope, label).first)


# ========================================
# SWITCH, CHECKBOX AND CHOICE HELPERS
# ========================================


def click_switch(scope: Scope, label: str) -> None:
    """Click the n-switch of the field carrying this label; the switch itself carries no name."""
    toggle = wait_visible(field(scope, label).get_by_role("switch"), f"Switch '{label}'")
    toggle.click()
    wait_for_spinner_gone(toggle.page)


def tick_checkbox(scope: Scope, label: str) -> None:
    """Check the checkbox carrying this exact name; returns once it reads checked."""
    box = scope.get_by_role("checkbox", name=label, exact=True).first
    wait_visible(box, f"Checkbox '{label}'").check()


def choice(scope: Scope, name: str) -> Locator:
    """The radio of the ChoiceGroup option titled name; its line about it follows in the label."""
    return scope.get_by_role("radio", name=re.compile(rf"^{re.escape(name)}\b"))
