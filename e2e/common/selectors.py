"""Every CSS selector the suite uses, for both frontends; tests and helpers compose these."""

# ========================================
# ADMIN-WEB (Naive UI)
# ========================================

# Content under a loading n-spin, and an n-button while it saves
ADMIN_SPINNER = ".n-spin-content--spinning, .n-button--loading"

# n-form-item by its exact label, its text control and its validation error
FORM_ITEM_BY_LABEL = '.n-form-item:has(.n-form-item-label__text:text-is("{label}"))'
FORM_ITEM_CONTROL = "input.n-input__input-el, textarea.n-input__textarea-el"
FORM_ITEM_ERROR = ".n-form-item-feedback--error"
# A failed sign-in's reason (Login.vue, n-alert)
FORM_ERROR_MSG = ".n-alert"
# n-upload's hidden file input
FILE_INPUT = 'input[type="file"]'

# n-select trigger, its open option menu and an option
SELECT_TRIGGER = ".n-base-selection"
SELECT_MENU = ".n-base-select-menu:visible"
SELECT_OPTION = ".n-base-select-option"

# n-color-picker trigger, the value it shows, its panel and the panel's hex input
COLOR_TRIGGER = ".n-color-picker__fill"
COLOR_VALUE = ".n-color-picker__value"
COLOR_PANEL = ".n-color-picker-panel"
COLOR_HEX_INPUT = 'input[placeholder="HEX"]'

# n-modal card or Naive confirm dialog, and its title
MODAL = '.n-modal[role="dialog"]'
MODAL_TITLE = ":is(.n-card-header__main, .n-dialog__title)"

# n-data-table body rows, one by a text it holds, and a row's cell by its column key
TABLE_ROW = ".n-data-table tbody tr"
TABLE_ROW_BY_TEXT = TABLE_ROW + ':has-text("{text}")'
TABLE_CELL_BY_KEY = 'td[data-col-key="{key}"]'

# n-date-picker's open calendar
DATE_PANEL = ".n-date-panel"

# n-tabs tab by its exact label, and the class the open one carries
TAB_BY_LABEL = '.n-tabs-tab:has(.n-tabs-tab__label:text-is("{label}"))'
TAB_ACTIVE_CLASS = "n-tabs-tab--active"

# n-collapse-item by its exact title, its clickable header, and the class an open one carries
SECTION_BY_TITLE = '.n-collapse-item:has(.n-collapse-item__header-main:text-is("{title}"))'
SECTION_HEADER = ".n-collapse-item__header-main"
SECTION_OPEN_CLASS = "n-collapse-item--active"

# The desktop sidebar while collapsed, and its toggle (AppSidebar.vue, n-layout-sider)
SIDEBAR_COLLAPSED = ".n-layout-sider--collapsed"
SIDEBAR_TOGGLE = ".n-layout-toggle-button"

# A filterable multiple n-select's search input, and the tag of a picked option
SELECT_FILTER = ".n-base-selection-input-tag__input"
SELECT_TAG = ".n-base-selection-tag-wrapper"

# MarkdownEditor.vue's tiptap editing surface
RICH_TEXT = '.tiptap[contenteditable="true"]'

# n-card by its header title (Profile.vue) or by its heading (Dashboard.vue)
CARD_BY_TITLE = (
    '.n-card:has(> .n-card-header .n-card-header__main:text-is("{title}")), '
    '.n-card:has(> .n-card-content > h3:text-is("{title}"))'
)

# ========================================
# PUBLIC-WEB (own components)
# ========================================

# The spinner of LoadState.vue and of a busy AppButton.vue
PUBLIC_SPINNER = ".spinner"

# AppField.vue by its exact label, its control and its control in error
APP_FIELD_BY_LABEL = '.app-field:has(.app-field__label:text-is("{label}"))'
APP_FIELD_CONTROL = ".app-field__control"
APP_FIELD_ERROR = '.app-field__control[aria-invalid="true"]'
SUBMIT_BUTTON = 'button[type="submit"]'

# AppDialog.vue while open, and its title
APP_DIALOG = "dialog.app-dialog[open]"
APP_DIALOG_TITLE = ".app-dialog__head h2"

# A toast of AppToasts.vue
TOAST = ".app-toast"
# LoadState.vue's failure in place of the content; AppToasts.vue's error region is an alert too
LOAD_FAILURE = '.load-state[role="alert"]'
# The link of the open page (SiteLinks.vue, Bosses.vue)
CURRENT_LINK = '[aria-current="page"]'
# PageHeader.vue's link to the parent page
BACK_LINK = ".page-header__back"
# LinkCard.vue's title link
CARD_TITLE = ".link-card__link"
# AppFields.vue's value by its exact label
FACT_BY_LABEL = '.app-fields > div:has(> dt:text-is("{label}")) > dd'
# The element useTheme.ts marks with data-theme
DOCUMENT_ROOT = "html"
# PhotoGallery.vue's main photo button and its thumbnail buttons
PHOTO_MAIN = ".photo-gallery__main"
PHOTO_THUMB = ".photo-gallery__thumb"
# What the game's HUD names at the top (TargetReadout.vue)
READOUT = ".target-readout"
# A globe of the game's HUD (ResourceOrb.vue) by its name; a monster's readout has a Health too
GLOBE_BY_NAME = '.resource-orb[aria-label="{name}"]'

# ========================================
# BOTH APPS
# ========================================

# A page holds one app, so the other app's half never matches
SPINNER = f"{ADMIN_SPINNER}, {PUBLIC_SPINNER}"

# Form field by its exact label, its native control, and a field in error
FIELD_BY_LABEL = f"{FORM_ITEM_BY_LABEL}, {APP_FIELD_BY_LABEL}"
FIELD_NATIVE = f"{FORM_ITEM_CONTROL}, {APP_FIELD_CONTROL}"
FIELD_ERROR = f"{FORM_ITEM_ERROR}, {APP_FIELD_ERROR}"
# Input or textarea by its aria-label; SearchInput.vue puts the label on the n-input wrapper
INPUT_BY_ARIA = (
    ':is(input, textarea)[aria-label="{aria}"], .n-input[aria-label="{aria}"] :is(input, textarea)'
)

# Dialog, and one by its exact title
DIALOG = f"{MODAL}, {APP_DIALOG}"
DIALOG_BY_TITLE = (
    MODAL
    + ":has("
    + MODAL_TITLE
    + ':text-is("{title}")), '
    + APP_DIALOG
    + ":has("
    + APP_DIALOG_TITLE
    + ':text-is("{title}"))'
)
