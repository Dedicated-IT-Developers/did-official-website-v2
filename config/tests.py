import json
import logging
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import did_djcore
from django.conf import settings
from django.contrib.staticfiles import finders
from django.test import SimpleTestCase

from .context_processors import auth_feature_flags
from .logging import AuthCapabilityPathFilter


class SettingsBootstrapTests(SimpleTestCase):
    """Exercise settings import in isolated roots without touching a database."""

    def _import_settings(self, *, dotenv_text="", process_values=None, script=None):
        project_root = Path(__file__).resolve().parent.parent
        with tempfile.TemporaryDirectory(prefix="did-settings-test-") as temporary:
            temporary_root = Path(temporary)
            synthetic_root = temporary_root / "project"
            synthetic_config = synthetic_root / "config"
            synthetic_config.mkdir(parents=True)
            for source_file in (project_root / "config").glob("*.py"):
                shutil.copy2(source_file, synthetic_config / source_file.name)
            (synthetic_root / ".env").write_text(dotenv_text, encoding="utf-8")
            outside_root = temporary_root / "outside-project"
            outside_root.mkdir()

            inherited_keys = (
                "PATH",
                "SYSTEMROOT",
                "WINDIR",
                "TEMP",
                "TMP",
                "USERPROFILE",
                "APPDATA",
                "LOCALAPPDATA",
            )
            child_environment = {
                key: os.environ[key]
                for key in inherited_keys
                if key in os.environ
            }
            child_environment.update(
                {
                    "DJANGO_ENV": "dev",
                    "DB_ENGINE": "django.db.backends.sqlite3",
                    "DB_NAME": ":memory:",
                    "PYTHONPATH": os.pathsep.join(
                        (str(synthetic_root), str(project_root))
                    ),
                }
            )
            child_environment.update(process_values or {})
            code = script or (
                "import json, os; import config.settings as s; "
                "from pathlib import Path; "
                "print(json.dumps({"
                "'base_dir_matches_settings': Path(s.BASE_DIR).resolve() == Path(s.__file__).resolve().parent.parent,"
                "'login': s.LOGIN_REDIRECT_URL,"
                "'logout': s.LOGOUT_REDIRECT_URL,"
                "'core_login': s.CORE_CONFIG['CORE']['LOGIN_REDIRECT_URL'],"
                "'core_logout': s.CORE_CONFIG['CORE']['LOGOUT_REDIRECT_URL'],"
                "'origin': s.CORE_CONFIG['CORE']['PUBLIC_ORIGIN'],"
                "'registration': s.PUBLIC_REGISTRATION_ENABLED,"
                "'core_registration': s.CORE_CONFIG['CORE']['AUTH_PUBLIC_REGISTRATION_ENABLED'],"
                "'resend': s.PUBLIC_ACTIVATION_RESEND_ENABLED,"
                "'core_resend': s.CORE_CONFIG['CORE']['AUTH_PUBLIC_ACTIVATION_RESEND_ENABLED']"
                "}))"
            )
            completed = subprocess.run(
                [sys.executable, "-c", code],
                cwd=outside_root,
                env=child_environment,
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            return completed

    def test_dotenv_root_is_settings_root_and_process_values_win(self):
        result = self._import_settings(
            dotenv_text=(
                "LOGIN_REDIRECT_URL=/dotenv/login/\n"
                "LOGOUT_REDIRECT_URL=/dotenv/logout/\n"
                "CORE_PUBLIC_ORIGIN=https://dev.example.test/\n"
                "PUBLIC_REGISTRATION_ENABLED=true\n"
                "PUBLIC_ACTIVATION_RESEND_ENABLED=yes\n"
            ),
            process_values={
                "LOGIN_REDIRECT_URL": "/process/login/",
                "PUBLIC_REGISTRATION_ENABLED": "no",
            },
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        values = json.loads(result.stdout.strip().splitlines()[-1])
        self.assertTrue(values["base_dir_matches_settings"])
        self.assertEqual(values["login"], "/process/login/")
        self.assertEqual(values["logout"], "/dotenv/logout/")
        self.assertEqual(values["core_login"], "/process/login/")
        self.assertEqual(values["core_logout"], "/dotenv/logout/")
        self.assertEqual(values["origin"], "https://dev.example.test")
        self.assertFalse(values["registration"])
        self.assertFalse(values["core_registration"])
        self.assertTrue(values["resend"])
        self.assertTrue(values["core_resend"])

    def test_website_defaults_and_mysql_test_schema_are_explicit(self):
        defaults = self._import_settings()
        self.assertEqual(defaults.returncode, 0, defaults.stderr)
        values = json.loads(defaults.stdout.strip().splitlines()[-1])
        self.assertEqual(values["login"], "/member/profile/")
        self.assertEqual(values["logout"], "/auth/login/")
        self.assertEqual(values["origin"], "http://localhost:8000")
        self.assertFalse(values["registration"])
        self.assertFalse(values["resend"])

        mysql = self._import_settings(
            process_values={
                "DB_ENGINE": "django.db.backends.mysql",
                "DB_NAME": "isolated_demo_database",
            },
            script=(
                "import json; import config.settings as s; "
                "print(json.dumps({'engine': s.DATABASES['default']['ENGINE'], "
                "'name': s.DATABASES['default']['NAME'], "
                "'test_name': s.DATABASES['default']['TEST']['NAME']}))"
            ),
        )
        self.assertEqual(mysql.returncode, 0, mysql.stderr)
        mysql_values = json.loads(mysql.stdout.strip().splitlines()[-1])
        self.assertEqual(mysql_values["engine"], "django.db.backends.mysql")
        self.assertEqual(mysql_values["name"], "isolated_demo_database")
        self.assertEqual(mysql_values["test_name"], "test_isolated_demo_database")

    def test_production_origin_is_loaded_from_the_environment(self):
        result = self._import_settings(
            process_values={
                "DJANGO_ENV": "prod",
                "SECRET_KEY": "synthetic-test-only-secret-key-with-sufficient-length-0123456789",
                "ALLOWED_HOSTS": "www.example.test",
                "CORE_PUBLIC_ORIGIN": "https://www.example.test/",
                "DB_ENGINE": "django.db.backends.mysql",
                "DB_NAME": "isolated_demo_database",
                "CORE_ENABLE_REDIS": "true",
                "CORE_REDIS_REQUIRED": "true",
                "CORE_ENABLE_RATE_LIMITING": "true",
                "REDIS_URL": "rediss://cache.example.test:6379/0",
                "EMAIL_HOST": "smtp.example.test",
            },
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        values = json.loads(result.stdout.strip().splitlines()[-1])
        self.assertEqual(values["origin"], "https://www.example.test")

    def test_invalid_website_boolean_is_rejected(self):
        result = self._import_settings(
            process_values={"PUBLIC_REGISTRATION_ENABLED": "sometimes"},
            script=(
                "try:\n"
                " import config.settings\n"
                "except Exception as exc:\n"
                " print(type(exc).__name__)\n"
                "else:\n"
                " print('NO_ERROR')\n"
            ),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "ValueError")

    def test_wsgi_and_asgi_load_dotenv_from_project_root_outside_cwd(self):
        for entrypoint in ("config.wsgi", "config.asgi"):
            with self.subTest(entrypoint=entrypoint):
                result = self._import_settings(
                    dotenv_text=(
                        "CORE_PUBLIC_ORIGIN=https://entrypoint.example.test\n"
                        "LOGIN_REDIRECT_URL=/entrypoint/member/\n"
                    ),
                    script=(
                        f"from {entrypoint} import application; "
                        "from django.conf import settings; "
                        "import json; "
                        "print(json.dumps({'login': settings.LOGIN_REDIRECT_URL, "
                        "'origin': settings.CORE_CONFIG['CORE']['PUBLIC_ORIGIN']}))"
                    ),
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                values = json.loads(result.stdout.strip().splitlines()[-1])
                self.assertEqual(values["login"], "/entrypoint/member/")
                self.assertEqual(values["origin"], "https://entrypoint.example.test")

    def test_production_example_only_uses_supported_and_safe_placeholders(self):
        project_root = Path(__file__).resolve().parent.parent
        sample = project_root / ".env.production.example"
        configured = {}
        for line in sample.read_text(encoding="utf-8").splitlines():
            if not line or line.lstrip().startswith("#") or "=" not in line:
                continue
            name, value = line.split("=", 1)
            configured[name] = value

        package_root = Path(did_djcore.__file__).resolve().parent
        package_source = "\n".join(
            source.read_text(encoding="utf-8", errors="ignore")
            for source in package_root.rglob("*.py")
        )
        project_settings = (project_root / "config" / "settings.py").read_text(encoding="utf-8")
        website_variables = {
            "PUBLIC_REGISTRATION_ENABLED",
            "PUBLIC_ACTIVATION_RESEND_ENABLED",
        }
        for name in configured:
            source = project_settings if name in website_variables else package_source
            with self.subTest(variable=name):
                self.assertIn(name, source)

        self.assertEqual(configured["DJANGO_ENV"], "prod")
        self.assertEqual(configured["PUBLIC_REGISTRATION_ENABLED"], "false")
        self.assertEqual(configured["PUBLIC_ACTIVATION_RESEND_ENABLED"], "false")
        for secret_name in ("SECRET_KEY", "DB_PASSWORD", "EMAIL_PASSWORD"):
            self.assertIn("REPLACE_WITH_", configured[secret_name])
        self.assertNotIn("DEBUG", configured)
        self.assertEqual(configured["CORE_ENABLE_API"], "false")
        self.assertEqual(configured["CORE_ENABLE_CORS"], "false")

        requirements = (project_root / "requirements.txt").read_text(encoding="utf-8")
        locked = (project_root / "requirements-lock.txt").read_text(encoding="utf-8")
        self.assertIn("did-djcore[redis]==1.1.0", requirements)
        self.assertIn("did-djcore[redis]==1.1.0", locked)
        self.assertIn("django-redis==7.0.0", locked)
        self.assertIn("redis==7.1.0", locked)


class SettingsIntegrationTests(SimpleTestCase):
    def test_auth_redirects_and_feature_flags_match_package_config(self):
        core = settings.CORE_CONFIG["CORE"]
        self.assertEqual(core["LOGIN_REDIRECT_URL"], settings.LOGIN_REDIRECT_URL)
        self.assertEqual(core["LOGOUT_REDIRECT_URL"], settings.LOGOUT_REDIRECT_URL)
        self.assertEqual(
            core["AUTH_PUBLIC_REGISTRATION_ENABLED"],
            settings.PUBLIC_REGISTRATION_ENABLED,
        )
        self.assertEqual(
            core["AUTH_PUBLIC_ACTIVATION_RESEND_ENABLED"],
            settings.PUBLIC_ACTIVATION_RESEND_ENABLED,
        )
        self.assertEqual(
            auth_feature_flags(None),
            {
                "public_registration_enabled": settings.PUBLIC_REGISTRATION_ENABLED,
                "public_activation_resend_enabled": settings.PUBLIC_ACTIVATION_RESEND_ENABLED,
            },
        )

    def test_authentication_static_and_redaction_integration_is_preserved(self):
        self.assertEqual(
            settings.AUTHENTICATION_BACKENDS,
            ["users.backends.LegacyAwareEmailBackend"],
        )
        self.assertIn(settings.BASE_DIR / "static", settings.STATICFILES_DIRS)
        self.assertIsNotNone(finders.find("css/tailwind-built.css"))
        for logger_name in ("django.security.csrf", "django.request", "django.server"):
            self.assertIn(
                "redact_auth_capability_paths",
                settings.LOGGING["loggers"][logger_name]["filters"],
            )

        record = logging.LogRecord(
            "django.request",
            logging.WARNING,
            __file__,
            1,
            "GET /invitation/set-password/user-123/signed-secret/ HTTP/1.1",
            (),
            None,
        )
        AuthCapabilityPathFilter().filter(record)
        self.assertNotIn("user-123", record.getMessage())
        self.assertNotIn("signed-secret", record.getMessage())
        self.assertIn("[REDACTED]", record.getMessage())
