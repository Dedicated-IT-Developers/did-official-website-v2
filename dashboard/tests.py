from django.contrib.auth import get_user_model
from django.contrib.auth import authenticate
from django.test import TestCase
from django.urls import reverse

from abouts.models import Project, SliderPoster, Team


class DashboardAccessTests(TestCase):
    def setUp(self):
        self.staff = get_user_model().objects.create_user(
            username="staff", email="staff@example.test",
            password="test-password-123", is_staff=True
        )
        self.member = get_user_model().objects.create_user(
            username="member", email="member@example.test", password="test-password-123"
        )

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse("dashboard:index"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/user/login/", response["Location"])

    def test_authenticated_non_staff_is_forbidden(self):
        self.client.force_login(self.member)
        response = self.client.get(reverse("dashboard:index"))
        self.assertEqual(response.status_code, 403)

    def test_staff_sees_real_summary_and_lists(self):
        Project.objects.create(project_name="Website refresh", project_type="Web", description="Project")
        Team.objects.create(user=self.member, name="Member Name", position="Developer", objectives="Build")
        SliderPoster.objects.create(slider_image="slider_images/example.jpg", status="active")
        self.client.force_login(self.staff)
        response = self.client.get(reverse("dashboard:index"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Website refresh")
        self.assertContains(response, "Member Name")
        self.assertContains(response, "Active home slides")
        self.assertEqual(self.client.get(reverse("dashboard:projects")).status_code, 200)
        self.assertEqual(self.client.get(reverse("dashboard:team")).status_code, 200)
        self.assertEqual(self.client.get(reverse("dashboard:users")).status_code, 200)
        self.assertEqual(self.client.get(reverse("dashboard:sliders")).status_code, 200)

    def test_slider_state_change_requires_post_and_staff(self):
        slider = SliderPoster.objects.create(
            slider_image="slider_images/example.jpg", status="active"
        )
        url = reverse("dashboard:toggle_slider", args=[slider.pk])
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertEqual(self.client.post(url).status_code, 302)
        slider.refresh_from_db()
        self.assertEqual(slider.status, "inactive")
        self.client.force_login(self.member)
        self.assertEqual(self.client.post(url).status_code, 403)

    def test_existing_admin_login_remains_available(self):
        self.assertEqual(self.client.get("/did-admin/login/").status_code, 200)

    def test_custom_user_login_and_logout(self):
        self.staff.is_email_verified = True
        self.staff.save(update_fields=["is_email_verified"])
        self.staff.set_password("test-password-123")
        self.staff.save(update_fields=["password"])
        self.assertEqual(authenticate(username="staff", password="test-password-123"), self.staff)
        self.client.force_login(self.staff)
        response = self.client.post("/user/logout/")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "/")

    def test_login_form_accepts_existing_8_character_password(self):
        self.staff.set_password("legacy123")
        self.staff.is_email_verified = True
        self.staff.save(update_fields=["password", "is_email_verified"])
        response = self.client.post(
            "/user/login/",
            {"username": "staff", "password": "legacy123"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "/user/profile")
