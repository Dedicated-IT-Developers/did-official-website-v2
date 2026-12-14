from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Q

from did_djcore.models import PendingActivation

from website.demo_data import (
    DEMO_CONTENT_ADMIN_GROUP,
    DEMO_DATA_GROUP,
    DEMO_PERSONAL_PROJECT_DATA,
    DEMO_PERSONAL_PROJECT_NAME,
    DEMO_PROFILE_DATA,
    DEMO_PROJECT_DATA,
    DEMO_PROJECT_NAME,
    DEMO_USERS,
    validate_demo_database,
)
from website.models import (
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


CONTENT_MODELS = (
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
PERMISSION_ACTIONS = ("add", "change", "delete", "view")


class Command(BaseCommand):
    help = "Create fictional local demo accounts and public website records."

    def add_arguments(self, parser):
        parser.add_argument("--database", default="default")
        parser.add_argument("--confirm-demo-database")

    def handle(self, *args, **options):
        using = options["database"]
        selected_name = validate_demo_database(using, options.get("confirm_demo_database"))
        User = get_user_model()

        with transaction.atomic(using=using):
            marker_group = Group.objects.using(using).filter(name=DEMO_DATA_GROUP).first()
            is_first_seed = marker_group is None
            if is_first_seed:
                self._require_empty_database(using, User)
            else:
                self._validate_existing_dataset(using, User, marker_group)

            marker_group, _ = Group.objects.using(using).get_or_create(name=DEMO_DATA_GROUP)
            admin_group = self._get_admin_group(using)
            users = self._get_or_create_users(using, User, marker_group, admin_group, is_first_seed)
            profiles = self._get_or_create_profiles(using, users)
            self._get_or_create_content(using, profiles)

        self.stdout.write(self.style.SUCCESS(f"Demo dataset is ready in {selected_name}."))
        self.stdout.write("No email was sent and no account password was set or changed.")

    def _require_empty_database(self, using, User):
        if User.objects.using(using).exists() or Group.objects.using(using).exists():
            raise CommandError(
                "First-time seeding requires an empty demo database after migrations; "
                "existing users or groups were left untouched."
            )
        for model in CONTENT_MODELS:
            if model.objects.using(using).exists():
                raise CommandError(
                    "First-time seeding requires empty website content tables; "
                    "existing records were left untouched."
                )
        if PendingActivation.objects.using(using).exists():
            raise CommandError("Pending activation records exist; refusing to seed this database.")

    def _validate_existing_dataset(self, using, User, marker_group):
        if marker_group.permissions.using(using).exists():
            raise CommandError("The demo marker group has permissions; refusing to change it.")

        expected_usernames = {spec["username"] for spec in DEMO_USERS}
        marked_usernames = set(
            User.objects.using(using)
            .filter(groups=marker_group)
            .values_list("username", flat=True)
        )
        if marked_usernames != expected_usernames:
            raise CommandError("The demo marker is incomplete or contains other users; no records were changed.")

        admin_group = Group.objects.using(using).filter(name=DEMO_CONTENT_ADMIN_GROUP).first()
        if admin_group is None:
            raise CommandError("The demo content permission group is missing; no records were changed.")
        self._validate_admin_group(using, admin_group)

        expected_groups = {
            "demo-member": {DEMO_DATA_GROUP},
            "demo-founder": {DEMO_DATA_GROUP},
            "demo-admin": {DEMO_DATA_GROUP, DEMO_CONTENT_ADMIN_GROUP},
        }
        for spec in DEMO_USERS:
            matches = User.objects.using(using).filter(
                Q(username=spec["username"]) | Q(email=spec["email"])
            )
            if matches.count() != 1:
                raise CommandError("A demo account identity conflicts with another record; no data was changed.")
            user = matches.get()
            if (
                user.username != spec["username"]
                or user.email != spec["email"]
                or user.role != spec["role"]
                or not user.is_active
                or not user.is_email_verified
                or user.is_staff != spec["is_staff"]
                or user.is_superuser
                or set(user.groups.using(using).values_list("name", flat=True)) != expected_groups[user.username]
                or user.user_permissions.using(using).exists()
            ):
                raise CommandError("A marked demo account has changed identity or privileges; no data was changed.")

    def _expected_permissions(self):
        return {
            f"{action}_{model._meta.model_name}"
            for model in CONTENT_MODELS
            for action in PERMISSION_ACTIONS
        }

    def _get_admin_group(self, using):
        group, created = Group.objects.using(using).get_or_create(name=DEMO_CONTENT_ADMIN_GROUP)
        expected = self._expected_permissions()
        permissions = Permission.objects.using(using).filter(
            content_type__app_label="website",
            codename__in=expected,
        )
        found = set(permissions.values_list("codename", flat=True))
        if found != expected:
            raise CommandError("Website model permissions are incomplete; run migrations before seeding.")

        expected_ids = set(permissions.values_list("pk", flat=True))
        current_ids = set(group.permissions.using(using).values_list("pk", flat=True))
        if created:
            group.permissions.set(permissions)
        elif current_ids != expected_ids:
            raise CommandError("The demo content admin group has different permissions; no changes were made.")
        return group

    def _validate_admin_group(self, using, group):
        expected = self._expected_permissions()
        permissions = Permission.objects.using(using).filter(
            content_type__app_label="website",
            codename__in=expected,
        )
        expected_ids = set(permissions.values_list("pk", flat=True))
        current_ids = set(group.permissions.using(using).values_list("pk", flat=True))
        if current_ids != expected_ids:
            raise CommandError("The demo content admin permissions changed; no records were modified.")

    def _get_or_create_users(self, using, User, marker_group, admin_group, is_first_seed):
        users = {}
        for spec in DEMO_USERS:
            user = User.objects.using(using).filter(username=spec["username"]).first()
            if user is None:
                if not is_first_seed:
                    raise CommandError("A marked demo account is missing; refusing to recreate it automatically.")
                user = User(
                    username=spec["username"],
                    email=spec["email"],
                    first_name=spec["first_name"],
                    last_name=spec["last_name"],
                    role=spec["role"],
                    is_active=True,
                    is_email_verified=True,
                    is_staff=spec["is_staff"],
                    is_superuser=False,
                )
                user.set_unusable_password()
                user.save(using=using)
            user.groups.add(marker_group)
            if spec["username"] == "demo-admin":
                user.groups.add(admin_group)
            users[spec["username"]] = user
        return users

    def _get_or_create_profiles(self, using, users):
        profiles = {}
        for username, defaults in DEMO_PROFILE_DATA.items():
            profile, _ = TeamProfile.objects.using(using).get_or_create(
                user=users[username], defaults=defaults
            )
            profiles[username] = profile
        return profiles

    def _get_or_create_content(self, using, profiles):
        PersonalProject.objects.using(using).get_or_create(
            owner=profiles["demo-member"],
            name=DEMO_PERSONAL_PROJECT_NAME,
            defaults=DEMO_PERSONAL_PROJECT_DATA,
        )
        project, _ = Project.objects.using(using).get_or_create(
            name=DEMO_PROJECT_NAME,
            defaults=DEMO_PROJECT_DATA,
        )
        ProjectContributor.objects.using(using).get_or_create(
            project=project, profile=profiles["demo-member"], defaults={"role": "Member contributor"}
        )
        ProjectContributor.objects.using(using).get_or_create(
            project=project, profile=profiles["demo-founder"], defaults={"role": "Founder"}
        )
