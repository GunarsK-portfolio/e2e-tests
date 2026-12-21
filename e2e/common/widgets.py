"""Component helpers for E2E tests: dialogs, pickers, the cropper, rows, sections, cards."""

from playwright.sync_api import Locator, Page, expect

from e2e.common.checks import (
    verify_absent,
    verify_hidden,
    verify_text,
    verify_value,
    verify_visible,
)
from e2e.common.forms import click_button, field, field_input, fill_input_by_aria
from e2e.common.page import (
    Scope,
    button,
    heading,
    press,
    press_key,
    wait_for_spinner_gone,
    wait_visible,
    with_class,
)
from e2e.common.selectors import (
    CARD_BY_TITLE,
    CARD_TITLE,
    COLOR_HEX_INPUT,
    COLOR_PANEL,
    COLOR_TRIGGER,
    COLOR_VALUE,
    DATE_PANEL,
    DIALOG,
    DIALOG_BY_TITLE,
    FACT_BY_LABEL,
    LOAD_FAILURE,
    PHOTO_MAIN,
    PHOTO_THUMB,
    SECTION_BY_TITLE,
    SECTION_HEADER,
    SECTION_OPEN_CLASS,
    TABLE_CELL_BY_KEY,
    TABLE_ROW_BY_TEXT,
    TOAST,
)

# ========================================
# DIALOG HELPERS
# ========================================


def wait_for_dialog(page: Page, title: str) -> Locator:
    """Wait for the dialog carrying this exact title to be visible and return it."""
    return wait_visible(
        page.locator(DIALOG_BY_TITLE.format(title=title)).first, f"Dialog '{title}'"
    )


def topmost_dialog(page: Page) -> Locator:
    """The most recently opened dialog."""
    return page.locator(DIALOG).last


def confirm_dialog(page: Page, button_label: str) -> None:
    """Press a button of the topmost dialog (Close or a confirm); wait for every dialog to close."""
    click_button(topmost_dialog(page), button_label)
    verify_absent(page.locator(DIALOG))
    wait_for_spinner_gone(page)


# ========================================
# PICKER HELPERS
# ========================================


def fill_date(scope: Scope, label: str, value: str) -> None:
    """Type a date into the n-date-picker carrying this label, then shut the calendar it opens."""
    date_input = wait_visible(field_input(scope, label), f"Date '{label}'")
    date_input.fill(value)
    verify_value(date_input, value)
    press_key(date_input, "Escape")
    verify_absent(date_input.page.locator(DATE_PANEL))


def fill_color(scope: Scope, label: str, hex_color: str) -> None:
    """Set the n-color-picker of the field carrying this label to a hex colour."""
    picker = field(scope, label)
    picker.locator(COLOR_TRIGGER).first.click()
    panel = picker.page.locator(COLOR_PANEL)
    panel.locator(COLOR_HEX_INPUT).first.fill(hex_color)
    click_button(panel, "Confirm")
    verify_absent(panel)
    expect(picker.locator(COLOR_VALUE).first).to_have_text(hex_color, ignore_case=True)


def confirm_crop(page: Page, title: str, button_label: str) -> None:
    """Confirm the ImageCropperModal carrying this title; it closes once its image is uploaded."""
    cropper = wait_for_dialog(page, title=title)
    click_button(cropper, button_label)
    verify_hidden(cropper)
    wait_for_spinner_gone(page)


# ========================================
# TABLE ROW & SECTION HELPERS
# ========================================


def list_row(scope: Scope, text: str) -> Locator:
    """The n-data-table row holding this text; a row past the first page needs a search first."""
    return scope.locator(TABLE_ROW_BY_TEXT.format(text=text))


def list_cell(row: Locator, key: str) -> Locator:
    """A row's n-data-table cell by its column key."""
    return row.locator(TABLE_CELL_BY_KEY.format(key=key))


def find_row(scope: Scope, search: str, text: str) -> Locator:
    """Type text into the list's search box (by aria-label); returns its row once it shows."""
    fill_input_by_aria(scope, search, text)
    return wait_visible(list_row(scope, text), f"Row '{text}'")


def section(scope: Scope, title: str) -> Locator:
    """The n-collapse-item under this title. Pass a Locator to scope."""
    return scope.locator(SECTION_BY_TITLE.format(title=title)).first


def expand_section(scope: Scope, title: str) -> Locator:
    """Open the n-collapse-item under this title unless it is open; returns it."""
    item = wait_visible(section(scope, title), f"Section '{title}'")
    if SECTION_OPEN_CLASS not in (item.get_attribute("class") or "").split():
        item.locator(SECTION_HEADER).first.click()
    expect(item).to_have_class(with_class(SECTION_OPEN_CLASS))
    return item


# ========================================
# CARD HELPERS
# ========================================

# Dashboard.vue's card button for an editor and for a reader; the Profile card names its own
DASHBOARD_BUTTONS = {"Profile": ("Edit Profile", "View Profile")}
DASHBOARD_BUTTON = ("Manage", "View")


def card(scope: Scope, title: str) -> Locator:
    """The n-card carrying this exact title."""
    return scope.locator(CARD_BY_TITLE.format(title=title)).first


def dashboard_button(title: str, editable: bool) -> str:
    """The label of a dashboard card's button, for an editor or for a reader."""
    edit, view = DASHBOARD_BUTTONS.get(title, DASHBOARD_BUTTON)
    return edit if editable else view


def verify_dashboard_cards(page: Page, titles: list[str], editable: bool) -> None:
    """Assert the dashboard holds exactly these cards in order, each with its role's button."""
    verify_text(heading(page, 3), titles)
    for title in titles:
        verify_visible(button(card(page, title), dashboard_button(title, editable)))


def open_dashboard_card(page: Page, title: str) -> None:
    """Click a dashboard card's editor button; the URL check that follows is the wait."""
    click_button(card(page, title), dashboard_button(title, editable=True))


# ========================================
# PUBLIC SITE HELPERS
# ========================================


def card_titles(scope: Scope) -> Locator:
    """The title links of every LinkCard under a scope."""
    return scope.locator(CARD_TITLE)


def fact(scope: Scope, label: str) -> Locator:
    """The value of the AppFields box carrying this exact label."""
    return scope.locator(FACT_BY_LABEL.format(label=label)).first


def toasts(page: Page) -> Locator:
    """Every toast on screen."""
    return page.locator(TOAST)


def load_failure(scope: Scope) -> Locator:
    """LoadState's failure, shown where its content would be."""
    return scope.locator(LOAD_FAILURE)


def photo_thumbs(scope: Scope) -> Locator:
    """Every thumbnail button of the PhotoGallery under a scope."""
    return scope.locator(PHOTO_THUMB)


def enlarge_photo(page: Page, title: str) -> Locator:
    """Open the PhotoGallery's main photo; returns its dialog, titled by the photo's alt text."""
    press(page.locator(PHOTO_MAIN).first)
    return wait_for_dialog(page, title=title)
