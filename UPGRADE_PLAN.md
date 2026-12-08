# DiD website and DID-DJCore upgrade

## Repository and baseline

- Repository: `Dedicated-IT-Developers/did-official-website-v2`
- Baseline: `ccc813ef7402010ce1d7f27a0fb0557367a00d23`
- Implementation branch: `feature/did-djcore-and-admin-dashboard`
- Baseline backup branch: `backup/pre-did-djcore-upgrade`
- Recommendations branch: `recommendations/did-djcore`
- Architecture: Python 3.12, Django upgraded from 5.1.7 to 6.1.4, `users.CustomUser`, `abouts` public/content models, Jazzmin and `django_select2`, SQLite/MySQL/PostgreSQL options, local static/media.
- Public routes include home, about, projects, project details, team, portfolio, join, member authentication and password reset. `/did-admin/` remains the Django admin.
- Django uses the package migration label `django_project_core_settings`; website apps and existing user migration identity remain intact.

## Attachment review

- DID-DJCore wheel and source archive identify version 1.0.0 and MIT license. Package metadata requires Python >=3.12, Django >=6.1.1,<6.2, argon2-cffi >=23.1,<26, python-dotenv >=1.2.3,<2 and whitenoise >=6.12,<7. Project pins DID-DJCore 1.0.0 and compatible direct dependencies in `requirements.txt`. API/JWT and Redis features are not enabled for this server-rendered website.
- The package's settings builder assumes `config.settings`, `config.urls`, `config.wsgi` and `config.asgi`; this project uses `did.*`. Project overrides preserve the custom user model, URLs, username ModelBackend and WSGI/ASGI entry points.
- The dashboard archive contains standalone HTML mockups, Tailwind and Font Awesome CDN references, and an unrelated Next.js package manifest. It contains no license, attribution or source file. Usage and redistribution terms remain unverified. Its design was used only for this project as authorized by the user.

## Work completed

1. Integrated DID-DJCore 1.0.0 with Django 6.1.4 and pinned project dependencies. Added `.env.example` with placeholders and variable names only.
2. Kept `users.CustomUser`, existing website migrations and public routes. Kept the package's API and optional Redis features disabled. Kept both entry points.
3. Added a staff-only dashboard at `/dashboard/` with real counts and recent project/team data, searchable/paginated project, team, account and slide lists, and a CSRF-protected POST that toggles a slide active/inactive.
4. Dashboard boundary: it does not create/edit/delete projects, team profiles or accounts. Those workflows and other model management remain in Django admin at `/did-admin/`. Django admin project changelist is smoke-tested.
5. Added `abouts.0016_alter_projectimage_image_and_more` for three confirmed model/migration-state differences: `ProjectImage.image`, `SliderPoster.slider_image` and `Team.photo` use JPG/PNG/JPEG extension validators in current models, absent in historical migrations. All three migration operations are SQL no-ops, so no table, column or existing record changes.
6. Removed 51 checked-in `static/admin/` copies that differed from Django 6.1.4's admin assets. Reordered `INSTALLED_APPS` so Jazzmin precedes Django admin; `findstatic` now selects Jazzmin's two related-object modal scripts. The dashboard CSS remains at its unique `dashboard/css/dashboard.css` path.
7. Updated focused tests for HTTPS requests, redirect behavior, dashboard permissions, CSRF, legacy login/logout, image upload extensions and admin availability.

## Dashboard access and management scope

- Every dashboard view requires an authenticated `is_staff` user. Anonymous users are redirected to `/user/login/`; authenticated nonstaff users receive 403.
- The slide toggle is POST-only, checks the staff gate server-side, and requires CSRF. Tests verify GET rejection, anonymous redirect, nonstaff denial, missing-token denial and authorized staff update.
- Dashboard content is data-backed from `Project`, `Team`, `CustomUser` and `SliderPoster`; it contains no demo statistics. The dashboard is read-only for project/team/account records. Use Django admin for their create/edit/delete workflows and for other content models.
- The custom admin fallback and model-level Django admin permissions remain in place. Deployment still needs correctly provisioned staff/superuser accounts and reviewed model permissions.

## Migration and data notes

- The new migration only aligns state for extension validators. `sqlmigrate` shows `(no-op)` for all three operations.
- The fresh disposable SQLite database migrated through `abouts.0016` and DID-DJCore's compatibility app migrations.
- A disposable copy of the tracked SQLite database migrated successfully through the same pending migrations. No production database was accessed. The tracked source database remains byte-identical to the baseline Git blob.
- `users.CustomUser` and its migration history were preserved. Deployment should still take a normal database backup and validate against staging before rollout.

## Static-file collisions

- Before cleanup, collection reported 126 skipped duplicate paths. The project `static/admin/` directory shadowed Django 6.1 assets; 51 differing copies were identified and removed from the project static source.
- After reordering Jazzmin, `collectstatic --noinput --clear --verbosity 1` copied 199 files and skipped 75 duplicate paths. Of those, 73 selected copies are byte-identical duplicates; two are Jazzmin `admin/js/cancel.js` and `admin/js/popup_response.js` overrides selected ahead of Django's compatible defaults. These remaining conflicts are intentional/harmless for current behavior and their winner was confirmed with `findstatic`.
- `admin/css/base.css` and `admin/css/dashboard.css` now resolve to Django 6.1.4's bundled files. `dashboard/css/dashboard.css` resolves to the site's dashboard stylesheet.

## Tracked-file exposure review

- The baseline tracks `.env-rename`, `db.sqlite3`, `malmonre_did.sql`, 12 logs and 64 media files. Hash comparisons confirm the tracked environment file, database, SQL dump and all logs are unchanged from the baseline; no file contents were printed. The files were not included in new changes.
- `.env-rename` contains non-empty credential-like settings, including secret, database-password and email-password fields. Values were not printed or verified as live; rotate any active credentials and review repository access. Logs can include operational/request data; database, SQL dump and media are application data. The 64 media files include project and slider uploads. No private-media separation is configured for these public content models.
- No history rewrite or deletion was performed. This audit does not establish whether repository access is public or whether each credential remains active.

## Risks and deployment prerequisites

- Dashboard archive license and redistribution terms remain unverified.
- Pin dependency installation from `requirements.txt`; use Python 3.12+. Django 6.1 requires compatible production hosting/runtime.
- Production requires strong `SECRET_KEY`, exact `ALLOWED_HOSTS`, HTTPS `CORE_PUBLIC_ORIGIN` and CSRF trusted origins, persistent PostgreSQL or MySQL, SMTP, and deployment-specific trusted proxy/static/media/backup configuration. Do not connect tests to production data.
- Follow DID-DJCore session/security guidance. Validate provider TLS termination, secure cookies, HTTPS redirects, HSTS after hostname review, static serving, persistent media and database backup/restore in staging. No deployment or production security claim is made.
- Template license and baseline tracked sensitive/data files require owner review as described above.

## Verification record

Runtime: Python 3.12.14, Django 6.1.4, DID-DJCore 1.0.0, Django Jazzmin 3.0.1, django-select2 8.4.0, Pillow 11.2.1, django-redis 7.0.0 and psycopg 3.2.9.

- `manage.py migrate --noinput` on fresh `/tmp/did-fresh.sqlite3`: passed, including `abouts.0016` and DID-DJCore migrations.
- `manage.py migrate --noinput` on a copy of `db.sqlite3` at `/tmp/did-existing-copy.sqlite3`: passed; original hash remained at baseline.
- `manage.py test`: 10 tests passed. Covers dashboard data/lists, anonymous/nonstaff denial, HTTPS redirect and HTTPS access, POST-only slide action and permissions, CSRF, login/logout, admin project changelist, and allowed/rejected extensions for all three image fields. The one initial CSRF test attempt failed due to absent HTTPS Referer; the test was corrected and passed with same-origin Referer.
- `manage.py makemigrations --check --dry-run`: passed, no changes detected.
- `manage.py sqlmigrate abouts 0016`: all three validator changes report `(no-op)`.
- `manage.py collectstatic --noinput --clear --verbosity 1`: 199 files copied to `/tmp/did-static`, 75 paths skipped due to the documented remaining conflicts.
- `manage.py findstatic` confirmed selected admin and dashboard CSS, and Jazzmin modal scripts.
- `manage.py check --deploy` ran with placeholder production settings and returned two warnings: `SECURE_HSTS_INCLUDE_SUBDOMAINS` and `SECURE_HSTS_PRELOAD` are false. They remain disabled until all hostnames are confirmed HTTPS-only and HSTS preload is intentionally approved.
- `python -m pip check`: passed, no broken requirements.
- A dependency vulnerability scan was not run because `pip-audit` is not installed in the isolated environment. `pip check` verifies dependency consistency, not known vulnerabilities.
- WSGI and ASGI import check: passed.
- Django test client returned HTTP 200 for `/`, `/about/`, `/projects/`, `/team/`, `/join/`, `/user/login/`, `/did-admin/login/`, and three static CSS URLs.
- Desktop browser smoke: signed in using a synthetic account on a fresh `/tmp` database; dashboard overview and home-slide list rendered with local CSS. The POST slide toggle changed the synthetic record. Django admin dashboard and project changelist rendered with Jazzmin styles. Public homepage and login returned HTML, but Tailwind CDN was unreachable from this restricted environment and the pages appeared unstyled. Mobile viewport was not tested. No production or private records were used.

## Branches and handoff

- `backup/pre-did-djcore-upgrade` points to baseline `ccc813ef7402010ce1d7f27a0fb0557367a00d23`; remote branch was confirmed at the same commit.
- Implementation changes belong on `feature/did-djcore-and-admin-dashboard`.
- Package recommendations live on `recommendations/did-djcore` (existing commit `7952c40`).
- Do not merge or deploy. Before deployment, rotate any live credentials in the tracked environment file, review tracked logs/database/dump/media exposure, validate on provider staging, and resolve dashboard archive licensing questions with its source owner.
