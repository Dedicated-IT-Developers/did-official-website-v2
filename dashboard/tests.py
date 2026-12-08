import re

from django.contrib.auth import get_user_model
from django.contrib.auth import authenticate
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from abouts.models import Project, SliderPoster, Team


class DashboardAccessTests(TestCase):
    def setUp(self):
        self.staff = get_user_model().objects.create_user(
            username="staff", email="staff@example.test",
            password="test-password-123", is_staff=True
        )
        self.admin = get_user_model().objects.create_user(
            username="admin", email="admin@example.test",
            password="test-password-123", is_staff=True, is_superuser=True
        )
        self.member = get_user_model().objects.create_user(
            username="member", email="member@example.test", password="test-password-123"
        )

    def get(self, url, **kwargs):
        """Exercise the HTTPS-only production configuration in test requests."""
        return self.client.get(url, secure=True, **kwargs)

    def post(self, url, data=None, **kwargs):
        return self.client.post(url, data=data, secure=True, **kwargs)

    def test_dashboard_requires_login(self):
        for url in (
            reverse("dashboard:index"),
            reverse("dashboard:projects"),
            reverse("dashboard:team"),
            reverse("dashboard:users"),
            reverse("dashboard:sliders"),
        ):
            with self.subTest(url=url):
                response = self.get(url)
                self.assertEqual(response.status_code, 302)
                self.assertIn("/user/login/", response["Location"])

    @override_settings(SECURE_SSL_REDIRECT=True)
    def test_http_redirects_and_https_reaches_dashboard(self):
        self.client.force_login(self.staff)
        url = reverse("dashboard:index")
        response = self.client.get(url)
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response["Location"], f"https://testserver{url}")
        self.assertEqual(self.get(url).status_code, 200)

    def test_authenticated_non_staff_is_forbidden(self):
        self.client.force_login(self.member)
        for url in (
            reverse("dashboard:index"),
            reverse("dashboard:projects"),
            reverse("dashboard:team"),
            reverse("dashboard:users"),
            reverse("dashboard:sliders"),
        ):
            with self.subTest(url=url):
                self.assertEqual(self.get(url).status_code, 403)

    def test_staff_sees_real_summary_and_lists(self):
        Project.objects.create(project_name="Website refresh", project_type="Web", description="Project")
        Team.objects.create(user=self.member, name="Member Name", position="Developer", objectives="Build")
        SliderPoster.objects.create(slider_image="slider_images/example.jpg", status="active")
        self.client.force_login(self.staff)
        response = self.get(reverse("dashboard:index"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Website refresh")
        self.assertContains(response, "Member Name")
        self.assertContains(response, "Active home slides")
        self.assertEqual(self.get(reverse("dashboard:projects")).status_code, 200)
        self.assertEqual(self.get(reverse("dashboard:team")).status_code, 200)
        self.assertEqual(self.get(reverse("dashboard:users")).status_code, 200)
        self.assertEqual(self.get(reverse("dashboard:sliders")).status_code, 200)

    def test_slider_state_change_requires_post_and_staff(self):
        slider = SliderPoster.objects.create(
            slider_image="slider_images/example.jpg", status="active"
        )
        url = reverse("dashboard:toggle_slider", args=[slider.pk])
        self.assertEqual(self.post(url).status_code, 302)
        slider.refresh_from_db()
        self.assertEqual(slider.status, "active")
        self.client.force_login(self.staff)
        self.assertEqual(self.get(url).status_code, 405)
        self.assertEqual(self.post(url).status_code, 302)
        slider.refresh_from_db()
        self.assertEqual(slider.status, "inactive")
        self.client.force_login(self.member)
        self.assertEqual(self.post(url).status_code, 403)

    def test_slider_state_change_requires_csrf_token(self):
        slider = SliderPoster.objects.create(
            slider_image="slider_images/example.jpg", status="active"
        )
        url = reverse("dashboard:toggle_slider", args=[slider.pk])
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.staff)
        response = client.post(
            url,
            secure=True,
            HTTP_REFERER="https://testserver/dashboard/sliders/",
        )
        self.assertEqual(response.status_code, 403)

        page = client.get(reverse("dashboard:sliders"), secure=True)
        self.assertEqual(page.status_code, 200)
        token_match = re.search(
            rb'name="csrfmiddlewaretoken" value="([^"]+)"', page.content
        )
        self.assertIsNotNone(token_match)
        response = client.post(
            url,
            {"csrfmiddlewaretoken": token_match.group(1).decode()},
            HTTP_REFERER="https://testserver/dashboard/sliders/",
            secure=True,
        )
        self.assertEqual(response.status_code, 302)
        slider.refresh_from_db()
        self.assertEqual(slider.status, "inactive")

    def test_existing_admin_login_remains_available(self):
        self.assertEqual(self.get("/did-admin/login/").status_code, 200)
        self.client.force_login(self.admin)
        self.assertEqual(
            self.get(reverse("admin:abouts_project_changelist")).status_code,
            200,
        )

    def test_custom_user_login_and_logout(self):
        self.staff.is_email_verified = True
        self.staff.save(update_fields=["is_email_verified"])
        self.staff.set_password("test-password-123")
        self.staff.save(update_fields=["password"])
        self.assertEqual(authenticate(username="staff", password="test-password-123"), self.staff)
        self.client.force_login(self.staff)
        response = self.post("/user/logout/")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "/")

    def test_login_form_accepts_existing_8_character_password(self):
        self.staff.set_password("legacy123")
        self.staff.is_email_verified = True
        self.staff.save(update_fields=["password", "is_email_verified"])
        response = self.post(
            "/user/login/",
            {"username": "staff", "password": "legacy123"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "/user/profile")
