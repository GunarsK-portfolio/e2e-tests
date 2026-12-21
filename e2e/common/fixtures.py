"""Test data for E2E tests: names, files, sign-ins, second pages, seed rows, admin screens."""

import struct
import uuid
import zlib
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from playwright.sync_api import FilePayload, Page

from e2e.common.checks import verify_sidebar_items
from e2e.common.config import get_config
from e2e.common.domain import ListScreen, api_ok
from e2e.common.forms import click_button, fill_input
from e2e.common.page import new_browser_context, open_page, wait_for_redirect_away
from e2e.common.widgets import verify_dashboard_cards

# ========================================
# DATA FIXTURES
# ========================================


def unique_suffix() -> str:
    """Eight random hex digits that end a test's names, so runs never collide."""
    return uuid.uuid4().hex[:8]


def png_file(name: str, width: int = 64, height: int = 48) -> FilePayload:
    """A small solid PNG, as a file picker hands it over."""

    def chunk(kind: bytes, data: bytes) -> bytes:
        crc = struct.pack(">I", zlib.crc32(kind + data))
        return struct.pack(">I", len(data)) + kind + data + crc

    # One filter byte, then RGB pixels, per row.
    rows = b"".join(b"\x00" + b"\x80\x60\x40" * width for _ in range(height))
    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(rows))
    return {"name": name, "mimeType": "image/png", "buffer": png + chunk(b"IEND", b"")}


# ========================================
# ACCOUNT FIXTURES
# ========================================


def credentials(account: str) -> tuple[str, str]:
    """The (username, password) of a seeded account: 'admin' or 'demo'."""
    config = get_config()
    username, password = config[f"{account}_username"], config[f"{account}_password"]
    if not (username and password):
        raise AssertionError(f"No credentials configured for the {account} account")
    return username, password


def api_login(page: Page, account: str) -> None:
    """Sign a seeded account in through the API, on this page's context."""
    username, password = credentials(account)
    api_ok(page, "POST", "/login", {"identifier": username, "password": password}, api="auth")
    print(f"   [FIXTURE] Signed in as {username}")


def submit_login(page: Page, username: str, password: str) -> None:
    """Fill the open login form and press Login."""
    fill_input(page, "Username", username)
    fill_input(page, "Password", password)
    click_button(page, "Login")


def login_user(page: Page, username: str, password: str) -> None:
    """Sign in through the open login form and wait for the redirect off /login."""
    submit_login(page, username, password)
    wait_for_redirect_away(page, "/login", f"Login for '{username}'")
    print(f"   [FIXTURE] Logged in as {username}")


def open_second_page(page: Page, signed_in_as: str | None = None, **options: Any) -> Page:
    """A page in a new browser context: signed in as a seeded account, or signed out."""
    browser = page.context.browser
    if browser is None:
        raise AssertionError("No browser to open a second page in")
    second = new_browser_context(browser, **options).new_page()
    if signed_in_as:
        api_login(second, signed_in_as)
    return second


# ========================================
# SEED ROWS
# ========================================

# A seeded portfolio project (database/seeds/R__seed_portfolio_projects.sql)
SEEDED_PROJECT_TITLE = "E-Commerce Platform"
SEEDED_PROJECT_SLUG = "e-commerce-platform"
# A seeded miniature theme and its first miniature (database/seeds/R__005_*, R__006_*)
SEEDED_THEME = "Stormlight Archive"
SEEDED_MINIATURE = "Kaladin Stormblessed"


# ========================================
# ADMIN SCREENS
# ========================================

# Skills.vue, its two tabs
SKILLS = ListScreen(
    path="/skills",
    tab="Skills",
    api_path="/portfolio/skills",
    add_button="Add Skill",
    add_title="Add Skill",
    edit_title="Edit Skill",
    delete_title="Delete Skill",
    noun="skill",
    search="Search",
    name_label="Skill Name",
    name_key="skill",
)
SKILL_TYPES = ListScreen(
    path="/skills",
    tab="Skill Types",
    api_path="/portfolio/skill-types",
    add_button="Add Skill Type",
    add_title="Add Skill Type",
    edit_title="Edit Skill Type",
    delete_title="Delete Skill type",
    noun="skill type",
    search="Search",
    name_label="Name",
)
# WorkExperience.vue
EXPERIENCE = ListScreen(
    path="/work-experience",
    api_path="/portfolio/experience",
    add_button="Add Experience",
    add_title="Add Work Experience",
    edit_title="Edit Work Experience",
    delete_title="Delete Work experience",
    noun="work experience",
    search="Search",
    name_label="Company",
    name_key="company",
)
# Certifications.vue
CERTIFICATIONS = ListScreen(
    path="/certifications",
    api_path="/portfolio/certifications",
    add_button="Add Certification",
    add_title="Add Certification",
    edit_title="Edit Certification",
    delete_title="Delete Certification",
    noun="certification",
    search="Search certifications",
    name_label="Certification Name",
)
# PortfolioProjects.vue
PROJECTS = ListScreen(
    path="/portfolio-projects",
    api_path="/portfolio/projects",
    add_button="Add Project",
    add_title="Add Project",
    edit_title="Edit Project",
    delete_title="Delete Project",
    noun="project",
    search="Search portfolio projects",
    name_label="Project Title",
    name_key="title",
)
# Miniatures.vue, its three tabs
MINIATURES = ListScreen(
    path="/miniatures",
    tab="Projects",
    api_path="/miniatures/projects",
    add_button="Add Project",
    add_title="Add Project",
    edit_title="Edit Project",
    delete_title="Delete Project",
    noun="project",
    search="Search miniature projects",
    name_label="Project Title",
)
THEMES = ListScreen(
    path="/miniatures",
    tab="Themes",
    api_path="/miniatures/themes",
    add_button="Add Theme",
    add_title="Add Theme",
    edit_title="Edit Theme",
    delete_title="Delete Theme",
    noun="theme",
    search="Search miniature themes",
    name_label="Theme Name",
)
PAINTS = ListScreen(
    path="/miniatures",
    tab="Paints",
    api_path="/miniatures/paints",
    add_button="Add Paint",
    add_title="Add Paint",
    edit_title="Edit Paint",
    delete_title="Delete Paint",
    noun="paint",
    search="Search paints",
    name_label="Paint Name",
)
# Messaging.vue's Recipients tab
RECIPIENTS = ListScreen(
    path="/messaging",
    tab="Recipients",
    api="messaging",
    api_path="/recipients",
    add_button="Add Recipient",
    add_title="Add Recipient",
    edit_title="Edit Recipient",
    delete_title="Delete Recipient",
    noun="recipient",
    search="Search recipients",
    name_label="Email",
    name_key="email",
)

# The content lists both roles read, each with a seeded row (database/seeds)
SEEDED_LISTS = (
    (SKILLS, "PostgreSQL"),
    (SKILL_TYPES, "DevOps & Tools"),
    (EXPERIENCE, "Tech Innovators Inc."),
    (CERTIFICATIONS, "Docker Certified Associate"),
    (PROJECTS, SEEDED_PROJECT_TITLE),
    (MINIATURES, SEEDED_MINIATURE),
    (THEMES, SEEDED_THEME),
    (PAINTS, "AK11088 Deep Red"),
)


@dataclass(frozen=True)
class AdminScreen:
    """One admin screen: its sidebar item, its dashboard card and its path."""

    sidebar: str
    card: str
    path: str


# AppSidebar.vue's item above the screens
DASHBOARD_ITEM = "Dashboard"
# AppSidebar.vue's items below the Dashboard and Dashboard.vue's cards, top to bottom
ADMIN_SCREENS = (
    AdminScreen("Profile", "Profile", "/profile"),
    AdminScreen("Skills", "Skills", "/skills"),
    AdminScreen("Work Experience", "Work Experience", "/work-experience"),
    AdminScreen("Certifications", "Certifications", "/certifications"),
    AdminScreen("Projects", "Portfolio Projects", "/portfolio-projects"),
    AdminScreen("Miniatures", "Miniatures", "/miniatures"),
    AdminScreen("Messaging", "Messaging", "/messaging"),
)


def verify_screen_access(
    page: Page, base_url: str, screens: Sequence[AdminScreen], editable: bool
) -> None:
    """Open the dashboard; the sidebar and the cards hold exactly these screens, for this role."""
    open_page(page, base_url, "/dashboard")
    verify_sidebar_items(page, [DASHBOARD_ITEM, *(screen.sidebar for screen in screens)])
    verify_dashboard_cards(page, [screen.card for screen in screens], editable)
    print(f"   [OK] {len(screens)} screens in the sidebar and on the dashboard")
