# Local demo dataset

Use the demo commands only in a local development environment. The seeder
requires `DEBUG=True`, `DJANGO_ENV=dev` (or `development`/`demo`), an explicit
database-name confirmation, and a local database named with the `demo_`
prefix for normal command use. The first seed also requires empty user, group,
and website-content tables. It does not read or write a password, send email,
or modify the project-root `.env`.

Inside Django's test runner only, the commands may operate on its disposable
MySQL test schema. The guard requires the project-captured base schema,
configured `TEST.NAME`, Django-mutated database settings, and the live
connection name to agree on the exact `test_<base-name>` schema, as well as a
loopback host and exact confirmation. A `test_` name or environment flag by
itself does not authorize writes. Outside the test runner, ordinary MySQL
commands still require a local `demo_` schema; the working schema is refused.

## Supported demo identities

| Username | Email | Account permission | Website data |
| --- | --- | --- | --- |
| `demo-member` | `demo-member@example.test` | Active, verified member; no staff or model permissions | Public member profile, sample portfolio project, project contribution |
| `demo-founder` | `demo-founder@example.test` | Active, verified member; no staff or model permissions | Public Founder-category profile and project contribution |
| `demo-admin` | `demo-admin@example.test` | Active staff content administrator; not a superuser | Can manage the ten website content models in Django admin |

“Founder” is a `TeamProfile` display category, not a separate user role.
`CustomUser.role` has only `user` and `member`; Django staff flags and model
permissions control admin access. The demo administrator receives CRUD
permissions for website content models only. It cannot manage user accounts,
groups, or Django privileges. None of the three accounts has a usable password
until its local developer sets one. Seed data uses fictional names and the
reserved `.test` email domain. No image files or real contact details are
added.

The member and founder sign in at `/auth/login/` with their email address. The
demo administrator signs in at `/admin/` with username `demo-admin`. Member
and founder accounts can open their own profile editor; the founder profile
also appears in the public team and portfolio pages. The administrator can
view and edit website content but cannot use Django admin to manage users.

## Create a disposable MySQL demo database

Create a new local schema with a MySQL administrator. Do not reuse the working
development database or a production schema:

```sql
CREATE DATABASE demo_did_db CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, DROP, INDEX, REFERENCES
ON demo_did_db.* TO 'did_app'@'127.0.0.1';
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, DROP, INDEX, REFERENCES
ON test_demo_did_db.* TO 'did_app'@'127.0.0.1';
```

Use the local application account configured in `.env`, with grants limited to
this schema. If that account or host differs, adjust the SQL locally; never
put its password in a command or commit.

In a dedicated PowerShell window, select the demo schema for this process:

```powershell
Set-Location C:\devs\did-official-v2
\.venv\Scripts\Activate.ps1
$env:DB_ENGINE = 'django.db.backends.mysql'
$env:DB_NAME = 'demo_did_db'
$env:DB_HOST = '127.0.0.1'
$env:DB_PORT = '3306'
$env:DJANGO_ENV = 'dev'
```

Check the selected target without printing credentials, then migrate and seed:

```powershell
python manage.py shell -c "from django.conf import settings; d=settings.DATABASES['default']; print(d['ENGINE'], d.get('HOST'), d.get('PORT'), d['NAME'])"
# Continue only if the output ends with demo_did_db.
python manage.py migrate
python manage.py seed_demo_data --confirm-demo-database demo_did_db
```

The command verifies that the exact confirmed name matches Django's selected
database, that it is local, and that it has the required `demo_` prefix. It
refuses production settings and refuses first-time seeding if users, groups,
or website content already exist. Repeating the command is safe: it verifies
the marker, preserves existing passwords and does not overwrite edited
profiles or projects, and creates no duplicates. If a demo identity or
permission set was changed, it stops for manual review instead of repairing it
automatically. Removal is stricter: it deletes only seed accounts and content
that still match the original demo values. If someone edits a seeded
profile/project, adds related records, or creates duplicate demo project
names, removal stops without deleting the dataset so those changes can be
reviewed.

## Set local passwords and try each flow

Set each password through Django's interactive prompt. Passwords are not part
of the seed command, docs, fixtures, or Git:

```powershell
python manage.py changepassword demo-member
python manage.py changepassword demo-founder
python manage.py changepassword demo-admin
```

Use the member and founder email addresses at `/auth/login/`. Use username
`demo-admin` at `/admin/`. The demo admin can manage public website content but
does not have superuser or user-management access. No activation invitation
is needed or sent; the demo accounts are active and verified, with unusable
passwords until set locally.

## Remove only the demo dataset

```powershell
python manage.py remove_demo_data --confirm-demo-database demo_did_db
```

Removal checks the same local-development database guard and deletes only the
three marker accounts, their profiles and seeded related records, the marked
demo project, and empty demo permission groups. It refuses if seeded
profiles/project or the demo permission set has been edited, or if demo
profiles have acquired extra education, experience, personal projects,
uploads, or links to other projects. Unrelated users and projects are left
alone. If another account has been added to the demo content-permission group,
that group is retained. The database itself is never dropped.

After seeding, `python manage.py test` uses `test_demo_did_db`, separate from
`demo_did_db`; Django creates and destroys the test schema. The second GRANT
above is scoped to that disposable test name; do not create the test schema
manually. Close the dedicated PowerShell window when finished so its demo
database overrides are not reused for ordinary development commands.

When testing with the project's normal local schema (for example, a base
schema that does not use `demo_`), Django still creates the separately
configured `test_<base-name>` database. Demo-command tests are allowed there
only while Django's test runner has switched the live connection to that exact
test database. The same command invoked normally against the base working
schema remains rejected.

## SQLite option

For a local walkthrough without MySQL, use a new ignored SQLite file instead
of the MySQL selection above:

```powershell
$env:DB_ENGINE = 'django.db.backends.sqlite3'
$env:DB_NAME = (Join-Path (Get-Location) 'demo_did.sqlite3')
$env:DJANGO_ENV = 'dev'
python manage.py migrate
python manage.py seed_demo_data --confirm-demo-database $env:DB_NAME
```

This filename is covered by `.gitignore`. Do not point it at the existing
project `db.sqlite3` or an old backup.
