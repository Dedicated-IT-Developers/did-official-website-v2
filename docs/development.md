# Developer setup and architecture

## Supported local toolchain

The checkout uses Python 3.14.3, Django 6.1.4, the published DID-DJCore
1.1.0 release, MySQL 8.4.3, and mysqlclient 2.3.2. The dependency files
include DID-DJCore's supported Redis extra so production settings have the
configured `django-redis` backend available; local development does not need
a Redis server. `requirements.txt` and
`requirements-lock.txt` pin the package version and project dependencies;
`package-lock.json` pins the local Tailwind toolchain. MySQL is the primary
local and production database. Fresh SQLite and MySQL installs use the same
standard Django migration graph.

The Python lock pins versions but does not use pip hash-checking mode; pip
downloads from the index configured on the developer machine. Use PyPI or an
approved mirror. The DID-DJCore release digest and manual-install
verification steps are in the [DID-DJCore project guide](did-djcore.md).
`npm ci` uses the checked-in exact package lock for the local Tailwind
toolchain.

## Local setup

From the project directory, create the virtual environment only if needed and
copy the safe example `.env` only if no private `.env` exists:

```powershell
Set-Location C:\devs\did-official-v2
if (-not (Test-Path .venv\Scripts\Activate.ps1)) { py -3.14 -m venv .venv }
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-lock.txt
python -m pip check
npm ci
```

DID-DJCore 1.1.0 loads `.env` from `DJANGO_BASE_DIR`; process environment
values take precedence because the package uses non-overriding dotenv loading.
The website sets `DJANGO_BASE_DIR` from the directory containing
`config/settings.py` before importing DID-DJCore. This keeps settings import
rooted in the checkout for `manage.py`, Django tests, WSGI, and ASGI even when
the process starts from another working directory. An explicit process
`DJANGO_BASE_DIR` is respected when a deployment intentionally selects a
different root.

The website retains its project-specific login/logout redirects and local
origin default (`http://localhost:8000`), and maps its independent public
registration and activation-resend switches to DID-DJCore's package route
gates. Both switches default to false. The package's `env_bool()` parser now
rejects malformed values at settings import; use `true`/`false`, `1`/`0`,
`yes`/`no`, or `on`/`off`. Do not rely on malformed values silently meaning
false. When an origin is configured, the website preserves DID-DJCore's
validated and normalized value; it applies the local origin only when the
setting is absent. Production still requires an HTTPS origin.

The safe example selects a new local schema named `did_dev` and has an empty
database password; it does not point at any maintainer or production database.
Create the schema before first connection, then set your local database user
and password in `.env`. Never copy the example over an existing private file.
The website currently imports DID-DJCore's `env()` and `env_bool()` helpers
from `did_djcore.config.env`; their consumer compatibility guarantee is not
explicit in the package docs. See the [DID-DJCore project guide](did-djcore.md)
and review this small dependency before package upgrades.

Create a fresh development schema with a local MySQL administrator, then give
the application account only schema-scoped privileges needed for migrations
and application work:

```sql
CREATE DATABASE did_dev CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, DROP, INDEX, REFERENCES
ON did_dev.* TO 'did_app'@'127.0.0.1';
```

Adjust the account name and host to match your local setup. Do not grant
application privileges on `*.*`.

Install DID-DJCore from the locked dependencies in the normal networked
workflow. Package release metadata, the published wheel digest, the
version-matched documentation location, and safe upgrade steps are in the
[DID-DJCore project guide](did-djcore.md). The 1.1.0 package is a published
release.

## Production configuration reference

`.env.production.example` lists package and website variables with safe
placeholders. It is a reference only; DID-DJCore loads a file named `.env`,
so do not rename/copy the production sample or commit real values. Inject
production values through the platform's secret/configuration store and read
[security and deployment](security-and-deployment.md) for proxy, TLS,
database, Redis, SMTP, media, and staging checks.

Rollback must keep website code and package versions compatible. A package-
only downgrade to DID-DJCore 1.0.0 is unsupported because the current website
uses 1.1.0 invitation services. If a rollback is needed, restore a reviewed
website source/dependency pair in a disposable environment first. Do not
reverse migration 0003 automatically; it is additive and existing data must
be rehearsed before any schema rollback.

Before migration, print the selected database settings without exposing
credentials and check Django's configuration:

```powershell
python manage.py shell -c "from django.conf import settings; d=settings.DATABASES['default']; print('ENGINE='+d['ENGINE']); print('HOST='+str(d.get('HOST',''))); print('PORT='+str(d.get('PORT',''))); print('NAME='+str(d.get('NAME',''))); print('TEST_NAME='+str(d.get('TEST',{}).get('NAME','')))"
python manage.py check
```

Continue only after confirming the selected schema is the intended local
development database. The `migrate` command targets `DB_NAME` in `.env` and
must not be pointed at production or an old backup:

```powershell
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

The site is available at [http://127.0.0.1:8000/](http://127.0.0.1:8000/).
Local email uses the console backend, not SMTP.

The clean initial migrations map website models to `abouts_*`; a fresh
installation does not create parallel `website_*` domain tables or an import
ledger. It applies DID-DJCore's migrations, including
`django_project_core_settings.0003_pendingactivation_requires_password_setup`.
API routes and API-key behavior remain disabled by project settings.

## Architecture

- `config/` imports DID-DJCore settings and integrates site URLs, static
  files, redirects, and public registration/resend gates.
- `users/` defines the custom user and legacy-aware email backend.
- `website/` contains domain models, public views, ownership checks, forms,
  and Django admin configuration.
- `templates/` preserves the public UI and supplies project-owned auth and
  member templates.
- `static/` contains source CSS/JavaScript and local vendor assets. Uploaded
  media stays under `media/` and is not collected as static content.
- `users/migrations/` and `website/migrations/` are the only active migration
  packages. Generate future changes with normal `makemigrations` and review
  the operations before applying them.

Historical SQLite/MySQL migration sources are retained in maintainer-only
archives and are not part of the public source baseline. The current clean
initial history does not automatically adopt older applied migration records;
follow the [database compatibility guide](database-compatibility.md) before
restoring or upgrading an older backup.

`CustomUser.role` is an application label (`user` or `member`); it grants no
Django admin access. Admin access requires `is_staff` and Django permissions.
`TeamProfile.role` classifies the public profile; it is not an authentication
privilege.

## CSS and static files

Rebuild the served Tailwind asset after changing template classes:

```powershell
npx tailwindcss -c .\tailwind.config.js -i .\static\css\tailwind-input.css -o .\static\css\tailwind-built.css --minify
```

For deployment, run `python manage.py collectstatic --noinput` with the
intended `STATIC_ROOT`. Local `runserver` uses static file finders. Neither
command copies uploads from `media/`.

## Tests and checks

For MySQL, `config/settings.py` explicitly sets `DATABASES['default']['TEST']`
to `test_<DB_NAME>`; the example schema `did_dev` therefore uses
`test_did_dev`. This is separate from the working schema. Django creates the
test database, applies all migrations, runs tests, and drops the test database
when the test command completes. Do not use `--keepdb`. If the test database
already exists, stop and inspect it rather than approving deletion.

The account in `DB_USER` must have permission to create and drop the named
test database, plus the database-scoped DDL/DML privileges needed for
migrations and test data. Django requires its configured database user to be
able to create a test database ([Django testing guide](https://docs.djangoproject.com/en/6.1/topics/testing/overview/));
MySQL supports database-level `CREATE` and `DROP` grants, including for a
database that does not yet exist ([MySQL GRANT reference](https://dev.mysql.com/doc/refman/8.4/en/grant.html)).
Limit grants to the test schema, never globally with `*.*`; remove any
temporary test-schema grant after testing. No permission change is required
for ordinary `migrate` or `runserver` beyond the app account's normal access
to the configured development schema.

For the example database name `did_dev`, have a MySQL administrator grant the
application account access to the separate `test_did_dev` name before running
tests. MySQL allows grants on a database that does not yet exist; leave it
absent so Django can create and destroy it:

```sql
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, DROP, INDEX, REFERENCES
ON test_did_dev.* TO 'did_app'@'127.0.0.1';
```

After verifying Django's selected engine, host, schema, and `TEST.NAME`
without printing credentials, run the MySQL schema test and full suite:

```powershell
python manage.py test website.tests.MySQLFreshMigrationTests
python manage.py test
```

Both commands use the configured disposable test schema. Do not set
`--keepdb`, and stop if Django reports that the schema already exists.

### Latest owner-run MySQL verification

The owner reports that a fresh MySQL test run created and destroyed
`test_did_db`, applied fresh migrations including DID-DJCore 0003, passed the
MySQL fresh-schema test, and completed the website suite with **84 passed,
0 skipped, 0 failed**. Demo-data safety, repeatable seeding, safe removal,
login, and permission checks passed. This verifies a fresh test schema; it
does not verify upgrading existing data. SMTP delivery, a live Redis service,
browser visual review, and production deployment remain unverified. See the
[development handoff](development-handoff.md) for the distinction between
owner-reported MySQL results and checks run in this agent environment.

```powershell
python manage.py test
python manage.py check
python manage.py makemigrations --check --dry-run --noinput
python -m pip check
```

For package changes, follow the [DID-DJCore project guide](did-djcore.md) to
locate the installed version's `guided_docs/`, changelog/release notes, and
migrations; then repeat the full checks and disposable MySQL rehearsal.

## MySQL authentication

Laragon MySQL 8.4.3 disables `mysql_native_password` by default. The prior
login failure was caused by the server rejecting that disabled plugin. Use a
dedicated account with MySQL 8.4's supported `caching_sha2_password` plugin
for the application. Do not enable the legacy plugin globally as the normal
project fix. If a legacy administrative account uses it, temporarily enable
it only for the separately controlled recovery operation, then return the
server to its standard configuration.

## Production boundary

Production requires HTTPS, a persistent supported MySQL service, exact
allowed hosts, a strong secret from a secret manager, SMTP, private
authenticated Redis when shared rate limiting is required, and trusted proxy
settings only when needed by the deployment topology. Run `check --deploy`,
migration rehearsal, and `collectstatic` against staging before deployment.
See [`.env.production.example`](../.env.production.example) and the
[security and deployment guide](security-and-deployment.md) for the safe
sample and provider-specific requirements. No production service was changed
by this work.
