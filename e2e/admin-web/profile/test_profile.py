#!/usr/bin/env python3
"""
E2E test for the profile page, the one test that changes shared data

Matches: Profile.vue (Full Name rule, Specialty, Interests, Bio, Save Changes, Reset,
           Avatar card: ImageUpload, ImageFile with Remove Avatar)
         ImageCropperModal.vue (Crop Avatar, Upload Avatar)
"""

from e2e.common.checks import (
    verify_button_shown,
    verify_field_errors,
    verify_text_visible,
    verify_value,
)
from e2e.common.domain import E2E_MARKER, read_profile
from e2e.common.fixtures import png_file, unique_suffix
from e2e.common.forms import click_button, field_input, fill_input, upload_files
from e2e.common.harness import launched_test, run_test
from e2e.common.page import open_page, reload_page
from e2e.common.widgets import card, confirm_crop

# The fields this test types into, by label and API key
FIELDS = {"Bio": "bio", "Specialty": "specialty", "Interests": "interests"}


def test_profile():
    """Test the profile's validation, reset, save, and avatar upload and removal"""
    suffix = unique_suffix()
    typed = {label: f"{E2E_MARKER} {label} {suffix}" for label in FIELDS}

    with launched_test("PROFILE E2E TEST", "admin-web", signed_in_as="admin") as s:
        page = s.page

        # Step 1: Read the profile through the API; its restore runs whatever happens
        print("1. Reading the profile...")
        original = read_profile(page, s.on_cleanup)

        # Step 2: The form shows the stored values
        print("\n2. Opening the profile...")
        open_page(page, s.base_url, "/profile")
        verify_value(field_input(page, "Full Name"), original["name"])
        for label, key in FIELDS.items():
            verify_value(field_input(page, label), original[key])
        print("   [OK] Stored values shown")

        # Step 3: An empty Full Name is refused; Reset drops every unsaved change
        print("\n3. Refusing an empty name, then resetting...")
        fill_input(page, "Full Name", "")
        fill_input(page, "Bio", typed["Bio"])
        click_button(page, "Save Changes")
        verify_field_errors(page, 1)
        click_button(page, "Reset")
        verify_value(field_input(page, "Full Name"), original["name"])
        verify_value(field_input(page, "Bio"), original["bio"])
        print("   [OK] Refused; Reset restored the stored values")

        # Step 4: Save new text
        print("\n4. Saving bio, specialty and interests...")
        for label, value in typed.items():
            fill_input(page, label, value)
        click_button(page, "Save Changes")
        verify_text_visible(page, "Profile updated successfully")
        print("   [OK] Saved")

        # Step 5: Upload an avatar through the cropper
        print("\n5. Uploading an avatar...")
        upload_files(card(page, "Avatar"), [png_file("e2e-avatar.png")])
        confirm_crop(page, "Crop Avatar", "Upload Avatar")
        verify_text_visible(page, "Avatar uploaded successfully")
        verify_button_shown(page, "Remove Avatar", True)
        print("   [OK] Avatar uploaded")

        # Step 6: Text and avatar survive a reload
        print("\n6. Reloading...")
        reload_page(page)
        for label, value in typed.items():
            verify_value(field_input(page, label), value)
        verify_button_shown(page, "Remove Avatar", True)
        print("   [OK] Text and avatar persisted")

        # Step 7: Remove the avatar; it stays removed after a reload
        print("\n7. Removing the avatar...")
        click_button(page, "Remove Avatar")
        verify_text_visible(page, "Avatar removed successfully")
        verify_button_shown(page, "Remove Avatar", False)
        reload_page(page)
        verify_value(field_input(page, "Bio"), typed["Bio"])
        verify_button_shown(page, "Remove Avatar", False)
        print("   [OK] Avatar removed")


if __name__ == "__main__":
    run_test(test_profile)
