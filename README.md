# Dedicated IT Developers

DiD is a Django site with the restored public templates, local CSS and
JavaScript, DID-DJCore session authentication, member-owned profile editing,
and Django admin content management. MySQL is the primary database. Both
MySQL and SQLite use one standard migration history per app, and the website
models map to the established `abouts_*` tables.

## Safe local setup

The supported local toolchain is Python 3.14.3, Django 6.1.4, DID-DJCore
1.1.0 from PyPI, and MySQL 8.4.3. From the project directory, create the
virtual environment and copy the example environment only when those files
are absent:

```powershell
Set-Location C:\devs\did-official-v2
if (-not (Test-Path .venv\Scripts\Activate.ps1)) { py -3.14 -m venv .venv }
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-lock.txt
python -m pip check
npm ci
```

DID-DJCore loads the project-root `.env`; the website derives that root from
`config/settings.py` for manage.py, tests, WSGI, and ASGI launches. An explicit
process `DJANGO_BASE_DIR` selects another root, and process environment values
take precedence over `.env`. Keep `.env` private and do not overwrite an
existing file. The checked-in `.env.example` is a safe starter with a blank
database password and the isolated schema name `did_dev`. Create that local
schema and set its database user and password before the first connection.
The root `.env` is excluded by `.gitignore`; never copy the example over an
existing private file. For production, use
[the safe configuration reference](.env.production.example) through a
platform secret store; its placeholders are not deployable values.

Website login redirects, public origin, and the registration/resend switches
retain website-specific defaults after DID-DJCore loads shared settings.
Registration and resend are independently disabled by default. Boolean typos
raise a settings error; use `true`/`false`, `1`/`0`, `yes`/`no`, or `on`/`off`.
The settings helper compatibility caveat is recorded in
[the DID-DJCore project guide](docs/did-djcore.md).

Before migrating, verify the selected database without displaying credentials:

```powershell
python manage.py shell -c "from django.conf import settings; d=settings.DATABASES['default']; print('ENGINE='+d['ENGINE']); print('HOST='+str(d.get('HOST',''))); print('PORT='+str(d.get('PORT',''))); print('NAME='+str(d.get('NAME',''))); print('TEST_NAME='+str(d.get('TEST',{}).get('NAME','')))"
python manage.py check
```

After confirming this is the intended local development database, apply
migrations and run the site:

```powershell
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/). Django's development
server serves local static files and development media. Local email uses the
console backend; it does not connect to SMTP.

To rebuild locally served Tailwind CSS after changing template classes:

```powershell
npx tailwindcss -c .\tailwind.config.js -i .\static\css\tailwind-input.css -o .\static\css\tailwind-built.css --minify
```

## Main pages

| Path | Page |
| --- | --- |
| `/` | Home |
| `/about/` | About DiD |
| `/projects/` | Public project list, filters, and sorting |
| `/projects/<id>/` | Public project details |
| `/team/` | Public team directory |
| `/portfolio/<username>/` | Public member portfolio |
| `/join/` | Join information and configured organization contact |
| `/auth/login/` | DID-DJCore sign in |
| `/auth/password-reset/` | Password recovery |
| `/member/profile/` | Signed-in member's linked profile editor |
| `/admin/` | Django admin |

Public registration and public activation resend are off by default. An
authorized administrator can create an inactive member account and reissue a
single-use password-setup invitation. See the
[authentication workflow](docs/auth-and-account-workflow.md).

## Checks

For MySQL, project settings explicitly set the disposable database to
`test_<DB_NAME>` (the example name is `test_did_dev`). The command
`python manage.py test` creates this database and removes it when the run
finishes. The MySQL account needs database-scoped create/drop privileges and
the DDL/DML privileges needed by migrations and tests on that test schema. Do
not use `--keepdb`. If
Django reports that the test database already exists, stop and inspect it;
do not approve deletion. Never point the test database at the working schema
or a production database. Django documents the test database creation
requirement in its [testing guide](https://docs.djangoproject.com/en/6.1/topics/testing/overview/);
MySQL documents database-level grants in its [GRANT reference](https://dev.mysql.com/doc/refman/8.4/en/grant.html).

```powershell
python manage.py test
python manage.py check
python manage.py makemigrations --check --dry-run --noinput
python -m pip check
```

## Project documentation

- [Developer setup and architecture](docs/development.md)
- [UI and local asset build](docs/ui-build.md)
- [Development handoff and Git baseline steps](docs/development-handoff.md)
- [Implemented feature inventory](docs/feature-inventory.md)
- [Database compatibility](docs/database-compatibility.md)
- [Backup, restore, rehearsal, and rollback](docs/database-operations.md)
- [Authentication and account workflow](docs/auth-and-account-workflow.md)
- [Safe demo dataset setup](docs/demo-data.md)
- [Security and deployment](docs/security-and-deployment.md)
- [DID-DJCore integration and installed documentation](docs/did-djcore.md)
- [Member manual](docs/manuals/member.md)
- [Founder manual](docs/manuals/founder.md)
- [Administrator manual](docs/manuals/administrator.md)
- [Roadmap](docs/roadmap.md)
- [Next-agent guide](AGENTS.md)
