# E2E Tests

End-to-end tests for portfolio applications using Playwright and Python.

## Quick Start

```bash
# Setup
task setup                        # Install dependencies and Chromium
task setup:env                    # Create .env from template

# Edit .env with your credentials
TEST_ADMIN_USERNAME=admin
TEST_ADMIN_PASSWORD=your_password
TEST_ADMIN_WEB_URL=https://localhost:8443
TEST_PUBLIC_WEB_URL=https://localhost

# Optional: Demo user for RBAC tests (defaults: demo/demo123)
TEST_DEMO_USERNAME=demo
TEST_DEMO_PASSWORD=demo123

# Run tests
task test                         # Full suite
task test:admin:skills            # One test
```

## Prerequisites

- Python 3.13+
- Running services via Docker Compose
- Valid admin credentials in `.env` (for admin tests)

Start services:

```bash
cd ../infrastructure
docker compose up -d
```

## Available Commands

### Testing

```bash
# Full suite: every e2e/**/test_*.py, in a shuffled order, 8 tests at once
task test                         # Browser visible
task test:headless                # Headless mode
task test:sequential              # Headless, one test at a time
task test:interactive             # With a confirmation prompt
task test:headless -- --workers 4 # Runner options go after --

# One app's tests
task test:public                  # Public-web
task test:admin                   # Admin-web

# Admin-web tests (require authentication)
task test:admin:auth              # Authentication flow
task test:admin:dashboard         # Dashboard navigation
task test:admin:profile           # Profile management
task test:admin:skills            # Skills CRUD
task test:admin:experience        # Work Experience CRUD
task test:admin:certifications    # Certifications CRUD
task test:admin:projects          # Portfolio Projects CRUD
task test:admin:paints            # Miniatures Paints CRUD
task test:admin:themes            # Miniatures Themes CRUD
task test:admin:miniatures        # Miniatures Projects CRUD
task test:admin:messaging         # Contact messages
task test:admin:recipients        # Recipients CRUD
task test:admin:rbac              # All RBAC tests (admin + demo user)
task test:admin:rbac:admin        # RBAC admin walkthrough
task test:admin:rbac:demo         # RBAC demo user restrictions

# Public-web tests (no authentication required)
task test:public:resume           # Resume page
task test:public:shell            # Site shell
task test:public:projects         # Projects page
task test:public:contact          # Contact form
task test:public:gallery          # Miniatures gallery
task test:public:bosses           # Bosses' pages
task test:public:errors           # Error pages
task test:public:title            # Game title card
task test:public:run              # Game run
task test:public:combat           # Game combat

# The game's bot: whole runs in CI's container, never in CI
task bot:run -- fighter 1 2 3     # A class and its seeds, in the crypt
task bot:run -- wizard 1 --setting all # In every place, or one: --setting forest
task bot:run -- wizard 1 --boss all # That fight alone, or one: --boss creep
```

### Code Quality

```bash
task lint                         # black, flake8, isort, pylint, mypy
task format                       # Auto-format code
task ci:all                       # Run all CI checks (lint only, no tests)
task ci:fix                       # Auto-fix formatting and Markdown
```

### Maintenance

```bash
task setup                        # Install dependencies
task setup:env                    # Create .env
task check:env                    # Verify configuration
task clean                        # Clean screenshots and reports
task list                         # List all test suites
```

### Runner options

```bash
python run_tests.py --no-confirm --seed 1234      # Replay one shuffled order
python run_tests.py --no-confirm --max-failures 3 # Stop after 3 failures
python run_tests.py --no-confirm --workers 2      # 2 tests at once (default 8)
python run_tests.py --no-confirm e2e/public-web   # Only these files or folders
```

The runner writes `test-results/report.json`, folding in the record a failed test
writes about itself in `test-results/records/`. With more than one worker it also
keeps each test's output in `test-results/logs/`. Its summary names every test
that took over 10 seconds.

## Test Suites

An admin list test follows one path: an empty form is refused, the row is
created, found, edited, found again after a reload, deleted, and gone.

### Admin-Web Tests (14 suites)

- **Authentication Flow**:
  - A signed-out visit redirects to the login form
  - A wrong password is refused with its error
  - Sign-in through the form, then logout
  - Logout ends only its own session

- **Dashboard Navigation**:
  - The site root redirects to the dashboard
  - Every dashboard card and sidebar item leads to its screen

- **Profile**:
  - An empty name is refused; Reset drops unsaved changes
  - Bio, specialty and interests saved and kept after a reload
  - Avatar upload through the cropper, and removal
  - The original profile is restored afterwards

- **Work Experience**:
  - The list path
  - Period and Past/Current status in the row
  - "Currently working here" locks the end date

- **Skills**:
  - The list path for skill types, then for skills
  - A skill picks its type by label
  - Visible switch

- **Certifications**:
  - The list path
  - An expiry before the issue date is refused
  - Valid and Expired status, the Verify link

- **Portfolio Projects**:
  - The list path
  - The slug fills from the title, stays on rename, is refused when taken
  - Category, rich-text long description, image upload
  - Ongoing locks the end date

- **Miniatures - Themes**:
  - The list path
  - Cover image through the cropper, removed and replaced
  - Search by description

- **Miniatures - Paints**:
  - The list path
  - Paint type, colour picker, the row's colour swatch

- **Miniatures - Projects**:
  - Its theme and paint are set up through the API
  - The list path, with a technique, a paint and two photos
  - Its public page: facts, photo gallery, the paint swatch by keyboard

- **Messaging - Messages**:
  - A message sent through the public contact API is found by its subject
  - Its details modal

- **Messaging - Recipients**:
  - The list path
  - A malformed email is refused
  - Active switch

- **RBAC - Admin Walkthrough**:
  - Every sidebar item and dashboard card
  - Every list offers Add, Edit and Delete
  - The profile is editable

- **RBAC - Demo User Restrictions**:
  - No Messaging in the sidebar or on the dashboard
  - Every list is read-only: no Add, View instead of Edit and Delete
  - The profile is read-only
  - `/messaging` lands on the 403 page
  - The APIs refuse messaging reads and content writes

### Public-Web Tests (10 suites)

- **Resume**:
  - Sections in order, years of experience
  - A project link opens its page by slug
  - Save as PDF

- **Site Shell**:
  - Skip link
  - Header links and the current page
  - The theme choice survives a reload
  - The phone menu by tap and by keyboard

- **Projects Page**:
  - The list, a project by its slug, the back link
  - An unknown slug shows the 404 page

- **Miniatures Gallery**:
  - Themes, a theme's miniatures, a miniature's details
  - The back link

- **Bosses**:
  - The header link, a boss by its link and by its address, an unknown one
  - An animation and the pause, the second photo enlarged
  - "Fight it" starts a run in front of that boss
  - A beaten one leaves its painted figure, which the next visit still has

- **Contact Form**:
  - An empty form flags every field
  - A subject over the limit is refused
  - A message is sent, confirmed, and the form cleared

- **Error Pages**:
  - The 404 page leads home; the 403 page
  - A failed load is shown in place, and Try again loads the list

- **Game Title**:
  - "Plain version" is the first tab stop; the site then opens on the resume
  - The header link leads back to the game
  - The class and the place by arrow keys, and Enter
  - The class is remembered, and the next visit is in another place

- **Game Run**:
  - The hero walks to the signpost and reads it, also by key
  - A new run from the menu, in the place chosen for it
  - Leaving removes the game, and coming back shows the title card

- **Game Combat**:
  - A locked ability does nothing
  - Holding 1 kills the monsters of the nearest room, which brings experience
  - A potion heals

## Authentication

Each admin test signs in through the auth API on its own browser context, as the
seeded `admin` or `demo` account from `.env`. No session is saved or shared between
tests. Only the authentication flow test goes through the login form.

## Configuration

See [.env.example](.env.example) for all available options with detailed comments.

For CI with HTTPS/Traefik, set `TEST_IGNORE_HTTPS_ERRORS=true` and use HTTPS URLs.

## CI/CD

```bash
task ci:all                       # Linting, as CI runs it
```

GitHub Actions workflows:

- `admin-api`, `public-api`, `admin-web` and `public-web` run the full suite
  through the shared `e2e.yml` in the `workflows` repo, inside the Playwright
  container

Configured with:

- GitHub Actions workflow (`.github/workflows/ci.yml`)
- CodeRabbit for automated reviews (`.coderabbit.yaml`)
- Renovate for dependency updates (`renovate.json`)

## Linting

All code passes with **pylint 10.00/10**:

- **black** - Code formatting (100 char line length)
- **flake8** - Style and syntax
- **isort** - Import sorting
- **pylint** - Static analysis
- **mypy** - Type checking

## Troubleshooting

**Authentication fails:**

```bash
task check:env                    # Verify config
task test:admin:auth              # The sign-in on its own
```

**Services not running:**

```bash
docker ps                         # Check status
cd ../infrastructure
docker compose up -d              # Start services
```

## Development

Everything tests share lives in `e2e/common/`: every CSS selector in
`selectors.py`, lookups and navigation in `page.py`, checks in `checks.py`, form
controls in `forms.py`, dialogs, pickers and rows in `widgets.py`, API calls and
the admin list path in `domain.py`, sign-ins, seed rows and screens in
`fixtures.py`, a run of the game in `game.py`. A check built on widget, list or
screen helpers sits beside them. A test composes these helpers: it holds no
selector, no `expect` and no sleep. A check is the wait.

Add new test:

```python
from e2e.common.checks import verify_visible
from e2e.common.harness import launched_test, run_test
from e2e.common.page import heading, open_page


def test_new_feature():
    """Test the new feature page"""
    with launched_test(
        "NEW FEATURE E2E TEST", "admin-web", signed_in_as="admin"
    ) as s:
        # Step 1: The page opens
        print("1. Opening the page...")
        open_page(s.page, s.base_url, "/new-feature")
        verify_visible(heading(s.page, 1, "New Feature"))


if __name__ == "__main__":
    run_test(test_new_feature)
```

A test sets up and cleans up through the API (`domain.py`) and drives only its
subject through the UI. A cleanup registered with `s.on_cleanup` always runs, and
a failing cleanup fails the test.

Add task to `Taskfile.yml`:

```yaml
test:admin:new-feature:
  desc: Run new feature tests
  cmds:
    - PYTHONPATH=. python e2e/admin-web/new_feature/test_new_feature.py
```

`run_tests.py` discovers every `test_*.py` under `e2e/`, so the full suite needs
no change.

## Test Statistics

| Test Suite | Steps | Coverage |
| ---------- | ----- | -------- |
| **Admin-Web Tests** | | |
| Authentication Flow | 6 | Redirect, refused and accepted sign-in, logout, sessions |
| Dashboard Navigation | 3 | Root redirect, cards, sidebar |
| Profile Management | 7 | Validation, reset, save, avatar upload and removal |
| Work Experience CRUD | 4 | List path, period, current job |
| Skills CRUD | 5 | List path for types and skills, type by label |
| Certifications CRUD | 4 | List path, date validation, status |
| Portfolio Projects CRUD | 4 | List path, slug, image, rich text, ongoing |
| Miniatures Themes CRUD | 4 | List path, cover cropper, search |
| Miniatures Paints CRUD | 4 | List path, colour picker |
| Miniatures Projects CRUD | 5 | List path, photos, public page |
| Contact Messages | 3 | Message found by subject, details modal |
| Recipients CRUD | 4 | List path, email validation, active switch |
| RBAC Admin Walkthrough | 3 | Every screen and list editable |
| RBAC Demo User | 5 | Read-only lists, no messaging, API refusals |
| **Public-Web Tests** | | |
| Resume | 3 | Sections, years, project link |
| Site Shell | 5 | Skip link, header, theme, phone menu |
| Projects Page | 4 | List, detail by slug, back link, 404 |
| Miniatures Gallery | 4 | Themes, theme, miniature, back link |
| Bosses | 6 | Links, animations, 404, photos, fight, figure |
| Contact Form | 3 | Validation, length limit, submission |
| Error Pages | 4 | 404, 403, failed load and retry |
| Game Title | 5 | Plain version, class and place pickers, start, remembered choices |
| Game Run | 4 | Signpost, new run in a chosen place, leaving and coming back |
| Game Combat | 4 | Locked ability, fight, experience, potion |
| **TOTAL** | **103 steps** | **24 test suites** |

## Notes

- Tests run with browser visible by default
- A failing test saves a screenshot of each of its pages to `e2e-screenshots/`
  in the system temp directory (configurable via TEST_SCREENSHOT_DIR)
- All tests are independent and run side by side in a shuffled order
- Test data names end in eight random hex digits
- Tests read the seeded rows and never change them; the profile test restores
  the profile it changes
- The test browser runs with transitions and animations off
