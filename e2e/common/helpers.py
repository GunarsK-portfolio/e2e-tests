"""
Common helper functions for E2E tests
"""

import re
import time
from typing import Any, Optional, Tuple

from playwright.sync_api import Locator, Page, Response
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import expect

from e2e.common.config import POLL_MS, POLL_TIMEOUT_MS, SPINNER_WAIT_MS
from e2e.common.results import screenshots_dir

# ========================================
# CONSTANTS
# ========================================

LABEL_OR_PLACEHOLDER_REQUIRED_ERROR = "Either 'label' or 'placeholder' must be provided"

# A Naive UI spinner wrapping content that is loading
SPINNER = ".n-spin-content--spinning"
# A card modal or a confirm dialog
MODAL = '.n-modal[role="dialog"]'
FORM_ERROR = ".n-form-item-feedback--error"
# An upload dragger refusing files: disabled while uploading, or at its file limit
UPLOAD_BUSY = ".n-upload-dragger--disabled"
# The open option menu of a select
SELECT_MENU = ".n-base-select-menu:visible"

# ========================================
# SCREENSHOT AND PAGE HELPERS
# ========================================


def take_screenshot(page, name, description=""):
    """Take a screenshot with consistent naming"""
    path = screenshots_dir() / f"test_{name}.png"
    page.screenshot(path=str(path))
    if description:
        print(f"   [SCREENSHOT] {description}: {path}")
    return str(path)


def wait_for_spinner_gone(page: Page) -> None:
    """Wait for every spinner to clear.

    Bounded, not the full timeout: this swallows the timeout, and the assertion
    that follows carries its own budget.
    """
    try:
        page.locator(SPINNER).first.wait_for(state="hidden", timeout=SPINNER_WAIT_MS)
    except PlaywrightTimeoutError:
        pass


def wait_for_page_load(page):
    """Wait for the network to settle and the page's lists to load"""
    page.wait_for_load_state("networkidle")
    wait_for_spinner_gone(page)


def wait_until(page: Page, predicate: str, arg: Any = None) -> None:
    """Poll a JS predicate through evaluate until it holds; CSP-safe wait_for_function"""
    deadline = time.monotonic() + POLL_TIMEOUT_MS / 1000
    while not page.evaluate(predicate, arg):
        if time.monotonic() > deadline:
            raise AssertionError(f"Timed out waiting for: {predicate}")
        page.wait_for_timeout(POLL_MS)


# ========================================
# FORM INPUT HELPERS
# ========================================


def form_item(scope: "Page | Locator", label: str) -> Locator:
    """The form item carrying this label"""
    return scope.locator(f'.n-form-item:has(.n-form-item-label:has-text("{label}"))').first


def fill_text_input(
    page: Page,
    placeholder: Optional[str] = None,
    value: Optional[str] = None,
    label: Optional[str] = None,
):
    """Fill a text input field by label (preferred) or placeholder (fallback)

    Args:
        page: Playwright page object
        placeholder: Input placeholder text (partial match, case-insensitive)
        value: Value to fill
        label: Form label text to identify the input (preferred method)
    """
    if label:
        input_field = form_item(page, label).locator("input").first
    elif placeholder:
        # Fallback to placeholder-based selection
        input_field = page.locator(f'input[placeholder*="{placeholder}" i]').first
    else:
        raise ValueError(LABEL_OR_PLACEHOLDER_REQUIRED_ERROR)

    input_field.fill(value or "")


def fill_textarea(
    page: Page,
    placeholder: Optional[str] = None,
    value: Optional[str] = None,
    label: Optional[str] = None,
):
    """Fill a textarea field by label (preferred) or placeholder (fallback)

    Args:
        page: Playwright page object
        placeholder: Textarea placeholder text (partial match, case-insensitive)
        value: Value to fill
        label: Form label text to identify the textarea (preferred method)
    """
    if label:
        textarea = form_item(page, label).locator("textarea").first
    elif placeholder:
        # Fallback to placeholder-based selection
        textarea = page.locator(f'textarea[placeholder*="{placeholder}" i]').first
    else:
        raise ValueError(LABEL_OR_PLACEHOLDER_REQUIRED_ERROR)

    textarea.fill(value or "")


def fill_number_input(
    page: Page,
    placeholder: Optional[str] = None,
    value: Optional[int | str] = None,
    label: Optional[str] = None,
):
    """Fill a number input field by label (preferred) or placeholder (fallback)

    Args:
        page: Playwright page object
        placeholder: Input placeholder text (partial match, case-insensitive)
        value: Numeric value to fill
        label: Form label text to identify the input (preferred method)
    """
    if label:
        input_field = form_item(page, label).locator("input").first
    elif placeholder:
        # Fallback to placeholder-based selection
        input_field = page.locator(f'input[placeholder*="{placeholder}" i]').first
    else:
        raise ValueError(LABEL_OR_PLACEHOLDER_REQUIRED_ERROR)

    input_field.fill(str(value) if value is not None else "")


def fill_date_input(
    page: Page,
    label: Optional[str] = None,
    date_value: Optional[str] = None,
    index: Optional[int] = None,
):
    """Fill a date input field by label or index

    Args:
        page: Playwright page object
        label: Form label text to identify the date picker (e.g., "Issue Date", "Expiry Date")
        date_value: Date in format "YYYY-MM-DD"
        index: Fallback index of date picker (0-based) if label not provided
    """
    if label:
        date_input = form_item(page, label).locator('input[placeholder*="Select Date" i]').first
        if date_input.count() > 0:
            date_input.fill(date_value or "")
            return True
    elif index is not None:
        # Fallback to index-based selection
        date_inputs = page.locator('input[placeholder*="Select Date" i]')
        if date_inputs.count() > index:
            date_inputs.nth(index).fill(date_value or "")
            return True
    return False


def select_dropdown_option(page: Page, modal, option_index: int = 0, label: Optional[str] = None):
    """Select an option from a dropdown (NSelect component)

    Args:
        page: Playwright page object
        modal: Modal locator
        option_index: Index of option to select (default: 0)
        label: Optional label text to identify specific dropdown (e.g., "Theme", "Difficulty")
    """
    if label:
        dropdown = form_item(modal, label).locator(".n-select").first
    else:
        # Fallback to first select in modal
        dropdown = modal.locator(".n-select").first

    dropdown.click()
    menu = page.locator(SELECT_MENU)
    expect(menu).to_be_visible()

    menu.locator(".n-base-select-option").nth(option_index).click()
    expect(menu).to_have_count(0)


def fill_color_picker(page: Page, modal, hex_color: str, label: Optional[str] = None):
    """Fill the color picker with a hex color value

    Args:
        page: Playwright page object
        modal: Modal locator
        hex_color: Hex color value (e.g., "#FF5733")
        label: Form label text to identify the color picker (optional)
    """
    # Fallback to first color picker in modal
    scope = form_item(modal, label) if label else modal

    # Open color picker
    scope.locator(".n-color-picker__fill").first.click()
    panel = page.locator(".n-color-picker-panel")
    expect(panel).to_be_visible()

    # Fill hex value
    panel.locator('input[placeholder*="HEX" i]').first.fill(hex_color)

    # Confirm color selection
    panel.locator('button:has-text("Confirm")').first.click()
    expect(panel).to_have_count(0)
    expect(scope.locator(".n-color-picker__value").first).to_have_text(hex_color, ignore_case=True)


def is_file_upload(response: Response) -> bool:
    """Whether the response answers a files-api upload"""
    return response.request.method == "POST" and response.url.endswith("/files")


def wait_for_upload_ready(scope: "Page | Locator") -> None:
    """Wait for every upload dragger in scope to take files again"""
    expect(scope.locator(UPLOAD_BUSY)).to_have_count(0)


def choose_file(page: Page, scope, file_path: str):
    """Hand a file to the first NUpload dragger in scope through the file chooser"""
    # NUpload with custom-request and dragger creates a hidden file input
    # that can hang when using set_input_files directly on Windows.
    # Use the file chooser API by clicking the upload trigger instead.
    upload_dragger = scope.locator(".n-upload-dragger").first
    with page.expect_file_chooser() as fc_info:
        upload_dragger.click()
    file_chooser = fc_info.value
    file_chooser.set_files(file_path)


def upload_file(page: Page, scope, file_path: str):
    """Upload a file through the first NUpload dragger in scope and wait for it to finish"""
    with page.expect_response(is_file_upload):
        choose_file(page, scope, file_path)
    wait_for_upload_ready(scope)


def remove_uploaded_file(modal, button_text: str = "Remove Image"):
    """Remove an uploaded file by clicking the remove button and wait for its preview to go"""
    # Target small error-type button with specific text
    remove_btn = modal.locator(
        f'button.n-button--small-type.n-button--error-type:has-text("{button_text}")'
    ).first
    if remove_btn.count() > 0:
        remove_btn.click()
        expect(modal.locator(".n-avatar, .cover-preview")).to_have_count(0)
        return True
    return False


def verify_file_uploaded(modal, file_name: str | None = None):
    """Verify that a file has been uploaded by checking for avatar, cover-preview, or file info"""
    # Check for avatar (image preview) or cover-preview (themes)
    avatar = modal.locator(".n-avatar").first
    cover_preview = modal.locator(".cover-preview").first
    if avatar.count() > 0 or cover_preview.count() > 0:
        if file_name:
            # Also verify file name is displayed
            file_info = modal.locator(f'.file-info:has-text("{file_name}")').first
            return file_info.count() > 0
        return True
    return False


def confirm_image_crop(page: Page, modal_title: str, button_text: str):
    """Confirm image crop in the ImageCropperModal and wait for the cropped image's upload

    Args:
        page: Playwright page object
        modal_title: Title of the cropper modal (e.g., "Crop Cover Image", "Crop Avatar")
        button_text: Text of the confirm button (e.g., "Upload Cover Image", "Upload Avatar")
    """
    # Locate the cropper modal by title
    cropper_modal = page.locator(f'{MODAL}:has-text("{modal_title}")').first
    expect(cropper_modal).to_be_visible()

    # Click the confirm/upload button
    upload_btn = cropper_modal.locator(f'button:has-text("{button_text}")').first
    with page.expect_response(is_file_upload):
        upload_btn.click()

    expect(cropper_modal).to_have_count(0)
    wait_for_upload_ready(page)


# ========================================
# SEARCH HELPERS
# ========================================


def search_table(page: Page, search_term: str):
    """Search in the table using the search input"""
    # Target SearchInput component by class and placeholder
    search_input = page.locator('.search-input input[placeholder*="Search" i]').first
    if search_input.count() > 0:
        search_input.fill(search_term)
    else:
        print("   [WARN] Search input not found")


def clear_search(page: Page):
    """Clear the search input"""
    # Target SearchInput component by class and placeholder
    search_input = page.locator('.search-input input[placeholder*="Search" i]').first
    if search_input.count() > 0:
        search_input.fill("")


# ========================================
# MODAL HELPERS
# ========================================


def open_add_modal(page: Page, button_text: str):
    """Open an Add modal by button text (e.g., 'Add Paint', 'Add Skill')"""
    # Target primary button with exact text (AddButton component)
    add_btn = page.locator(f'button.n-button--primary-type:has-text("{button_text}")').first
    assert add_btn.count() > 0, f"{button_text} button not found"
    add_btn.click()

    modal = page.locator(MODAL)
    expect(modal).to_be_visible()
    return modal


def close_modal(page: Page):
    """Close the modal by clicking Cancel"""
    # Target Cancel button within modal footer (ModalFooter component)
    cancel_btn = page.locator('.n-modal button:has-text("Cancel")').first
    cancel_btn.click()
    expect(page.locator(MODAL)).to_have_count(0)


def save_modal(page: Page, valid: bool = True):
    """Save/Create/Update in the modal; valid=False expects the form to reject the save"""
    # Target primary button in modal footer (ModalFooter component - Create/Update button)
    save_btn = page.locator(
        '.n-modal button.n-button--primary-type:has-text("Create"), '
        '.n-modal button.n-button--primary-type:has-text("Update"), '
        '.n-modal button.n-button--primary-type:has-text("Save")'
    ).first
    save_btn.click()
    if valid:
        expect(page.locator(MODAL)).to_have_count(0)
        wait_for_spinner_gone(page)
    else:
        expect(page.locator(MODAL).locator(FORM_ERROR).first).to_be_visible()


def open_edit_modal(page: Page, row_identifier: str):
    """Open the edit modal for a specific row by text identifier"""
    row = find_table_row(page, row_identifier)
    # Target small button with Edit aria-label (createActionsRenderer creates these)
    edit_btn = row.locator('button.n-button--small-type[aria-label*="Edit" i]').first
    edit_btn.click()

    modal = page.locator(MODAL)
    expect(modal).to_be_visible()
    return modal


# ========================================
# TABLE ACTION HELPERS
# ========================================


def find_table_row(page: Page, row_identifier: str):
    """Find a table row by text identifier"""
    # Target data table body row
    return page.locator(f'.n-data-table tbody tr:has-text("{row_identifier}")')


def delete_row(page: Page, row_identifier: str):
    """Delete a row with confirmation and wait for it to leave the table"""
    row = find_table_row(page, row_identifier)
    # Target small error-type button with Delete aria-label (createActionsRenderer creates these)
    delete_btn = row.locator('button.n-button--small-type[aria-label*="Delete" i]').first
    delete_btn.click()

    # Confirm deletion in dialog
    dialog = page.locator(".n-dialog")
    expect(dialog).to_be_visible()
    confirm_btn = dialog.locator(
        'button:has-text("Confirm"), button:has-text("Delete"), button:has-text("Yes")'
    ).first
    confirm_btn.click()
    expect(dialog).to_have_count(0)
    expect(row).to_have_count(0)


# ========================================
# NAVIGATION HELPERS
# ========================================


def navigate_to_page(page: Page, base_url: str, route: str):
    """Navigate to a specific page

    Args:
        page: Playwright page object
        base_url: Base URL (e.g., "http://localhost:3000")
        route: Route to navigate to (e.g., "certifications", "work-experience")
    """
    page.goto(f"{base_url}/{route}")
    wait_for_page_load(page)


def click_tab(page: Page, tab_name: str):
    """Click a tab and wait for its panel to replace the previous one and load"""
    # Target the tab by its label within the n-tabs-tab structure
    tab = page.locator(f'.n-tabs-tab:has-text("{tab_name}")').first
    tab.click()
    expect(tab).to_have_class(re.compile(r"\bn-tabs-tab--active\b"))
    expect(page.locator(".n-tab-pane")).to_have_count(1)
    wait_for_spinner_gone(page)


def navigate_to_tab(page: Page, base_url: str, route: str, tab_name: str):
    """Navigate to a specific page and click a tab"""
    navigate_to_page(page, base_url, route)
    click_tab(page, tab_name)


def expand_collapse_section(page: Page, section_name: str):
    """Expand a collapsed section by clicking its header"""
    # Target n-collapse-item header by title text
    collapse_header = page.locator(
        f'.n-collapse-item:has-text("{section_name}") .n-collapse-item__header'
    ).first
    if collapse_header.count() > 0:
        # Check if already expanded by looking for the expanded class
        parent_item = page.locator(f'.n-collapse-item:has-text("{section_name}")').first
        is_expanded = "n-collapse-item--active" in (parent_item.get_attribute("class") or "")

        if not is_expanded:
            collapse_header.click()
            expect(parent_item).to_have_class(re.compile(r"\bn-collapse-item--active\b"))


# ========================================
# DASHBOARD NAVIGATION HELPERS
# ========================================


def find_dashboard_card(page: Page, card_title: str):
    """Find a dashboard navigation card by its title

    Args:
        page: Playwright page object
        card_title: The card title text (e.g., "Profile", "Skills")

    Returns:
        Locator for the card element
    """
    return page.locator(f'.n-card:has(h3.card-title:has-text("{card_title}"))').first


def click_dashboard_card_button(page: Page, card_title: str, button_text: str):
    """Click a button within a specific dashboard card and wait to leave the dashboard

    Args:
        page: Playwright page object
        card_title: The card title to identify which card
        button_text: The button text to click
    """
    card = find_dashboard_card(page, card_title)
    button = card.locator(f'button:has-text("{button_text}")').first
    button.click()
    page.wait_for_url(lambda url: "/dashboard" not in url)
    page.wait_for_load_state("networkidle")


# ========================================
# GENERAL INPUT VALUE HELPERS
# ========================================


def get_input_value(page: Page, label: str):
    """Get the current value of an input field by label

    Args:
        page: Playwright page object
        label: Form label text to identify the input

    Returns:
        str: Current input value
    """
    return form_item(page, label).locator("input").first.input_value()


# ========================================
# VERIFICATION HELPERS
# ========================================


def verify_row_exists(page: Page, identifier: str, entity_name: str = "entry", timeout: int = 5000):
    """Verify that a table row with specific text exists

    Args:
        page: Playwright page object
        identifier: Text to identify the row
        entity_name: Name of entity for logging (e.g., "skill", "certification")
        timeout: Timeout in milliseconds

    Returns:
        Locator: The found row locator
    """
    row = page.locator(f'tr:has-text("{identifier}")').first
    expect(row).to_be_visible(timeout=timeout)
    print(f"   [OK] {entity_name} '{identifier}' found in table")
    return row


def verify_row_not_exists(page: Page, identifier: str, entity_name: str = "entry"):
    """Verify that a table row does not exist

    Args:
        page: Playwright page object
        identifier: Text to identify the row
        entity_name: Name of entity for logging
    """
    row = page.locator(f'tr:has-text("{identifier}")').first
    expect(row).not_to_be_visible()
    print(f"   [OK] {entity_name} '{identifier}' not found in table")


def search_and_verify(
    page: Page,
    search_term: str,
    entity_name: str = "entry",
    timeout: int = 5000,
):
    """Search for an item and verify it appears in results

    Args:
        page: Playwright page object
        search_term: Term to search for
        entity_name: Name of entity for logging
        timeout: Timeout for verification in milliseconds

    Returns:
        Locator: The found row locator
    """
    search_table(page, search_term)
    return verify_row_exists(page, search_term, entity_name, timeout)


def verify_cell_contains(row, text: str, description: str | None = None):
    """Verify that a row contains specific text in any cell

    Args:
        row: Row locator
        text: Text to find in cells
        description: Optional description for logging

    Returns:
        bool: True if cell with text found
    """
    cell = row.locator(f'td:has-text("{text}")').first
    found = cell.count() > 0
    if found and description:
        print(f"   [OK] {description}")
    return found


# ========================================
# PUBLIC-WEB HELPERS
# ========================================


def scroll_to_section(page: Page, section_text: str) -> Optional[Locator]:
    """Scroll to a section by text content

    Args:
        page: Playwright page object
        section_text: Text to identify the section (e.g., "Skills", "Experience")

    Returns:
        Locator: The section locator if found, None otherwise
    """
    section = page.locator(f'section:has-text("{section_text}")').first
    if section.count() > 0:
        section.scroll_into_view_if_needed()
        return section
    return None


def verify_element_exists(page: Page, selector: str, name: str) -> Tuple[bool, int]:
    """Check if element exists and log result

    Args:
        page: Playwright page object
        selector: CSS selector or locator string
        name: Display name for logging

    Returns:
        tuple: (exists: bool, count: int)
    """
    elements = page.locator(selector)
    count = elements.count()
    if count > 0:
        print(f"   [OK] {name} visible")
        return True, count
    print(f"   [INFO] {name} not found")
    return False, 0


def verify_element_count(page: Page, selector: str, name: str) -> Tuple[bool, int]:
    """Check if element exists and log the count found

    Args:
        page: Playwright page object
        selector: CSS selector or locator string
        name: Display name for logging

    Returns:
        tuple: (exists: bool, count: int)
    """
    elements = page.locator(selector)
    count = elements.count()
    if count > 0:
        print(f"   [OK] Found {count} {name}")
        return True, count
    print(f"   [INFO] {name} not found")
    return False, 0


def verify_url_contains(page: Page, expected_part: str, description: Optional[str] = None) -> bool:
    """Verify current URL contains expected string

    Args:
        page: Playwright page object
        expected_part: String expected in URL
        description: Optional description for logging

    Returns:
        bool: True if URL contains expected part
    """
    current_url = page.url
    if expected_part in current_url:
        msg = description or f"URL contains '{expected_part}'"
        print(f"   [OK] {msg}: {current_url}")
        return True
    print(f"   [INFO] Current URL: {current_url}")
    return False


def print_test_summary(test_name: str, passed_tests: list[str]) -> None:
    """Print standardized test summary

    Args:
        test_name: Name of the test suite
        passed_tests: List of passed test descriptions
    """
    print("\n" + "=" * 60)
    print(f"=== {test_name} COMPLETED SUCCESSFULLY ===")
    print("=" * 60)
    print("\nTests performed:")
    for test in passed_tests:
        print(f"  [PASS] {test}")


# ========================================
# SIDEBAR HELPERS
# ========================================


def expand_sidebar(page: Page) -> bool:
    """Expand the sidebar if it's collapsed

    Args:
        page: Playwright page object

    Returns:
        bool: True if sidebar was expanded, False if already expanded or not found
    """
    # Check if sidebar is collapsed by looking for the collapsed class
    collapsed = page.locator(".n-layout-sider--collapsed")
    if collapsed.count() > 0:
        # Click the toggle button to expand
        toggle_btn = page.locator(".n-layout-toggle-button").first
        if toggle_btn.count() > 0:
            toggle_btn.click()
            expect(collapsed).to_have_count(0)
            return True
    return False
