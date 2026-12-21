"""Page-level helpers for E2E tests: context, waits, role lookups, tabs, navigation, screenshots."""

import re
from typing import Any

from playwright.sync_api import Browser, BrowserContext, Locator, Page, Route
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import expect

from e2e.common.config import SPINNER_WAIT_MS, get_config
from e2e.common.results import screenshots_dir
from e2e.common.selectors import (
    BACK_LINK,
    CURRENT_LINK,
    DOCUMENT_ROOT,
    FORM_ERROR_MSG,
    SIDEBAR_COLLAPSED,
    SIDEBAR_TOGGLE,
    SPINNER,
    TAB_ACTIVE_CLASS,
    TAB_BY_LABEL,
)

# Where a helper looks: the whole page, or under an element
Scope = Page | Locator

# ========================================
# TEXT MATCH HELPER
# ========================================


def exact_text(text: str) -> re.Pattern[str]:
    """Anchored regex for exact (whitespace-tolerant) text matching in has_text filters"""
    return re.compile(rf"^\s*{re.escape(text)}\s*$")


def with_class(name: str) -> re.Pattern[str]:
    """Regex for a class attribute that holds this class, for class checks"""
    return re.compile(rf"(^|\s){re.escape(name)}(\s|$)")


# ========================================
# BROWSER CONTEXT HELPER
# ========================================

# Ends every transition and animation at once: they took over half of a test's seconds
NO_MOTION = """(() => {
  const add = () => {
    const style = document.createElement('style');
    style.textContent = '*, *::before, *::after { transition-duration: 0s !important; '
      + 'transition-delay: 0s !important; animation-duration: 0s !important; '
      + 'animation-delay: 0s !important; scroll-behavior: auto !important; }';
    document.head.appendChild(style);
  };
  if (document.head) add(); else document.addEventListener('DOMContentLoaded', add);
})()"""


def new_browser_context(browser: Browser, **kwargs: Any) -> BrowserContext:
    """A browser context with the suite's options; every test makes its contexts here."""
    config = get_config()
    context = browser.new_context(ignore_https_errors=config["ignore_https_errors"], **kwargs)
    # One TEST_TIMEOUT sizes every wait and check: a loaded CI runner is slower than an idle one
    context.set_default_timeout(config["timeout"])
    expect.set_options(timeout=config["timeout"])
    context.add_init_script(NO_MOTION)
    if config["cpu_throttle"] > 1:
        context.on("page", lambda page: throttle_cpu(page, config["cpu_throttle"]))
    return context


def throttle_cpu(page: Page, rate: int) -> None:
    """Slow the page's CPU by this factor through CDP, to reproduce a loaded runner."""
    session = page.context.new_cdp_session(page)
    session.send("Emulation.setCPUThrottlingRate", {"rate": rate})


# ========================================
# SCREENSHOT HELPER
# ========================================


def take_screenshot(page: Page, name: str) -> str:
    """Screenshot the page into the run's screenshot folder; returns its path."""
    target_dir = screenshots_dir()
    target_dir.mkdir(parents=True, exist_ok=True)
    path = target_dir / f"{name}.png"
    page.screenshot(path=str(path))
    print(f"   [SCREENSHOT] {path}")
    return str(path)


# ========================================
# WAIT HELPERS
# ========================================


def wait_for_spinner_gone(page: Page) -> None:
    """Wait for the page's spinners to go; bounded and silent: the next check carries the wait."""
    try:
        page.locator(SPINNER).first.wait_for(state="hidden", timeout=SPINNER_WAIT_MS)
    except PlaywrightTimeoutError:
        pass


def wait_visible(locator: Locator, what: str) -> Locator:
    """Wait for the element; raise naming what if it never shows. Returns the locator."""
    try:
        locator.wait_for(state="visible")
    except PlaywrightTimeoutError as exc:
        raise AssertionError(f"{what} not found") from exc
    return locator


# ========================================
# ROLE LOOKUPS
# ========================================


def button(scope: Scope, name: str | re.Pattern[str]) -> Locator:
    """Buttons and links by exact accessible name; AppButton renders either."""
    return scope.get_by_role("button", name=name, exact=True).or_(
        scope.get_by_role("link", name=name, exact=True)
    )


def heading(scope: Scope, level: int, name: str | None = None) -> Locator:
    """Headings of a level, optionally by exact name."""
    if name is None:
        return scope.get_by_role("heading", level=level)
    return scope.get_by_role("heading", level=level, name=name, exact=True)


def image(scope: Scope, name: str) -> Locator:
    """An image by its exact accessible name."""
    return scope.get_by_role("img", name=name, exact=True)


def navigation(scope: Scope, name: str) -> Locator:
    """A visible navigation landmark by its exact accessible name."""
    return scope.get_by_role("navigation", name=name, exact=True)


def links(scope: Scope) -> Locator:
    """Every visible link under a scope."""
    return scope.get_by_role("link")


def current_link(scope: Scope) -> Locator:
    """The links under a scope marked as the open page (aria-current)."""
    return scope.locator(CURRENT_LINK)


def main_region(page: Page) -> Locator:
    """The page's main landmark."""
    return page.get_by_role("main")


def press(locator: Locator) -> None:
    """Tap on a coarse pointer, click otherwise."""
    if locator.page.evaluate("matchMedia('(pointer: coarse)').matches"):
        locator.tap()
    else:
        locator.click()


def press_key(scope: Scope, key: str) -> None:
    """Press a key on the focused element of a page, or focus a locator and press it there."""
    if isinstance(scope, Page):
        scope.keyboard.press(key)
    else:
        scope.press(key)


# The most Tab presses tab_to spends before it calls the element unreachable
TAB_LIMIT = 60


def tab_to(locator: Locator, what: str) -> None:
    """Press Tab from the focus until the element holds it, as a keyboard user reaches it."""
    for _ in range(TAB_LIMIT):
        press_key(locator.page, "Tab")
        if locator.evaluate("el => el === document.activeElement"):
            return
    raise AssertionError(f"{what} not reached by Tab")


# ========================================
# TAB HELPERS
# ========================================


def sub_tab(scope: Scope, tab_label: str) -> Locator:
    """An n-tabs tab by its label. Pass a Locator to scope where tab strips nest."""
    return scope.locator(TAB_BY_LABEL.format(label=tab_label)).first


def click_tab(scope: Scope, tab_label: str) -> None:
    """Click an n-tabs tab, wait for its active state and the content load."""
    sub = sub_tab(scope, tab_label)
    sub.click()
    expect(sub).to_have_class(with_class(TAB_ACTIVE_CLASS))
    wait_for_spinner_gone(sub.page)


# ========================================
# NAVIGATION HELPERS
# ========================================


def open_page(page: Page, base_url: str, path: str) -> None:
    """Navigate to a page and wait for its spinner to clear"""
    page.goto(f"{base_url}{path}")
    wait_for_spinner_gone(page)


def reload_page(page: Page) -> None:
    """Reload and wait for the app to settle."""
    page.reload()
    wait_for_spinner_gone(page)


def back_link(page: Page) -> Locator:
    """The public page header's link to its parent page."""
    return page.locator(BACK_LINK)


def document_root(page: Page) -> Locator:
    """The <html> element, which carries page-wide state such as the theme."""
    return page.locator(DOCUMENT_ROOT)


def fail_requests(page: Page, url: str | re.Pattern[str], status: int, error: str) -> list[str]:
    """Fail the first request to url with an API error (register first); returns each asked URL."""
    asked: list[str] = []

    def answer(route: Route) -> None:
        asked.append(route.request.url)
        if len(asked) == 1:
            route.fulfill(status=status, json={"error": error})
        else:
            route.continue_()

    page.route(url, answer)
    return asked


def form_error(page: Page) -> str:
    """The form-level error on screen, so a rejected submit says why (e.g. rate limited)."""
    error = page.locator(FORM_ERROR_MSG).first
    return error.inner_text().strip() if error.count() else "no form error shown"


def wait_for_redirect_away(page: Page, path_fragment: str, action: str) -> None:
    """Wait until the URL no longer contains path_fragment; raise naming the action if it stays."""
    try:
        page.wait_for_url(lambda url: path_fragment not in url)
    except PlaywrightTimeoutError as exc:
        raise AssertionError(f"{action} failed, stuck on {page.url}: {form_error(page)}") from exc
    wait_for_spinner_gone(page)


def expand_sidebar(page: Page) -> None:
    """Widen admin's collapsed desktop sidebar, so its items and buttons show their names."""
    page.locator(SIDEBAR_TOGGLE).first.click()
    expect(page.locator(SIDEBAR_COLLAPSED)).to_have_count(0)


def sidebar_items(page: Page) -> Locator:
    """Every item of admin's sidebar menu, top to bottom."""
    return page.get_by_role("menuitem")


def open_sidebar_item(page: Page, label: str) -> None:
    """Click admin's sidebar item by its exact label; the URL check that follows is the wait."""
    page.get_by_role("menuitem", name=label, exact=True).click()
