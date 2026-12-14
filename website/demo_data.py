"""Safety checks and stable identifiers for the local demo dataset."""

import os
from pathlib import Path

from django.conf import settings
from django.core.management.base import CommandError
from django.db import connections


DEMO_DATA_GROUP = "DiD Demo Dataset v1"
DEMO_CONTENT_ADMIN_GROUP = "DiD Demo Content Administrators v1"
DEMO_PROJECT_NAME = "DEMO: Community Website"
DEMO_PERSONAL_PROJECT_NAME = "DEMO: Portfolio Sample"

DEMO_PROFILE_DATA = {
    "demo-member": {
        "display_name": "Demo Member",
        "position": "Demo contributor",
        "role": "member",
        "bio": "Fictional member profile for local website walkthroughs.",
        "skills": ["Django", "Python"],
        "public_email": "demo-member@example.test",
        "address": "Example City (fictional)",
        "is_public": True,
    },
    "demo-founder": {
        "display_name": "Demo Founder",
        "position": "Founder",
        "role": "founder",
        "bio": "Fictional founder profile for local website walkthroughs.",
        "skills": ["Community", "Product development"],
        "public_email": "demo-founder@example.test",
        "address": "Example City (fictional)",
        "is_public": True,
    },
}
DEMO_PROFILE_EMPTY_FIELDS = (
    "photo",
    "website",
    "github",
    "linkedin",
    "twitter",
    "facebook",
    "instagram",
    "youtube",
    "phone",
)

DEMO_PERSONAL_PROJECT_DATA = {
    "description": "Fictional portfolio project created by the local demo dataset.",
    "technologies": ["Python", "Django"],
    "features": ["Demo portfolio", "Public project card"],
    "is_public": True,
}

DEMO_PROJECT_DATA = {
    "category": "Community",
    "description": "Fictional project record for local browsing and admin demonstrations.",
    "technologies": ["Django", "Python"],
    "features": ["Public project page", "Contributor profiles"],
    "status": "implemented & maintained",
    "is_public": True,
}

DEMO_PROJECT_CONTRIBUTOR_ROLES = {
    "demo-member": "Member contributor",
    "demo-founder": "Founder",
}

DEMO_USERS = (
    {
        "username": "demo-member",
        "email": "demo-member@example.test",
        "first_name": "Demo",
        "last_name": "Member",
        "role": "member",
        "is_staff": False,
    },
    {
        "username": "demo-founder",
        "email": "demo-founder@example.test",
        "first_name": "Demo",
        "last_name": "Founder",
        "role": "member",
        "is_staff": False,
    },
    {
        "username": "demo-admin",
        "email": "demo-admin@example.test",
        "first_name": "Demo",
        "last_name": "Administrator",
        "role": "user",
        "is_staff": True,
    },
)


def validate_demo_database(database_alias, confirmation):
    """Require an explicit local development database name before writes."""
    database = settings.DATABASES.get(database_alias)
    if database is None:
        raise CommandError(f"Unknown database alias: {database_alias}")

    environment = os.environ.get("DJANGO_ENV", "").strip().lower()
    if environment not in {"dev", "development", "demo"} or not settings.DEBUG:
        raise CommandError("Demo data commands require DEBUG=True and DJANGO_ENV=dev/development/demo.")

    name = str(database.get("NAME") or "")
    if not name or confirmation != name:
        raise CommandError(
            "The configured database name did not match --confirm-demo-database. "
            "No data was changed."
        )

    engine = str(database.get("ENGINE") or "").lower()
    if engine.endswith("mysql"):
        host = str(connections[database_alias].settings_dict.get("HOST") or "localhost").strip().lower()
        if host not in {"localhost", "127.0.0.1", "::1"}:
            raise CommandError("Demo MySQL writes require a local database host.")

        if not name.lower().startswith("demo_") and not _is_active_django_test_database(
            database_alias,
            database,
            name,
        ):
            raise CommandError(
                "Demo MySQL writes require a confirmed local demo database or the active "
                "Django-created disposable test database."
            )
    elif engine.endswith("sqlite3"):
        is_memory = name == ":memory:" or "mode=memory" in name.lower()
        file_name = Path(name).name.lower()
        if not is_memory and not file_name.startswith("demo_"):
            raise CommandError("Demo SQLite writes require an in-memory test DB or a filename beginning with 'demo_'.")
    else:
        raise CommandError("Demo data commands support only local MySQL or SQLite databases.")

    return name


def _is_active_django_test_database(database_alias, database, active_name):
    """Allow demo tests only on the test DB substituted by Django's runner.

    Django changes both DATABASES[alias]["NAME"] and the live connection's
    NAME to TEST.NAME after creating the test schema. The original base name
    is captured before that mutation in project settings. This is runtime
    connection-state evidence, not an environment flag or name prefix alone.
    """
    base_name = str(settings.PROJECT_DATABASE_BASE_NAMES.get(database_alias) or "")
    test_name = str(database.get("TEST", {}).get("NAME") or "")
    connection_settings = connections[database_alias].settings_dict
    live_name = str(connection_settings.get("NAME") or "")
    live_test_name = str(connection_settings.get("TEST", {}).get("NAME") or "")

    return bool(
        base_name
        and test_name == f"test_{base_name}"
        and active_name == test_name
        and live_name == test_name
        and live_test_name == test_name
        and test_name != base_name
    )
