from datetime import date
from copy import deepcopy
from pathlib import Path
import re

from django.contrib.auth import authenticate, get_user_model
from django.apps import apps
from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import Permission
from django.test import Client
from django.contrib.auth.tokens import default_token_generator
from django.conf import settings
from django.core.cache import cache
from django.core import mail
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.forms import modelform_factory
from django.test import SimpleTestCase, TestCase, override_settings
from django.db import connection
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from did_djcore.auth.tokens import make_activation_token
from did_djcore.auth.services import send_initial_password_setup
from did_djcore.models import PendingActivation

from .models import (
    Education,
    Experience,
    OrganizationContact,
    PersonalProject,
    Project,
    ProjectContributor,
    ProjectImage,
    ProjectRole,
    SliderPoster,
    TeamProfile,
)


def _with_public_auth_flags(**website_flags):
    core_config = deepcopy(settings.CORE_CONFIG)
    core_config["CORE"]["AUTH_PUBLIC_REGISTRATION_ENABLED"] = website_flags.get(
        "PUBLIC_REGISTRATION_ENABLED", settings.PUBLIC_REGISTRATION_ENABLED
    )
    core_config["CORE"]["AUTH_PUBLIC_ACTIVATION_RESEND_ENABLED"] = website_flags.get(
        "PUBLIC_ACTIVATION_RESEND_ENABLED", settings.PUBLIC_ACTIVATION_RESEND_ENABLED
    )
    return override_settings(CORE_CONFIG=core_config, **website_flags)


class LegacySchemaMappingTests(SimpleTestCase):
    def test_all_domain_models_reuse_the_original_tables(self):
        expected_tables = {
            SliderPoster: "abouts_sliderposter",
            TeamProfile: "abouts_team",
            Education: "abouts_education",
            Experience: "abouts_experience",
            PersonalProject: "abouts_personalproject",
            Project: "abouts_project",
            ProjectImage: "abouts_projectimage",
            ProjectRole: "abouts_projectrole",
            ProjectContributor: "abouts_projectdeveloper",
            OrganizationContact: "abouts_contact",
        }
        for model, table in expected_tables.items():
            with self.subTest(model=model.__name__):
                self.assertEqual(model._meta.db_table, table)

    def test_renamed_fields_point_at_legacy_columns(self):
        expected_columns = {
            (SliderPoster, "image"): "slider_image",
            (TeamProfile, "display_name"): "name",
            (TeamProfile, "bio"): "objectives",
            (TeamProfile, "public_email"): "email",
            (Education, "profile"): "team_id",
            (Experience, "profile"): "team_id",
            (PersonalProject, "owner"): "team_id",
            (PersonalProject, "name"): "project_name",
            (PersonalProject, "link"): "project_link",
            (PersonalProject, "technologies"): "tech_stack",
            (Project, "name"): "project_name",
            (Project, "category"): "project_type",
            (Project, "start_date"): "project_start",
            (Project, "end_date"): "project_end",
            (ProjectContributor, "profile"): "team_id",
            (OrganizationContact, "phone"): "number",
        }
        for (model, field_name), column in expected_columns.items():
            with self.subTest(model=model.__name__, field=field_name):
                self.assertEqual(model._meta.get_field(field_name).column, column)

    def test_existing_user_table_and_verification_flag_are_kept(self):
        user_model = get_user_model()

        self.assertEqual(user_model._meta.db_table, "users_customuser")
        self.assertIn("is_email_verified", {field.name for field in user_model._meta.fields})

    def test_legacy_import_command_is_retired(self):
        from django.core.management import get_commands

        self.assertNotIn("import_legacy", get_commands())


class PublicWebsiteBehaviorTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="ada",
            email="ada@example.com",
            password="strong-test-password-123",
        )
        self.profile = TeamProfile.objects.create(
            user=self.user,
            display_name="Ada Lovelace",
            position="Founder",
            role=TeamProfile.Role.FOUNDER,
            bio="Builds useful systems.",
            is_public=True,
        )

    def test_home_renders_active_sliders_only(self):
        SliderPoster.objects.create(image="slider_images/active.jpg", status="active")
        SliderPoster.objects.create(image="slider_images/hidden.jpg", status="inactive")

        response = self.client.get(reverse("website:home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "/media/slider_images/active.jpg")
        self.assertNotContains(response, "/media/slider_images/hidden.jpg")

    def test_profile_photo_fallback_uses_an_existing_local_media_file(self):
        self.assertEqual(self.profile.get_photo_url, f"{settings.MEDIA_URL}default-user.jpg")
        self.assertTrue((Path(settings.MEDIA_ROOT) / "default-user.jpg").is_file())

    def test_missing_legacy_profile_photo_uses_local_fallback(self):
        self.profile.photo = "team_photos/missing-legacy-photo.jpg"
        self.profile.save(update_fields=["photo"])

        self.assertEqual(self.profile.get_photo_url, f"{settings.MEDIA_URL}default-user.jpg")


class FreshPermissionTests(TestCase):
    def test_fresh_install_has_django_permissions_for_each_current_website_model(self):
        for model in apps.get_app_config("website").get_models():
            for action in model._meta.default_permissions:
                codename = f"{action}_{model._meta.model_name}"
                self.assertTrue(
                    Permission.objects.filter(
                        content_type__app_label="website",
                        content_type__model=model._meta.model_name,
                        codename=codename,
                    ).exists(),
                    f"Missing permission {codename}",
                )


class PublicWebsiteTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="ada",
            email="ada@example.com",
            password="strong-test-password-123",
        )
        self.profile = TeamProfile.objects.create(
            user=self.user,
            display_name="Ada Lovelace",
            position="Founder",
            role=TeamProfile.Role.FOUNDER,
            bio="Builds useful systems.",
            is_public=True,
        )

    def test_home_uses_accessible_fallback_for_missing_team_photo(self):
        response = self.client.get(reverse("website:home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'role="img"')
        self.assertContains(response, "DiD team photo is unavailable")
        self.assertNotContains(response, "images/about-did.png")

    def test_projects_filter_and_sort(self):
        Project.objects.create(
            name="Older Platform", category="platform", description="Older", status=Project.Status.LIVE,
            start_date=date(2023, 1, 1), is_public=True,
        )
        Project.objects.create(
            name="Newer Learning", category="learning", description="Newer", status=Project.Status.IN_PROGRESS,
            start_date=date(2025, 1, 1), is_public=True,
        )

        response = self.client.get(reverse("website:projects"), {"category": "learning", "sort": "newest"})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Newer Learning")
        self.assertNotContains(response, "Older Platform")

    def test_portfolio_includes_owned_and_contributed_projects(self):
        personal = PersonalProject.objects.create(
            owner=self.profile, name="Personal Tool", description="A tool", is_public=True,
        )
        project = Project.objects.create(
            name="DiD Platform", category="platform", description="A platform", status=Project.Status.LIVE,
            is_public=True,
        )
        ProjectContributor.objects.create(project=project, profile=self.profile, role="Lead developer")

        response = self.client.get(reverse("website:portfolio", kwargs={"username": "ada"}))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, personal.name)
        self.assertContains(response, project.name)

    def test_join_uses_configured_contact_or_safe_empty_state(self):
        OrganizationContact.objects.create(email="hello@example.com", phone="555", address="DiD office")

        response = self.client.get(reverse("website:join"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "hello@example.com")

    def test_unsupported_join_forms_are_marked_unavailable(self):
        response = self.client.get(reverse("website:join"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Shirt ordering is currently unavailable.")
        self.assertContains(response, "Applications cannot be submitted from this page right now.")
        self.assertNotContains(response, 'action="#"')
        self.assertNotContains(response, 'href="#"')

    def test_legacy_contacts_remain_visible_on_the_public_join_page(self):
        OrganizationContact.objects.create(email="contact@example.com", phone="555", address="Public office")

        response = self.client.get(reverse("website:join"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "contact@example.com")
        self.assertContains(response, "Public office")

    def test_public_routes_and_missing_pages_are_reachable(self):
        for name in ("home", "about", "projects", "team", "join"):
            with self.subTest(name=name):
                self.assertEqual(self.client.get(reverse(f"website:{name}")).status_code, 200)

        self.assertEqual(self.client.get(reverse("website:project-detail", kwargs={"pk": 999})).status_code, 404)
        self.assertEqual(self.client.get("/definitely-not-a-page/").status_code, 404)

    def test_project_detail_renders_without_gallery_or_external_link(self):
        project = Project.objects.create(
            name="Detail without media", category="platform", description="A public detail page.",
            status=Project.Status.LIVE, is_public=True,
        )

        response = self.client.get(reverse("website:project-detail", kwargs={"pk": project.pk}))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, project.name)
        self.assertContains(response, "No gallery images are available.")
        self.assertContains(response, "Website unavailable")

    def test_project_links_use_canonical_route_and_legacy_route_redirects(self):
        project = Project.objects.create(
            name="Linked project", category="platform", description="Public project",
            status=Project.Status.LIVE, is_public=True,
        )

        listing = self.client.get(reverse("website:projects"))
        self.assertContains(listing, reverse("website:project-detail", kwargs={"pk": project.pk}))
        detail = self.client.get(reverse("website:project-detail", kwargs={"pk": project.pk}))
        self.assertEqual(detail.status_code, 200)

        legacy = self.client.get(f"/view_projects/{project.pk}/")
        self.assertEqual(legacy.status_code, 301)
        self.assertEqual(legacy["Location"], reverse("website:project-detail", kwargs={"pk": project.pk}))

        missing = self.client.get("/view_projects/999999/")
        self.assertEqual(missing.status_code, 301)
        self.assertEqual(missing["Location"], "/projects/999999/")
        self.assertEqual(self.client.get(missing["Location"]).status_code, 404)

    def test_team_and_contributor_portfolio_links_use_named_public_profile(self):
        self.profile.role = TeamProfile.Role.MEMBER
        self.profile.save(update_fields=["role"])
        project = Project.objects.create(
            name="Contributor project", category="platform", description="Public project",
            status=Project.Status.LIVE, is_public=True,
        )
        ProjectContributor.objects.create(project=project, profile=self.profile, role="Contributor")

        team = self.client.get(reverse("website:team"))
        portfolio_url = reverse("website:portfolio", kwargs={"username": self.user.username})
        self.assertContains(team, portfolio_url)
        portfolio = self.client.get(portfolio_url)
        self.assertEqual(portfolio.status_code, 200)
        self.assertContains(portfolio, reverse("website:project-detail", kwargs={"pk": project.pk}))
        self.assertEqual(self.client.get(reverse("website:portfolio", kwargs={"username": "missing"})).status_code, 404)

    def test_public_ui_restores_old_structure_without_placeholder_links(self):
        SliderPoster.objects.create(image="slider_images/ui-check.jpg", status="active")
        home = self.client.get(reverse("website:home"))
        projects = self.client.get(reverse("website:projects"))
        team = self.client.get(reverse("website:team"))

        self.assertContains(home, "carousel-container")
        self.assertNotContains(home, "carousel-dots")
        self.assertNotContains(home, "Projects with a purpose")
        self.assertContains(projects, 'data-filter="all"')
        self.assertContains(projects, 'id="search-projects"')
        self.assertContains(team, 'aria-labelledby="members-section-tab"')
        for response in (home, projects, team):
            self.assertNotContains(response, 'href="#"')

    def test_team_has_an_empty_state_when_no_profile_is_public(self):
        TeamProfile.objects.all().delete()

        response = self.client.get(reverse("website:team"))

        self.assertContains(response, "The team directory is being prepared.")


class TemplateSecurityTests(TestCase):
    def test_portfolio_uses_local_assets_and_public_contact_only(self):
        user = get_user_model().objects.create_user(
            username="portfolio-check",
            email="private@example.com",
            password="strong-test-password-123",
        )
        profile = TeamProfile.objects.create(
            user=user,
            display_name="Portfolio Check",
            position="Member",
            role=TeamProfile.Role.MEMBER,
            bio="Public profile",
            public_email="public@example.com",
            is_public=True,
        )

        response = self.client.get(reverse("website:portfolio", kwargs={"username": profile.user.username}))

        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertIn("public@example.com", html)
        self.assertNotIn("private@example.com", html)
        self.assertNotIn("https://cdn.", html)
        self.assertNotIn("cdn.tailwindcss.com", html.lower())
        self.assertNotIn("<script src=\"https://", html.lower())
        self.assertNotIn("font-awesome", html.lower())
        self.assertIn("script-src 'self'", response["Content-Security-Policy"])

    @_with_public_auth_flags(PUBLIC_REGISTRATION_ENABLED=True, PUBLIC_ACTIVATION_RESEND_ENABLED=True)
    def test_public_templates_use_same_origin_assets_under_csp(self):
        for path in ("/", "/about/", "/projects/", "/team/", "/join/", "/auth/login/", "/auth/register/", "/auth/password-reset/"):
            with self.subTest(path=path):
                response = self.client.get(path, HTTP_HOST="localhost")
                self.assertEqual(response.status_code, 200)
                html = response.content.decode()
                self.assertNotIn("https://cdn.", html)
                self.assertNotIn("<style", html)
                self.assertNotIn("style=", html)
                self.assertNotIn("onclick=", html)
                self.assertNotIn("onchange=", html)
                self.assertNotIn('href=""', html)
                self.assertNotIn("cdn.tailwindcss.com", html.lower())
                self.assertNotIn("font-awesome", html.lower())
                self.assertIn("script-src 'self'", response["Content-Security-Policy"])
                self.assertIn("style-src 'self'", response["Content-Security-Policy"])


class OwnershipTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user(username="owner", email="owner@example.com", password="strong-test-password-123")
        self.other = User.objects.create_user(username="other", email="other@example.com", password="strong-test-password-123")
        self.owner_profile = TeamProfile.objects.create(
            user=self.owner, display_name="Owner", position="Member", role=TeamProfile.Role.MEMBER,
            bio="Owner bio", is_public=True,
        )
        self.other_profile = TeamProfile.objects.create(
            user=self.other, display_name="Other", position="Member", role=TeamProfile.Role.MEMBER,
            bio="Other bio", is_public=False,
        )
        self.personal = PersonalProject.objects.create(
            owner=self.other_profile, name="Other project", description="Private edit target", is_public=False,
        )

    def test_member_cannot_edit_another_profile_project(self):
        self.client.force_login(self.owner)

        response = self.client.post(
            reverse("member:member-project-edit", kwargs={"pk": self.personal.pk}),
            {"name": "Tampered", "description": "No", "is_public": "on"},
        )

        self.assertEqual(response.status_code, 404)
        self.personal.refresh_from_db()
        self.assertEqual(self.personal.name, "Other project")

    def test_member_cannot_view_another_private_profile(self):
        response = self.client.get(reverse("website:portfolio", kwargs={"username": self.other.username}))

        self.assertEqual(response.status_code, 404)

    def test_anonymous_member_page_redirects_to_package_login(self):
        response = self.client.get(reverse("member:profile-edit"))

        self.assertEqual(response.status_code, 302)
        self.assertIn("/auth/login/", response["Location"])

    def test_member_can_render_own_profile_editor(self):
        self.client.force_login(self.owner)

        response = self.client.get(reverse("member:profile-edit"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Edit your profile")

    def test_member_without_profile_gets_safe_connection_guidance(self):
        user = get_user_model().objects.create_user(
            username="unlinked", email="unlinked@example.com", password="strong-test-password-123", is_active=True,
        )
        self.client.force_login(user)
        response = self.client.get(reverse("member:profile-edit"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Your member profile needs to be connected.")
        self.assertContains(response, 'method="post"')
        self.assertFalse(TeamProfile.objects.filter(user=user).exists())

    def test_member_profile_and_project_edits_require_csrf(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.owner)
        owned_project = PersonalProject.objects.create(
            owner=self.owner_profile, name="Owner project original", description="Owned record",
        )
        profile_url = reverse("member:profile-edit")
        profile_form = client.get(profile_url)
        token = profile_form.cookies[settings.CSRF_COOKIE_NAME].value
        denied_profile = client.post(profile_url, {"display_name": "Tampered", "position": "Member", "bio": "x"})
        self.assertEqual(denied_profile.status_code, 403)
        self.owner_profile.refresh_from_db()
        self.assertEqual(self.owner_profile.display_name, "Owner")

        allowed_profile = client.post(
            profile_url,
            {
                "display_name": "Owner updated", "position": "Member", "bio": "Owner bio",
                "skills": "[]", "website": "", "github": "", "linkedin": "", "instagram": "", "public_email": "",
            },
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(allowed_profile.status_code, 302)
        project_url = reverse("member:member-project-edit", kwargs={"pk": owned_project.pk})
        project_form = client.get(project_url)
        project_token = project_form.cookies[settings.CSRF_COOKIE_NAME].value
        denied_project = client.post(project_url, {"name": "Tampered project", "description": "x"})
        self.assertEqual(denied_project.status_code, 403)
        owned_project.refresh_from_db()
        self.assertEqual(owned_project.name, "Owner project original")
        allowed_project = client.post(
            project_url,
            {"name": "Owner project", "description": "Owned", "link": "", "technologies": "[]", "features": "[]", "is_public": ""},
            HTTP_X_CSRFTOKEN=project_token,
        )
        self.assertEqual(allowed_project.status_code, 302)


@override_settings(MAILERS={"default": {"BACKEND": "django.core.mail.backends.locmem.EmailBackend"}})
class AuthenticationTests(TestCase):
    @_with_public_auth_flags(PUBLIC_REGISTRATION_ENABLED=True, PUBLIC_ACTIVATION_RESEND_ENABLED=True)
    def test_new_auth_templates_render_enabled_states(self):
        for path in (
            reverse("core_auth:login"),
            reverse("core_auth:register"),
            reverse("core_auth:activation_resend"),
            reverse("core_auth:verification_sent"),
            reverse("core_auth:password_reset_request"),
            reverse("core_auth:password_reset_confirm", kwargs={"uidb64": "MQ", "token": "invalid"}),
        ):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 200)

        self.assertEqual(self.client.get(reverse("core_auth:change_password")).status_code, 302)

    @_with_public_auth_flags(PUBLIC_REGISTRATION_ENABLED=True)
    def test_registration_creates_inactive_unprivileged_account(self):
        response = self.client.post(
            reverse("core_auth:register"),
            {
                "email": "new@example.com",
                "first_name": "New",
                "last_name": "Member",
                "password1": "a-strong-password-123",
                "password2": "a-strong-password-123",
            },
        )

        self.assertEqual(response.status_code, 302)
        user = get_user_model().objects.get(email="new@example.com")
        self.assertFalse(user.is_active)
        self.assertFalse(user.is_email_verified)
        self.assertEqual(user.role, get_user_model().Role.USER)
        self.assertFalse(user.is_staff)

    def test_logout_is_post_only(self):
        user = get_user_model().objects.create_user(
            username="logout", email="logout@example.com", password="strong-test-password-123", is_active=True,
        )
        self.client.force_login(user)

        get_response = self.client.get(reverse("core_auth:logout"))
        post_response = self.client.post(reverse("core_auth:logout"))

        self.assertEqual(get_response.status_code, 405)
        self.assertEqual(post_response.status_code, 302)
        self.assertEqual(post_response["Location"], "/auth/login/")

    def test_login_uses_email_and_redirects_to_member_space(self):
        user = get_user_model().objects.create_user(
            username="login", email="login@example.com", password="strong-test-password-123",
            is_active=True, is_email_verified=True,
        )

        response = self.client.post(
            reverse("core_auth:login"),
            {"email": user.email, "password": "strong-test-password-123"},
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "/member/profile/")
        self.assertIsNone(authenticate(username=user.username, password="strong-test-password-123"))

    def test_public_login_rejects_active_legacy_account_without_email_verification(self):
        user = get_user_model().objects.create_user(
            username="unverified-login", email="unverified-login@example.com",
            password="strong-test-password-123", is_active=True, is_email_verified=False,
        )

        response = self.client.post(
            reverse("core_auth:login"),
            {"email": user.email, "password": "strong-test-password-123"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(self.client.session.get("_auth_user_id"))

    def test_unverified_staff_can_still_use_admin_authentication_path(self):
        user = get_user_model().objects.create_user(
            username="unverified-staff", email="unverified-staff@example.com",
            password="strong-test-password-123", is_active=True, is_staff=True,
            is_email_verified=False,
        )

        response = self.client.post(
            reverse("admin:login"),
            {"username": user.username, "password": "strong-test-password-123"},
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.client.session.get("_auth_user_id"), str(user.pk))

    def test_package_login_verifies_supported_existing_hash_algorithms(self):
        User = get_user_model()
        for suffix, hasher in (("argon", "argon2"), ("pbkdf2", "pbkdf2_sha256"), ("legacy", "pbkdf2_sha1")):
            with self.subTest(hasher=hasher):
                email = f"{suffix}@example.com"
                user = User.objects.create_user(
                    username=suffix, email=email, password=None, is_active=True,
                    is_email_verified=True,
                )
                user.password = make_password("supported-test-password-123", hasher=hasher)
                user.save(update_fields=["password"])
                response = self.client.post(
                    reverse("core_auth:login"),
                    {"email": email, "password": "supported-test-password-123"},
                )
                self.assertEqual(response.status_code, 302)
                self.client.logout()

    @_with_public_auth_flags(PUBLIC_REGISTRATION_ENABLED=True)
    def test_registration_sends_activation_email_without_publishing_profile(self):
        self.client.post(
            reverse("core_auth:register"),
            {
                "email": "activation@example.com",
                "first_name": "Activation",
                "last_name": "Test",
                "password1": "a-strong-password-123",
                "password2": "a-strong-password-123",
            },
        )

        user = get_user_model().objects.get(email="activation@example.com")
        self.assertEqual(len(mail.outbox), 1)
        self.assertFalse(TeamProfile.objects.filter(user=user).exists())
        uid, token = make_activation_token(user)
        response = self.client.get(reverse("core_auth:activate", kwargs={"uidb64": uid, "token": token}))
        user.refresh_from_db()
        self.assertEqual(response.status_code, 302)
        self.assertTrue(user.is_active)
        self.assertTrue(user.is_email_verified)

    def test_public_registration_and_resend_are_disabled_by_default(self):
        self.assertFalse(settings.CORE_CONFIG["CORE"]["AUTH_PUBLIC_REGISTRATION_ENABLED"])
        self.assertFalse(settings.CORE_CONFIG["CORE"]["AUTH_PUBLIC_ACTIVATION_RESEND_ENABLED"])
        for endpoint in ("core_auth:register", "core_auth:activation_resend"):
            with self.subTest(endpoint=endpoint):
                response = self.client.get(reverse(endpoint))
                self.assertEqual(response.status_code, 403)
                response = self.client.post(reverse(endpoint), {"email": "target@example.com"})
                self.assertEqual(response.status_code, 403)
        self.assertFalse(get_user_model().objects.filter(email="target@example.com").exists())
        self.assertEqual(len(mail.outbox), 0)
        login_page = self.client.get(reverse("core_auth:login"))
        self.assertNotContains(login_page, reverse("core_auth:register"))
        self.assertNotContains(login_page, reverse("core_auth:activation_resend"))

    @_with_public_auth_flags(PUBLIC_REGISTRATION_ENABLED=True)
    def test_public_registration_ignores_crafted_privileged_role_fields(self):
        response = self.client.post(
            reverse("core_auth:register"),
            {
                "email": "crafted@example.com", "first_name": "Crafted", "last_name": "Member",
                "password1": "a-strong-password-123", "password2": "a-strong-password-123",
                "role": "admin", "is_staff": "on", "is_superuser": "on",
            },
        )
        self.assertEqual(response.status_code, 302)
        user = get_user_model().objects.get(email="crafted@example.com")
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertEqual(user.role, get_user_model().Role.USER)
        self.assertFalse(TeamProfile.objects.filter(user=user).exists())

    @_with_public_auth_flags(PUBLIC_ACTIVATION_RESEND_ENABLED=True)
    def test_enabled_resend_uses_package_pending_activation_and_neutral_response(self):
        user = get_user_model().objects.create_user(
            username="pending", email="pending@example.com", password="strong-test-password-123", is_active=False,
        )
        PendingActivation.objects.create(user=user)
        response = self.client.post(reverse("core_auth:activation_resend"), {"email": user.email})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(len(mail.outbox), 1)

    @_with_public_auth_flags(PUBLIC_ACTIVATION_RESEND_ENABLED=True)
    def test_enabled_resend_verifies_active_legacy_account_without_deactivating_it(self):
        user = get_user_model().objects.create_user(
            username="legacy-unverified", email="legacy-unverified@example.com",
            password="strong-test-password-123", is_active=True, is_email_verified=False,
        )

        response = self.client.post(reverse("core_auth:activation_resend"), {"email": user.email})

        self.assertEqual(response.status_code, 302)
        self.assertEqual(len(mail.outbox), 1)
        uid, token = make_activation_token(user)
        activation = self.client.get(reverse("core_auth:activate", kwargs={"uidb64": uid, "token": token}))
        self.assertEqual(activation.status_code, 302)
        user.refresh_from_db()
        self.assertTrue(user.is_active)
        self.assertTrue(user.is_email_verified)
        response = self.client.post(reverse("core_auth:activation_resend"), {"email": "unknown@example.com"})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(len(mail.outbox), 1)

    def test_password_reset_response_is_neutral_for_unknown_email(self):
        response = self.client.post(
            reverse("core_auth:password_reset_request"),
            {"email": "unknown@example.com"},
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "/auth/login/")
        self.assertEqual(len(mail.outbox), 0)

    def test_password_reset_sends_only_for_active_known_account(self):
        user = get_user_model().objects.create_user(
            username="reset", email="reset@example.com", password="strong-test-password-123", is_active=True,
        )

        response = self.client.post(
            reverse("core_auth:password_reset_request"),
            {"email": user.email},
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("reset@example.com", mail.outbox[0].to)
        self.assertIn("Reset your DiD password", mail.outbox[0].body)

    def test_package_password_reset_token_completes_password_change(self):
        user = get_user_model().objects.create_user(
            username="reset-confirm", email="reset-confirm@example.com",
            password="strong-test-password-123", is_active=True,
        )
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)
        response = self.client.post(
            reverse("core_auth:password_reset_confirm", kwargs={"uidb64": uid, "token": token}),
            {"new_password": "another-strong-password-456", "confirm_password": "another-strong-password-456"},
        )
        self.assertEqual(response.status_code, 302)
        user.refresh_from_db()
        self.assertTrue(user.check_password("another-strong-password-456"))

    def test_package_password_reset_rejects_expired_token(self):
        user = get_user_model().objects.create_user(
            username="reset-expired", email="reset-expired@example.com",
            password="strong-test-password-123", is_active=True,
        )
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)
        with override_settings(PASSWORD_RESET_TIMEOUT=-1):
            response = self.client.post(
                reverse("core_auth:password_reset_confirm", kwargs={"uidb64": uid, "token": token}),
                {"new_password": "another-strong-password-456", "confirm_password": "another-strong-password-456"},
            )
        self.assertEqual(response.status_code, 200)
        user.refresh_from_db()
        self.assertTrue(user.check_password("strong-test-password-123"))

    def test_activation_rejects_expired_package_token(self):
        user = get_user_model().objects.create_user(
            username="expired", email="expired@example.com", password="strong-test-password-123", is_active=False,
        )
        uid, token = make_activation_token(user)
        core_config = deepcopy(settings.CORE_CONFIG)
        core_config["CORE"]["AUTH_VERIFY_HOURS"] = -1
        with override_settings(CORE_CONFIG=core_config):
            response = self.client.get(reverse("core_auth:activate", kwargs={"uidb64": uid, "token": token}))
        user.refresh_from_db()
        self.assertEqual(response.status_code, 302)
        self.assertFalse(user.is_active)

    def test_initial_password_invitation_rejects_expired_and_nonexistent_accounts(self):
        User = get_user_model()
        expired_user = User.objects.create_user(
            username="expired-invite", email="expired-invite@example.com", password=None,
            is_active=False,
        )
        request = self.client.get(reverse("core_auth:login")).wsgi_request
        send_initial_password_setup(request=request, user=expired_user)
        expired_parts = re.search(
            r"/auth/invitation/set-password/([^/\s]+)/([^/\s]+)/", mail.outbox[0].body
        )
        self.assertIsNotNone(expired_parts)
        expired_url = reverse(
            "core_auth:initial_password_setup",
            kwargs={"uidb64": expired_parts.group(1), "token": expired_parts.group(2)},
        )
        core_config = deepcopy(settings.CORE_CONFIG)
        core_config["CORE"]["AUTH_VERIFY_HOURS"] = -1
        with override_settings(CORE_CONFIG=core_config):
            expired = self.client.get(expired_url)
        self.assertEqual(expired.status_code, 400)
        expired_user.refresh_from_db()
        self.assertFalse(expired_user.is_active)
        self.assertFalse(expired_user.has_usable_password())

        missing_user = User.objects.create_user(
            username="deleted-invite", email="deleted-invite@example.com", password=None,
            is_active=False,
        )
        send_initial_password_setup(request=request, user=missing_user)
        missing_parts = re.search(
            r"/auth/invitation/set-password/([^/\s]+)/([^/\s]+)/", mail.outbox[1].body
        )
        self.assertIsNotNone(missing_parts)
        missing_url = reverse(
            "core_auth:initial_password_setup",
            kwargs={"uidb64": missing_parts.group(1), "token": missing_parts.group(2)},
        )
        missing_user.delete()
        missing = self.client.get(missing_url)
        self.assertEqual(missing.status_code, 400)
        self.assertNotIn("deleted-invite@example.com", missing.content.decode())
        self.assertEqual(len(mail.outbox), 2)

    def test_package_login_rate_limit_is_applied(self):
        core_config = deepcopy(settings.CORE_CONFIG)
        core_config["CORE"]["AUTH_LOGIN_RATE"] = "1/m"
        core_config["CORE"]["AUTH_LOGIN_IDENTIFIER_RATE"] = "2/m"
        cache.clear()
        with override_settings(CORE_CONFIG=core_config):
            first = self.client.post(
                reverse("core_auth:login"), {"email": "rate@example.com", "password": "wrong"},
                REMOTE_ADDR="198.51.100.21",
            )
            second = self.client.post(
                reverse("core_auth:login"), {"email": "rate@example.com", "password": "wrong"},
                REMOTE_ADDR="198.51.100.21",
            )
        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 429)

    def test_logout_requires_csrf_token(self):
        user = get_user_model().objects.create_user(
            username="csrf", email="csrf@example.com", password="strong-test-password-123", is_active=True,
        )
        csrf_client = self.client_class(enforce_csrf_checks=True)
        csrf_client.force_login(user)

        response = csrf_client.post(reverse("core_auth:logout"))

        self.assertEqual(response.status_code, 403)


@override_settings(MAILERS={"default": {"BACKEND": "django.core.mail.backends.locmem.EmailBackend"}})
class AdminAndUploadTests(TestCase):
    def test_staff_without_permission_cannot_add_content_but_superuser_can(self):
        User = get_user_model()
        staff = User.objects.create_user(username="staff", email="staff@example.com", password="strong-test-password-123", is_staff=True)
        superuser = User.objects.create_superuser(username="root", email="root@example.com", password="strong-test-password-123")

        self.client.force_login(staff)
        staff_response = self.client.get("/admin/website/project/add/")
        self.client.force_login(superuser)
        superuser_response = self.client.get("/admin/website/project/add/")

        self.assertEqual(staff_response.status_code, 403)
        self.assertEqual(superuser_response.status_code, 200)

    def test_authorized_staff_creates_inactive_member_without_privilege_controls(self):
        User = get_user_model()
        staff = User.objects.create_user(
            username="user-admin", email="user-admin@example.com", password="strong-test-password-123", is_staff=True,
        )
        staff.user_permissions.add(
            Permission.objects.get(codename="add_customuser", content_type__app_label="users"),
            Permission.objects.get(codename="change_customuser", content_type__app_label="users"),
        )
        self.client.force_login(staff)

        add_url = "/admin/users/customuser/add/"
        form_page = self.client.get(add_url)
        self.assertEqual(form_page.status_code, 200, form_page.content.decode()[:500])
        for forbidden_field in ("is_staff", "is_superuser", "is_active", "groups", "user_permissions", "password"):
            self.assertNotContains(form_page, f'name="{forbidden_field}"')

        response = self.client.post(
            add_url,
            {
                "username": "new-member", "email": "new-member@example.com",
                "first_name": "New", "last_name": "Member", "role": User.Role.MEMBER,
                "is_staff": "on", "is_superuser": "on", "is_active": "on", "groups": ["1"],
            },
        )
        self.assertEqual(response.status_code, 302)
        member = User.objects.get(username="new-member")
        self.assertEqual(member.role, User.Role.MEMBER)
        self.assertFalse(member.is_active)
        self.assertFalse(member.is_staff)
        self.assertFalse(member.is_superuser)
        self.assertFalse(member.has_usable_password())
        self.assertTrue(PendingActivation.objects.filter(user=member).exists())
        self.assertTrue(member.core_pending_activation.requires_password_setup)
        self.assertFalse(TeamProfile.objects.filter(user=member).exists())
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn(member.email, mail.outbox[0].to)
        self.assertIn("http://localhost:8000/auth/invitation/set-password/", mail.outbox[0].body)

    def test_admin_invitation_activation_password_setup_and_login_end_to_end(self):
        User = get_user_model()
        staff = User.objects.create_user(
            username="account-manager", email="account-manager@example.com",
            password="strong-test-password-123", is_staff=True,
        )
        staff.user_permissions.add(
            Permission.objects.get(codename="add_customuser", content_type__app_label="users"),
            Permission.objects.get(codename="change_customuser", content_type__app_label="users"),
        )
        self.client.force_login(staff)
        response = self.client.post(
            "/admin/users/customuser/add/",
            {
                "username": "invited-member", "email": "invited-member@example.com",
                "first_name": "Invited", "last_name": "Member", "role": User.Role.MEMBER,
            },
        )
        self.assertEqual(response.status_code, 302)
        member = User.objects.get(email="invited-member@example.com")
        self.assertEqual(member.role, User.Role.MEMBER)
        self.assertFalse(member.is_active)
        self.assertFalse(member.is_email_verified)
        self.assertFalse(member.is_staff)
        self.assertFalse(member.is_superuser)
        self.assertFalse(member.has_usable_password())
        self.assertEqual(len(mail.outbox), 1)
        self.assertTrue(member.core_pending_activation.requires_password_setup)
        invitation_parts = re.search(
            r"/auth/invitation/set-password/([^/\s]+)/([^/\s]+)/", mail.outbox[0].body
        )
        self.assertIsNotNone(invitation_parts)
        invitation_url = reverse(
            "core_auth:initial_password_setup",
            kwargs={"uidb64": invitation_parts.group(1), "token": invitation_parts.group(2)},
        )

        self.client.logout()
        login_data = {"email": member.email, "password": "first-usable-password-123"}
        self.assertEqual(self.client.post(reverse("core_auth:login"), login_data).status_code, 200)
        self.assertFalse(self.client.session.get("_auth_user_id"))

        invitation_page = self.client.get(invitation_url)
        self.assertEqual(invitation_page.status_code, 200)
        self.assertContains(invitation_page, "Choose a password to activate your DiD member account.")
        self.assertContains(invitation_page, "Set password and activate")
        self.assertIn("script-src 'self'", invitation_page["Content-Security-Policy"])
        self.assertContains(invitation_page, "/static/css/tailwind-built.css")

        weak_password = self.client.post(
            invitation_url,
            {"new_password": "weak", "confirm_password": "weak"},
        )
        self.assertEqual(weak_password.status_code, 200)
        member.refresh_from_db()
        self.assertFalse(member.is_active)
        self.assertFalse(member.has_usable_password())

        completion = self.client.post(
            invitation_url,
            {"new_password": login_data["password"], "confirm_password": login_data["password"]},
        )
        self.assertEqual(completion.status_code, 302)
        self.assertEqual(completion["Location"], reverse("core_auth:login"))
        member.refresh_from_db()
        self.assertTrue(member.is_active)
        self.assertTrue(member.is_email_verified)
        self.assertTrue(member.has_usable_password())
        self.assertTrue(member.check_password(login_data["password"]))
        self.assertFalse(member.is_staff)
        self.assertFalse(member.is_superuser)
        self.assertEqual(member.role, User.Role.MEMBER)
        self.assertFalse(PendingActivation.objects.filter(user=member).exists())
        self.assertFalse(self.client.session.get("_auth_user_id"))
        self.assertFalse(TeamProfile.objects.filter(user=member).exists())

        replay = self.client.post(
            invitation_url,
            {"new_password": "another-usable-password-456", "confirm_password": "another-usable-password-456"},
        )
        self.assertEqual(replay.status_code, 400)
        self.assertEqual(self.client.get(invitation_url).status_code, 400)
        self.assertEqual(len(mail.outbox), 1)

        self.assertEqual(
            self.client.post(reverse("core_auth:login"), login_data).status_code,
            302,
        )
        self.assertEqual(self.client.session.get("_auth_user_id"), str(member.pk))

    def test_admin_can_reissue_pending_invitation_while_public_resend_is_disabled(self):
        User = get_user_model()
        staff = User.objects.create_user(
            username="reissuer", email="reissuer@example.com",
            password="strong-test-password-123", is_staff=True,
        )
        staff.user_permissions.add(
            Permission.objects.get(codename="change_customuser", content_type__app_label="users"),
        )
        pending = User.objects.create_user(
            username="lost-invite", email="lost-invite@example.com", password=None,
            is_active=False, role=User.Role.MEMBER,
        )
        PendingActivation.objects.create(user=pending)
        csrf_client = self.client_class(enforce_csrf_checks=True)
        csrf_client.force_login(staff)
        changelist = "/admin/users/customuser/"
        csrf_client.get(changelist)
        action_data = {
            "action": "reissue_activation_invitations",
            "_selected_action": [str(pending.pk)],
        }

        denied = csrf_client.post(changelist, action_data)
        self.assertEqual(denied.status_code, 403)
        csrf_token = csrf_client.cookies[settings.CSRF_COOKIE_NAME].value
        response = csrf_client.post(changelist, action_data, HTTP_X_CSRFTOKEN=csrf_token)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(len(mail.outbox), 1)
        pending.refresh_from_db()
        self.assertFalse(pending.is_active)
        self.assertFalse(pending.is_staff)
        self.assertFalse(pending.is_superuser)
        self.assertEqual(pending.role, User.Role.MEMBER)
        self.assertFalse(pending.has_usable_password())
        self.assertTrue(PendingActivation.objects.filter(user=pending).exists())

    def test_admin_reissues_initial_password_setup_invitation_without_enabling_public_resend(self):
        User = get_user_model()
        staff = User.objects.create_user(
            username="setup-reissuer", email="setup-reissuer@example.com",
            password="strong-test-password-123", is_staff=True,
        )
        staff.user_permissions.add(
            Permission.objects.get(codename="change_customuser", content_type__app_label="users"),
        )
        pending = User.objects.create_user(
            username="lost-setup", email="lost-setup@example.com", password=None,
            is_active=False, role=User.Role.MEMBER,
        )
        PendingActivation.objects.create(user=pending, requires_password_setup=True)
        csrf_client = self.client_class(enforce_csrf_checks=True)
        csrf_client.force_login(staff)
        changelist = "/admin/users/customuser/"
        csrf_client.get(changelist)
        action_data = {
            "action": "reissue_activation_invitations",
            "_selected_action": [str(pending.pk)],
        }
        csrf_token = csrf_client.cookies[settings.CSRF_COOKIE_NAME].value
        response = csrf_client.post(changelist, action_data, HTTP_X_CSRFTOKEN=csrf_token)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("/auth/invitation/set-password/", mail.outbox[0].body)
        pending.refresh_from_db()
        self.assertFalse(pending.is_active)
        self.assertFalse(pending.is_staff)
        self.assertFalse(pending.is_superuser)
        self.assertFalse(pending.has_usable_password())
        self.assertTrue(pending.core_pending_activation.requires_password_setup)

    def test_initial_password_setup_requires_csrf(self):
        User = get_user_model()
        pending = User.objects.create_user(
            username="csrf-setup", email="csrf-setup@example.com", password=None,
            is_active=False, role=User.Role.MEMBER,
        )
        request = self.client.get(reverse("core_auth:login")).wsgi_request
        send_initial_password_setup(request=request, user=pending)
        parts = re.search(
            r"/auth/invitation/set-password/([^/\s]+)/([^/\s]+)/", mail.outbox[0].body
        )
        self.assertIsNotNone(parts)
        invitation_url = reverse(
            "core_auth:initial_password_setup",
            kwargs={"uidb64": parts.group(1), "token": parts.group(2)},
        )
        csrf_client = Client(enforce_csrf_checks=True)
        page = csrf_client.get(invitation_url)
        self.assertEqual(page.status_code, 200)
        data = {"new_password": "first-usable-password-123", "confirm_password": "first-usable-password-123"}
        with self.assertLogs("django.security.csrf", level="WARNING") as csrf_logs:
            denied = csrf_client.post(invitation_url, data)
        self.assertEqual(denied.status_code, 403)
        csrf_log_text = "\n".join(csrf_logs.output)
        self.assertNotIn(parts.group(2), csrf_log_text)
        self.assertIn("[REDACTED]", csrf_log_text)
        self.assertIsNone(getattr(csrf_logs.records[0], "request", None))
        pending.refresh_from_db()
        self.assertFalse(pending.is_active)
        self.assertFalse(pending.has_usable_password())
        token = csrf_client.cookies[settings.CSRF_COOKIE_NAME].value
        allowed = csrf_client.post(invitation_url, data, HTTP_X_CSRFTOKEN=token)
        self.assertEqual(allowed.status_code, 302)
        pending.refresh_from_db()
        self.assertTrue(pending.is_active)
        self.assertTrue(pending.is_email_verified)
        self.assertTrue(pending.check_password(data["new_password"]))

    def test_nonexistent_activation_identity_and_invalid_password_reset_are_neutral(self):
        from django.core import signing
        from django.utils.http import urlsafe_base64_encode
        from django.utils.encoding import force_bytes
        from did_djcore.auth.tokens import SALT

        uid = urlsafe_base64_encode(force_bytes("987654321"))
        token = signing.dumps({"uid": "987654321", "purpose": "activate"}, salt=SALT)
        activation = self.client.get(reverse("core_auth:activate", kwargs={"uidb64": uid, "token": token}))
        reset = self.client.post(
            reverse("core_auth:password_reset_confirm", kwargs={"uidb64": uid, "token": "invalid"}),
            {"new_password1": "a-strong-password-123", "new_password2": "a-strong-password-123"},
        )

        self.assertEqual(activation.status_code, 302)
        self.assertEqual(reset.status_code, 200)
        self.assertEqual(len(mail.outbox), 0)

    def test_staff_change_form_cannot_escalate_existing_account(self):
        User = get_user_model()
        staff = User.objects.create_user(
            username="limited-admin", email="limited-admin@example.com", password="strong-test-password-123", is_staff=True,
        )
        staff.user_permissions.add(Permission.objects.get(codename="change_customuser", content_type__app_label="users"))
        target = User.objects.create_user(
            username="ordinary", email="ordinary@example.com", password="strong-test-password-123", is_active=False,
        )
        protected_admin = User.objects.create_user(
            username="protected-admin", email="protected-admin@example.com", password="strong-test-password-123", is_staff=True,
        )
        self.client.force_login(staff)
        url = f"/admin/users/customuser/{target.pk}/change/"
        self.assertEqual(self.client.get(url).status_code, 200)
        response = self.client.post(
            url,
            {
                "username": target.username, "email": target.email, "first_name": "", "last_name": "",
                "role": User.Role.MEMBER, "is_staff": "on", "is_superuser": "on", "is_active": "on",
            },
        )
        self.assertEqual(response.status_code, 302)
        target.refresh_from_db()
        self.assertFalse(target.is_active)
        self.assertFalse(target.is_staff)
        self.assertFalse(target.is_superuser)
        self.assertEqual(target.role, User.Role.MEMBER)
        self.assertEqual(self.client.get(f"/admin/users/customuser/{target.pk}/password/").status_code, 403)
        self.assertNotEqual(self.client.get(f"/admin/users/customuser/{protected_admin.pk}/change/").status_code, 200)

    def test_admin_account_creation_requires_csrf(self):
        User = get_user_model()
        staff = User.objects.create_user(
            username="csrf-admin", email="csrf-admin@example.com", password="strong-test-password-123", is_staff=True,
        )
        staff.user_permissions.add(
            Permission.objects.get(codename="add_customuser", content_type__app_label="users"),
            Permission.objects.get(codename="change_customuser", content_type__app_label="users"),
        )
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(staff)
        url = "/admin/users/customuser/add/"
        denied = csrf_client.post(
            url,
            {"username": "csrf-member", "email": "csrf-member@example.com", "role": User.Role.MEMBER},
        )
        self.assertEqual(denied.status_code, 403)
        self.assertFalse(User.objects.filter(username="csrf-member").exists())

        form_page = csrf_client.get(url)
        token = form_page.cookies[settings.CSRF_COOKIE_NAME].value
        accepted = csrf_client.post(
            url,
            {"username": "csrf-member", "email": "csrf-member@example.com", "role": User.Role.MEMBER},
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(accepted.status_code, 302)
        self.assertTrue(User.objects.filter(username="csrf-member").exists())

    def test_image_extension_and_size_validation_reject_unsafe_uploads(self):
        invalid_extension = SliderPoster(
            image=SimpleUploadedFile("poster.exe", b"not an image", content_type="application/octet-stream")
        )
        with self.assertRaises(ValidationError):
            invalid_extension.full_clean()

        oversized = SimpleUploadedFile("poster.jpg", b"x" * (5 * 1024 * 1024 + 1), content_type="image/jpeg")
        with self.assertRaises(ValidationError):
            SliderPoster(image=oversized).full_clean()

        project = Project.objects.create(name="Upload target", category="test", description="Test")
        UploadForm = modelform_factory(ProjectImage, fields=["project", "image"])
        invalid_content = UploadForm(
            data={"project": project.pk},
            files={"image": SimpleUploadedFile("not-an-image.jpg", b"not an image", content_type="image/jpeg")},
        )
        self.assertFalse(invalid_content.is_valid())
        self.assertIn("image", invalid_content.errors)


class SingleMigrationHistoryTests(SimpleTestCase):
    def test_each_project_app_has_one_standard_initial_history(self):
        from django.db.migrations.loader import MigrationLoader

        loader = MigrationLoader(None)
        for app_label in ("users", "website"):
            with self.subTest(app=app_label):
                self.assertIsNone(getattr(settings, "MIGRATION_MODULES", {}).get(app_label))
                self.assertFalse((settings.BASE_DIR / app_label / "mysql_migrations").exists())
                self.assertEqual(loader.graph.leaf_nodes(app_label), [(app_label, "0001_initial")])

    def test_clean_initial_state_contains_current_user_and_website_models(self):
        from django.db.migrations.loader import MigrationLoader

        state = MigrationLoader(None).project_state()
        user_fields = state.models[("users", "customuser")].fields
        self.assertIn("role", user_fields)
        self.assertIn("is_email_verified", user_fields)
        self.assertNotIn(("website", "legacyimportrecord"), state.models)
        for model in apps.get_app_config("website").get_models():
            key = (model._meta.app_label, model._meta.model_name)
            self.assertEqual(state.models[key].options.get("db_table"), model._meta.db_table)


class FreshMigrationSchemaTests(TestCase):
    def test_fresh_database_has_current_tables_without_parallel_website_tables(self):
        tables = set(connection.introspection.table_names())
        website_tables = {
            model._meta.db_table for model in apps.get_app_config("website").get_models()
        }
        self.assertTrue(website_tables.issubset(tables))
        self.assertFalse({name for name in tables if name.startswith("website_")})
        self.assertNotIn("website_legacyimportrecord", tables)


class MySQLFreshMigrationTests(TestCase):
    def test_mysql_test_database_uses_clean_current_schema(self):
        if connection.vendor != "mysql":
            self.skipTest("MySQL schema assertion runs on a disposable MySQL test database")

        tables = set(connection.introspection.table_names())
        expected = {
            model._meta.db_table for model in apps.get_app_config("website").get_models()
        }
        self.assertTrue(expected.issubset(tables))
        self.assertFalse({name for name in tables if name.startswith("website_")})
        with connection.cursor() as cursor:
            cursor.execute("SELECT DATABASE()")
            active_test_schema = cursor.fetchone()[0]
        self.assertTrue(active_test_schema.startswith("test_"))
        self.assertNotEqual(active_test_schema, "did")

