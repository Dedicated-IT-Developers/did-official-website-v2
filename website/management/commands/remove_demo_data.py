from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from website.demo_data import (
    DEMO_CONTENT_ADMIN_GROUP,
    DEMO_DATA_GROUP,
    DEMO_PERSONAL_PROJECT_DATA,
    DEMO_PERSONAL_PROJECT_NAME,
    DEMO_PROFILE_EMPTY_FIELDS,
    DEMO_PROFILE_DATA,
    DEMO_PROJECT_CONTRIBUTOR_ROLES,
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


class Command(BaseCommand):
    help = "Remove only the marked DiD demo dataset from a confirmed local demo database."

    def add_arguments(self, parser):
        parser.add_argument("--database", default="default")
        parser.add_argument("--confirm-demo-database")

    def handle(self, *args, **options):
        using = options["database"]
        selected_name = validate_demo_database(using, options.get("confirm_demo_database"))
        User = get_user_model()

        with transaction.atomic(using=using):
            marker_group = Group.objects.using(using).filter(name=DEMO_DATA_GROUP).first()
            if marker_group is None:
                raise CommandError("No marked demo dataset exists; no data was changed.")
            if marker_group.permissions.using(using).exists():
                raise CommandError("The demo marker group has permissions; refusing removal.")

            expected_usernames = {spec["username"] for spec in DEMO_USERS}
            marked_users = list(User.objects.using(using).filter(groups=marker_group).order_by("username"))
            if {user.username for user in marked_users} != expected_usernames:
                raise CommandError("The demo marker is incomplete or contains other users; no data was removed.")

            expected_groups = {
                "demo-member": {DEMO_DATA_GROUP},
                "demo-founder": {DEMO_DATA_GROUP},
                "demo-admin": {DEMO_DATA_GROUP, DEMO_CONTENT_ADMIN_GROUP},
            }
            specs_by_username = {spec["username"]: spec for spec in DEMO_USERS}
            for user in marked_users:
                spec = specs_by_username[user.username]
                if (
                    user.email != spec["email"]
                    or user.first_name != spec["first_name"]
                    or user.last_name != spec["last_name"]
                    or user.role != spec["role"]
                    or not user.is_active
                    or not user.is_email_verified
                    or user.is_staff != spec["is_staff"]
                    or user.is_superuser
                    or set(user.groups.using(using).values_list("name", flat=True)) != expected_groups[user.username]
                    or user.user_permissions.using(using).exists()
                ):
                    raise CommandError("A demo account identity or privilege changed; no data was removed.")

            profiles = list(TeamProfile.objects.using(using).filter(user__in=marked_users))
            if len(profiles) != 2:
                raise CommandError("Demo profiles are incomplete; refusing to remove related records.")
            profile_ids = {profile.pk for profile in profiles}
            profiles_by_username = {profile.user.username: profile for profile in profiles}
            for username, expected in DEMO_PROFILE_DATA.items():
                profile = profiles_by_username.get(username)
                if profile is None or any(
                    getattr(profile, field) != value for field, value in expected.items()
                ):
                    raise CommandError("A demo profile was changed; refusing to delete its data.")
            if any(
                getattr(profile, field)
                for profile in profiles
                for field in DEMO_PROFILE_EMPTY_FIELDS
            ):
                raise CommandError("A demo profile has additional contact or upload data; refusing deletion.")
            for profile in profiles:
                if profile.education.using(using).exists() or profile.experience.using(using).exists():
                    raise CommandError("Demo profiles have additional records; refusing cascading deletion.")

            member = next(user for user in marked_users if user.username == "demo-member")
            personal_projects = list(
                member.team_profile.personal_projects.using(using).all()
            )
            if len(personal_projects) != 1 or personal_projects[0].name != DEMO_PERSONAL_PROJECT_NAME:
                raise CommandError("Demo profiles have changed personal projects; refusing cascading deletion.")
            if any(
                getattr(personal_projects[0], field) != value
                for field, value in DEMO_PERSONAL_PROJECT_DATA.items()
            ) or personal_projects[0].link:
                raise CommandError("The demo portfolio project was changed; refusing to delete it.")
            founder_projects = list(
                TeamProfile.objects.using(using)
                .get(user__username="demo-founder")
                .personal_projects.using(using)
                .all()
            )
            if founder_projects:
                raise CommandError("Demo founder profile has additional projects; refusing cascading deletion.")

            demo_projects = list(Project.objects.using(using).filter(name=DEMO_PROJECT_NAME))
            if len(demo_projects) > 1:
                raise CommandError("Duplicate demo project names exist; refusing to delete any project.")
            demo_project = demo_projects[0] if demo_projects else None
            if demo_project is not None:
                contributors = list(
                    ProjectContributor.objects.using(using)
                    .filter(project=demo_project)
                    .select_related("profile__user")
                )
                actual_contributors = {
                    (row.profile_id, row.role) for row in contributors
                }
                expected_contributors = {
                    (profiles_by_username[username].pk, role)
                    for username, role in DEMO_PROJECT_CONTRIBUTOR_ROLES.items()
                }
                if (
                    len(contributors) != 2
                    or actual_contributors != expected_contributors
                    or any(
                        getattr(demo_project, field) != value
                        for field, value in DEMO_PROJECT_DATA.items()
                    )
                    or demo_project.link
                    or demo_project.start_date
                    or demo_project.end_date
                    or demo_project.images.using(using).exists()
                    or ProjectContributor.objects.using(using)
                    .filter(profile_id__in=profile_ids)
                    .exclude(project=demo_project)
                    .exists()
                ):
                    raise CommandError("The demo project has been extended; refusing to delete related content.")
                demo_project.delete(using=using)
            elif ProjectContributor.objects.using(using).filter(profile_id__in=profile_ids).exists():
                raise CommandError("Demo profiles link to another project; refusing cascading deletion.")

            if any(hasattr(user, "core_pending_activation") for user in marked_users):
                raise CommandError("A demo account has a pending activation; refusing deletion.")

            admin_group = Group.objects.using(using).filter(name=DEMO_CONTENT_ADMIN_GROUP).first()
            if admin_group is None:
                raise CommandError("The demo content permission group is missing; refusing removal.")
            expected_codenames = {
                f"{action}_{model._meta.model_name}"
                for action in ("add", "change", "delete", "view")
                for model in (
                    Project,
                    ProjectContributor,
                    TeamProfile,
                    ProjectImage,
                    ProjectRole,
                    SliderPoster,
                    OrganizationContact,
                    Education,
                    Experience,
                    PersonalProject,
                )
            }
            actual_permissions = set(
                admin_group.permissions.using(using).values_list("pk", flat=True)
            )
            expected_permissions = set(
                Permission.objects.using(using)
                .filter(content_type__app_label="website", codename__in=expected_codenames)
                .values_list("pk", flat=True)
            )
            if actual_permissions != expected_permissions or len(expected_permissions) != len(expected_codenames):
                raise CommandError("The demo content permissions changed; refusing removal.")

            for user in marked_users:
                user.delete(using=using)

            marker_group.refresh_from_db(using=using)
            if not marker_group.user_set.using(using).exists():
                marker_group.delete(using=using)
            admin_group = Group.objects.using(using).filter(name=DEMO_CONTENT_ADMIN_GROUP).first()
            if admin_group and not admin_group.user_set.using(using).exists():
                admin_group.delete(using=using)

        self.stdout.write(self.style.SUCCESS(f"Marked demo accounts and records removed from {selected_name}."))
