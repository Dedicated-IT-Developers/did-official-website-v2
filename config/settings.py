"""Project-owned settings layered on DID-DJCore defaults."""

import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

# Resolve the project root before DID-DJCore loads .env. An explicit process
# value remains authoritative; otherwise use this settings module's checkout,
# even when manage.py/WSGI/ASGI is launched from another working directory.
os.environ.setdefault("DJANGO_BASE_DIR", str(Path(__file__).resolve().parent.parent))

from did_djcore import *  # noqa: F401,F403
from did_djcore.config.env import env, env_bool

# DID-DJCore owns shared defaults and .env loading. These values are website
# policy: retain the website redirects/origin when no environment value exists.
LOGIN_REDIRECT_URL = env("LOGIN_REDIRECT_URL", "/member/profile/")
LOGOUT_REDIRECT_URL = env("LOGOUT_REDIRECT_URL", "/auth/login/")
# Keep DID-DJCore's validated/normalized configured origin. Only replace its
# shared localhost fallback with the website's established development port.
if env("CORE_PUBLIC_ORIGIN") is None:
    CORE_CONFIG["CORE"]["PUBLIC_ORIGIN"] = "http://localhost:8000"  # noqa: F405

# Pin MySQL tests to a distinct, conventional disposable schema. Django's test
# runner creates and drops TEST.NAME; keep it separate from the local DB_NAME.
_default_database = DATABASES["default"]  # noqa: F405
# Keep the original names before Django's test runner substitutes TEST.NAME.
# The demo-data guard uses this snapshot with the live connection state to
# distinguish its disposable test schema from ordinary command targets.
PROJECT_DATABASE_BASE_NAMES = {
    alias: str(database.get("NAME") or "")
    for alias, database in DATABASES.items()  # noqa: F405
}
if _default_database["ENGINE"] == "django.db.backends.mysql":
    _base_database_name = str(_default_database.get("NAME") or "")
    _test_database_name = f"test_{_base_database_name}"
    if not _base_database_name or _test_database_name == _base_database_name:
        raise ImproperlyConfigured("MySQL requires a separate disposable test database name.")
    _test_database_settings = dict(_default_database.get("TEST") or {})
    _test_database_settings["NAME"] = _test_database_name
    _default_database["TEST"] = _test_database_settings

# All supported backends use the standard per-app migration packages. Older
# SQLite and MySQL histories are archived and require a separate compatibility
# rehearsal before their backups can be opened with this clean initial state.

AUTHENTICATION_BACKENDS = ["users.backends.LegacyAwareEmailBackend"]

CORE_CONFIG["CORE"]["LOGIN_REDIRECT_URL"] = LOGIN_REDIRECT_URL  # noqa: F405
CORE_CONFIG["CORE"]["LOGOUT_REDIRECT_URL"] = LOGOUT_REDIRECT_URL  # noqa: F405

_auth_log_filter = "redact_auth_capability_paths"
LOGGING.setdefault("filters", {})[_auth_log_filter] = {  # noqa: F405
    "()": "config.logging.AuthCapabilityPathFilter",
}
for _logger_name in ("django.security.csrf", "django.request", "django.server"):
    _logger_config = LOGGING.setdefault("loggers", {}).setdefault(_logger_name, {})  # noqa: F405
    _logger_filters = _logger_config.setdefault("filters", [])
    if _auth_log_filter not in _logger_filters:
        _logger_filters.append(_auth_log_filter)

INSTALLED_APPS += [  # noqa: F405
    "users",
    "website",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

STATICFILES_DIRS = [BASE_DIR / "static"]  # noqa: F405
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# Keep the website's established environment names and unavailable-page UI,
# while passing the same independent choices into DID-DJCore's session/API
# route controls. Package env_bool rejects malformed values rather than silently
# treating a typo as disabled.
PUBLIC_REGISTRATION_ENABLED = env_bool("PUBLIC_REGISTRATION_ENABLED", False)
PUBLIC_ACTIVATION_RESEND_ENABLED = env_bool("PUBLIC_ACTIVATION_RESEND_ENABLED", False)
CORE_CONFIG["CORE"]["AUTH_PUBLIC_REGISTRATION_ENABLED"] = PUBLIC_REGISTRATION_ENABLED  # noqa: F405
CORE_CONFIG["CORE"]["AUTH_PUBLIC_ACTIVATION_RESEND_ENABLED"] = PUBLIC_ACTIVATION_RESEND_ENABLED  # noqa: F405

TEMPLATES[0]["OPTIONS"]["context_processors"].append(  # noqa: F405
    "config.context_processors.auth_feature_flags"
)
