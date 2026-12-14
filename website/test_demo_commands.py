import io
import os
import secrets
from contextlib import contextmanager
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core import mail
from django.core.management import call_command, CommandError
from django.db import connections
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from did_djcore.models import PendingActivation

from .demo_data import validate_demo_database
from .models import PersonalProject, Project, ProjectContributor, TeamProfile


User = get_user_model()


@override_settings(MAILERS={"default": {"BACKEND": "django.core.mail.backends.locmem.EmailBackend"}})
class DemoDataCommandTests(TestCase):
    @contextmanager
    def demo_environment(self, **env):
        with patch.dict(os.environ, {"DJANGO_ENV": "dev", **env}):
            with override_settings(DEBUG=True):
                yield

    @property
    def selected_database_name(self):
        return str(connections["default"].settings_dict["NAME"])

    @contextmanager
    def mysql_database_context(
        self,
        *,
        base_name="did_db",
        database_name="test_did_db",
        test_name="test_did_db",
        connection_name="test_did_db",
        connection_test_name=None,
        host="localhost",
    ):
        database = {
            **settings.DATABASES["default"],
            "ENGINE": "django.db.backends.mysql",
            "HOST": host,
            "NAME": database_name,
            "TEST": {**settings.DATABASES["default"].get("TEST", {}), "NAME": test_name},
        }
        connection = connections["default"]
        live_connection = {
            "ENGINE": "django.db.backends.mysql",
            "HOST": host,
            "NAME": connection_name,
            "TEST": {
                **connection.settings_dict.get("TEST", {}),
                "NAME": connection_test_name or test_name,
            },
        }
        with patch.dict(settings.DATABASES, {"default": database}):
            with patch.dict(connection.settings_dict, live_connection):
                with override_settings(PROJECT_DATABASE_BASE_NAMES={"default": base_name}):
                    with self.demo_environment():
                        yield

    def seed_demo_data(self):
        call_command(
            "seed_demo_data",
            confirm_demo_database=self.selected_database_name,
            stdout=io.StringIO(),
        )

    def test_seed_is_repeatable_preserves_passwords_and_creates_no_mail(self):
        with self.demo_environment():
            self.seed_demo_data()

            self.assertEqual(User.objects.count(), 3)
            self.assertEqual(TeamProfile.objects.count(), 2)
            self.assertEqual(PersonalProject.objects.count(), 1)
            self.assertEqual(Project.objects.count(), 1)
            self.assertEqual(ProjectContributor.objects.count(), 2)
            self.assertEqual(PendingActivation.objects.count(), 0)
            self.assertEqual(len(mail.outbox), 0)

            passwords = {}
            for username in ("demo-member", "demo-founder", "demo-admin"):
                user = User.objects.get(username=username)
                password = secrets.token_urlsafe(24)
                user.set_password(password)
                user.save(update_fields=["password"])
                passwords[username] = (password, user.password)

            self.seed_demo_data()

            self.assertEqual(User.objects.count(), 3)
            self.assertEqual(TeamProfile.objects.count(), 2)
            self.assertEqual(PersonalProject.objects.count(), 1)
            self.assertEqual(Project.objects.count(), 1)
            self.assertEqual(ProjectContributor.objects.count(), 2)
            self.assertEqual(len(mail.outbox), 0)
            for username, (password, password_hash) in passwords.items():
                user = User.objects.get(username=username)
                self.assertEqual(user.password, password_hash)
                self.assertTrue(user.check_password(password))

    def test_demo_member_and_founder_use_public_login_without_admin_access(self):
        with self.demo_environment():
            self.seed_demo_data()
            member = User.objects.get(username="demo-member")
            founder = User.objects.get(username="demo-founder")
            credentials = {}
            for user in (member, founder):
                password = secrets.token_urlsafe(24)
                user.set_password(password)
                user.save(update_fields=["password"])
                credentials[user.username] = password

            client = Client()
            response = client.post(
                reverse("core_auth:login"),
                {"email": member.email, "password": credentials[member.username]},
            )
            self.assertEqual(response.status_code, 302)
            self.assertEqual(client.get(reverse("member:profile-edit")).status_code, 200)
            self.assertEqual(client.get("/admin/").status_code, 302)
            client.logout()

            response = client.post(
                reverse("core_auth:login"),
                {"email": founder.email, "password": credentials[founder.username]},
            )
            self.assertEqual(response.status_code, 302)
            self.assertEqual(client.get(reverse("member:profile-edit")).status_code, 200)
            self.assertEqual(client.get("/admin/").status_code, 302)
            self.assertEqual(founder.team_profile.role, TeamProfile.Role.FOUNDER)
            self.assertFalse(founder.is_staff)
            self.assertFalse(founder.is_superuser)
            self.assertFalse(founder.has_perms(["website.view_project", "users.view_customuser"]))
            self.assertContains(client.get(reverse("website:team")), "Demo Founder")

    def test_demo_admin_has_limited_content_admin_access(self):
        with self.demo_environment():
            self.seed_demo_data()
            admin = User.objects.get(username="demo-admin")
            password = secrets.token_urlsafe(24)
            admin.set_password(password)
            admin.save(update_fields=["password"])

            client = Client()
            response = client.post(
                reverse("admin:login"),
                {"username": admin.username, "password": password},
            )

            self.assertEqual(response.status_code, 302)
            self.assertTrue(admin.is_staff)
            self.assertFalse(admin.is_superuser)
            self.assertTrue(admin.has_perm("website.view_project"))
            self.assertTrue(admin.has_perm("website.change_project"))
            self.assertFalse(admin.has_perm("users.view_customuser"))
            self.assertEqual(client.get("/admin/website/project/").status_code, 200)

    def test_seed_requires_exact_database_confirmation_and_refuses_production(self):
        with self.demo_environment():
            with self.assertRaises(CommandError):
                call_command("seed_demo_data", stdout=io.StringIO())
            with self.assertRaises(CommandError):
                call_command(
                    "seed_demo_data",
                    confirm_demo_database="not-the-selected-database",
                    stdout=io.StringIO(),
                )

        with self.demo_environment(DJANGO_ENV="prod"), override_settings(DEBUG=False):
            with self.assertRaises(CommandError):
                call_command(
                    "seed_demo_data",
                    confirm_demo_database=self.selected_database_name,
                    stdout=io.StringIO(),
                )

        self.assertEqual(User.objects.count(), 0)

    def test_seed_refuses_working_database_name_and_nonempty_demo_database(self):
        current_database = settings.DATABASES["default"]
        settings.DATABASES["default"] = {
            **current_database,
            "ENGINE": "django.db.backends.mysql",
            "HOST": "localhost",
            "NAME": "did_db",
        }
        try:
            with self.demo_environment():
                with self.assertRaises(CommandError):
                    call_command(
                        "seed_demo_data",
                        confirm_demo_database="did_db",
                        stdout=io.StringIO(),
                    )
        finally:
            settings.DATABASES["default"] = current_database

        unrelated = User.objects.create_user(
            username="existing-user",
            email="existing-user@example.test",
            password=None,
            is_active=False,
        )
        with self.demo_environment():
            with self.assertRaises(CommandError):
                self.seed_demo_data()
        unrelated.refresh_from_db()
        self.assertFalse(unrelated.is_active)
        self.assertEqual(User.objects.count(), 1)

    def test_seed_refuses_nonlocal_mysql_host(self):
        with self.mysql_database_context(
            base_name="did_db",
            database_name="demo_did_db",
            test_name="test_demo_did_db",
            connection_name="demo_did_db",
            host="db.example.test",
        ):
            with self.assertRaises(CommandError):
                call_command(
                    "seed_demo_data",
                    confirm_demo_database="demo_did_db",
                    stdout=io.StringIO(),
                )

    def test_active_django_mysql_test_database_is_accepted_with_exact_confirmation(self):
        with self.mysql_database_context():
            self.assertEqual(
                validate_demo_database("default", "test_did_db"),
                "test_did_db",
            )
            with self.assertRaises(CommandError):
                validate_demo_database("default", "did_db")

    def test_mysql_name_prefix_or_test_settings_alone_do_not_authorize_writes(self):
        # A normal command targeting a test_-prefixed database is not inside
        # Django's test-db substitution: its live connection still targets
        # the selected base database and TEST.NAME is a different schema.
        with self.mysql_database_context(
            base_name="test_did_db",
            database_name="test_did_db",
            test_name="test_test_did_db",
            connection_name="test_did_db",
        ):
            with self.assertRaises(CommandError):
                validate_demo_database("default", "test_did_db")

        # Matching names alone are insufficient if Django hasn't switched
        # the live connection to that test schema.
        with self.mysql_database_context(
            base_name="did_db",
            database_name="test_did_db",
            test_name="test_did_db",
            connection_name="did_db",
        ):
            with self.assertRaises(CommandError):
                validate_demo_database("default", "test_did_db")

    def test_remove_demo_deletes_only_marked_dataset_and_preserves_other_records(self):
        with self.demo_environment():
            self.seed_demo_data()
            unrelated = User.objects.create_user(
                username="local-person",
                email="local-person@example.test",
                password=None,
                is_active=False,
            )
            unrelated_project = Project.objects.create(
                name="Unrelated local project",
                category="Example",
                description="A record outside the seeded dataset.",
                technologies=[],
                features=[],
                is_public=False,
            )

            call_command(
                "remove_demo_data",
                confirm_demo_database=self.selected_database_name,
                stdout=io.StringIO(),
            )

            self.assertQuerySetEqual(User.objects.all(), [unrelated], transform=lambda user: user)
            self.assertTrue(Project.objects.filter(pk=unrelated_project.pk).exists())
            self.assertEqual(TeamProfile.objects.count(), 0)
            self.assertEqual(PersonalProject.objects.count(), 0)
            self.assertEqual(ProjectContributor.objects.count(), 0)

    def test_remove_refuses_production_settings_without_deleting_demo_data(self):
        with self.demo_environment():
            self.seed_demo_data()

        with self.demo_environment(DJANGO_ENV="prod"), override_settings(DEBUG=False):
            with self.assertRaises(CommandError):
                call_command(
                    "remove_demo_data",
                    confirm_demo_database=self.selected_database_name,
                    stdout=io.StringIO(),
                )

        self.assertEqual(User.objects.count(), 3)
        self.assertEqual(TeamProfile.objects.count(), 2)
        self.assertEqual(Project.objects.count(), 1)

    def test_remove_demo_refuses_to_cascade_into_added_profile_content(self):
        with self.demo_environment():
            self.seed_demo_data()
            member = TeamProfile.objects.get(user__username="demo-member")
            PersonalProject.objects.create(
                owner=member,
                name="Local work added after seeding",
                description="Must be preserved by the demo cleanup command.",
            )

            with self.assertRaises(CommandError):
                call_command(
                    "remove_demo_data",
                    confirm_demo_database=self.selected_database_name,
                    stdout=io.StringIO(),
                )

            self.assertEqual(User.objects.count(), 3)
            self.assertEqual(PersonalProject.objects.count(), 2)

    def test_remove_demo_refuses_to_delete_edited_seeded_profile(self):
        with self.demo_environment():
            self.seed_demo_data()
            profile = TeamProfile.objects.get(user__username="demo-founder")
            profile.bio = "A developer added real content here."
            profile.save(update_fields=["bio"])

            with self.assertRaises(CommandError):
                call_command(
                    "remove_demo_data",
                    confirm_demo_database=self.selected_database_name,
                    stdout=io.StringIO(),
                )

            self.assertEqual(User.objects.count(), 3)
            profile.refresh_from_db()
            self.assertEqual(profile.bio, "A developer added real content here.")

    def test_remove_refuses_to_delete_added_public_contact_details(self):
        with self.demo_environment():
            self.seed_demo_data()
            profile = TeamProfile.objects.get(user__username="demo-founder")
            profile.phone = "+1-555-0100"
            profile.save(update_fields=["phone"])

            with self.assertRaises(CommandError):
                call_command(
                    "remove_demo_data",
                    confirm_demo_database=self.selected_database_name,
                    stdout=io.StringIO(),
                )

            self.assertEqual(User.objects.count(), 3)
            profile.refresh_from_db()
            self.assertEqual(profile.phone, "+1-555-0100")

    def test_remove_refuses_to_delete_changed_project_contributor_role(self):
        with self.demo_environment():
            self.seed_demo_data()
            contributor = ProjectContributor.objects.get(profile__user__username="demo-founder")
            contributor.role = "Real contribution that must be preserved"
            contributor.save(update_fields=["role"])

            with self.assertRaises(CommandError):
                call_command(
                    "remove_demo_data",
                    confirm_demo_database=self.selected_database_name,
                    stdout=io.StringIO(),
                )

            self.assertEqual(User.objects.count(), 3)
            contributor.refresh_from_db()
            self.assertEqual(contributor.role, "Real contribution that must be preserved")
