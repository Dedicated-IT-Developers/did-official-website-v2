# DiD Official Website

## Stack and dependency versions

The project uses Python 3.12+, Django 6.1.4, DID-DJCore 1.0.0, Django Jazzmin 3.0.1, django-select2 8.4.0, Pillow 11.2.1, django-redis 7.0.0 and psycopg 3.2.9. Install exact pins from requirements.txt. DID-DJCore 1.0.0 is released as `did-djcore==1.0.0`. It requires Django >=6.1.1,<6.2 and Python >=3.12.

    python3.12 -m venv .venv
    . .venv/bin/activate
    python -m pip install -r requirements.txt
    cp .env.example .env
    python manage.py migrate
    python manage.py runserver

For local development use `DJANGO_ENV=dev`, a private local `SECRET_KEY`, SQLite, and console email. The committed `.env.example` contains names and placeholders only. Keep real values in the process environment or a secret manager.

## Routes and administration

- Public pages: `/`, `/about/`, `/projects/`, `/view_projects/<id>/`, `/team/`, `/portfolio/<username>/`, and `/join/`.
- Member sign-in and account pages: `/user/login/`, `/user/logout/`, `/user/profile/`, and signup/verification routes.
- Custom staff dashboard: `/dashboard/`. Requires an authenticated user with `is_staff=True`. Lists use actual project, team, user and home-slide records. Home-slide activation is changed via a CSRF-protected POST. Broader edits remain in Django admin.
- Existing Django admin fallback: `/did-admin/`.

The dashboard currently provides real overview counts, recent project/team records, searchable and paginated project, team, account and slide lists, plus the slide activation toggle. It does not create, edit or delete projects, team profiles or accounts. Use Django admin for those workflows and for other content models. The built-in admin remains available and keeps its model-level permission checks.

The website keeps `users.CustomUser` and its existing app migration labels. DID-DJCore uses compatible `django_project_core_settings` migration label. Existing signup/login flows remain website-owned. Django ModelBackend remains enabled because this website login form authenticates by username. New passwords use the package 12-character minimum. Existing hashes remain usable.

## Environment and deployment

DID-DJCore production settings require `DJANGO_ENV=prod`, high-entropy secret, exact `ALLOWED_HOSTS`, HTTPS `CORE_PUBLIC_ORIGIN` and `CSRF_TRUSTED_ORIGINS`, persistent PostgreSQL or MySQL, SMTP, Redis with `CORE_ENABLE_REDIS=true` and `CORE_REDIS_REQUIRED=true`, and rate limiting. Configure provider hostnames, TLS, credentials, trusted proxy CIDRs, static hosting, persistent media, backups and monitoring for deployment. The deploy check used placeholders only, not production services.

Use HTTPS with secure session and CSRF cookies. Enable HSTS subdomains/preload only after confirming every covered hostname is HTTPS-only. Configure trusted proxy behavior only for the deployment exact proxy CIDRs. Never put credentials in this file or source control.

Run `python manage.py collectstatic` during deployment. Serve static files and user uploads through configured storage/web server. Existing website uploads are public media. DID-DJCore private media storage is not applied to those public content models.

## Database changes and rollback

Back up and restore into staging before applying migrations to an existing installation. This upgrade adds DID-DJCore PendingActivation and ApiKey tables under its compatibility app label. A copy of the tracked SQLite database accepted these migrations without changing the existing custom-user table. Do not test against original or production databases.

To roll back code, deploy the previous application revision and restore a compatible database backup. Do not assume new package tables are automatically reversible operationally.

Migration `abouts.0016_alter_projectimage_image_and_more` aligns migration state for the `ProjectImage.image`, `SliderPoster.slider_image` and `Team.photo` extension validators. Current models already had these validators; historical migrations did not. Django reports all three operations as SQL no-ops, so this migration changes no database columns or existing data. It applied successfully to a fresh disposable SQLite database and a disposable copy of the tracked database.

## Validation

Using Python 3.12.14 and Django 6.1.4, verification covered Django checks, disposable migrations, ten project tests, public routes, static collection and WSGI/ASGI imports. The desktop smoke check showed the dashboard and Django admin styled correctly. Public home/login HTML returned 200 but relied on Tailwind via an external CDN that this restricted environment could not reach, so their visual styling was not verified here. Mobile browser layout was not tested. See `UPGRADE_PLAN.md` for commands and results. The upgrade was tested locally; production infrastructure, deployment and live database compatibility still require staging validation.

The initial static audit found 51 checked-in `static/admin/` copies whose contents differed from Django 6.1.4's admin assets. Those stale copies were removed so the installed Django admin files are selected. Jazzmin now precedes `django.contrib.admin` in `INSTALLED_APPS`, allowing its related-object modal scripts to win their two intentional conflicts. Static collection still skips 75 duplicate paths: 73 checked-in admin/select2 copies are byte-identical to the selected files, and the remaining two are Jazzmin modal overrides selected ahead of Django's defaults. The dashboard stylesheet is served from its distinct `dashboard/css/dashboard.css` path.

The baseline still tracks `.env-rename`, `db.sqlite3`, `malmonre_did.sql`, 12 log files and 64 media files. These files were left untouched and excluded from this change. The environment file has non-empty credential-like settings, including secret, database-password and email-password fields; values were not printed or validated. Treat any live credentials in it as potentially exposed and rotate them. Logs may contain request or diagnostic data, while the database, SQL dump and media are application data. Review repository access and plan a separate secret/data cleanup; history was not rewritten.

The supplied dashboard archive contained no license or source/attribution information. Usage and redistribution terms remain unverified. The project-specific implementation uses the supplied layout as authorized by the user; this does not establish broader redistribution rights for the source archive.

## Branches

- Baseline backup: `backup/pre-did-djcore-upgrade`
- Website integration: `feature/did-djcore-and-admin-dashboard`
- Package recommendations: `recommendations/did-djcore`

No merge or production deployment is part of this upgrade.
