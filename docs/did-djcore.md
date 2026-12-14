# DID-DJCore in this website

## Installed release and installation

The project pins the published **DID-DJCore 1.1.0** release and its supported
`[redis]` extra in `requirements.txt` and `requirements-lock.txt`. The extra
installs `django-redis` for the production cache backend; the lock also pins
`redis-py`. Development settings do not require a running Redis service. Its
release source is tag
[`v1.1.0`](https://github.com/Dedicated-IT-Developers/did_djcore/releases/tag/v1.1.0),
commit `61f4e32a841bac297271beed9d8bdff6d8e3c1af`. Install the project's
locked dependencies from the activated virtual environment:

```powershell
python -m pip install -r requirements-lock.txt
python -m pip check
python -c "from importlib.metadata import version; print(version('did-djcore'))"
```

The pinned production cache backend is `django-redis==7.0.0` with
`redis==7.1.0`. The DID-DJCore 1.1.0 package metadata allows
`django-redis>=7,<8`; its Redis URL and cache settings remain package-owned.
Do not replace the package backend or configure a Redis service for local
development unless you are explicitly testing production cache behavior.

For a manually downloaded wheel, verify the published PyPI/GitHub release
SHA-256 `1decbe21c8d6312d06367b92a5cb8ee8c24f60d7b0ded888c6bc088af6ed219c`
before installing it. Keep the wheel outside the repository; the dependency
files, not a checked-in wheel, define the website's installation.

## Find the documentation installed with the active environment

Use the activated project's Python. This locates the package in the current
virtual environment and does not require a separate checkout or network:

```powershell
$coreDocs = .\.venv\Scripts\python.exe -c "import did_djcore; from pathlib import Path; print(Path(did_djcore.__file__).resolve().parent / 'guided_docs')"
Get-Content (Join-Path $coreDocs 'START-HERE.md')
Get-Content (Join-Path $coreDocs 'CONFIGURATION.md')
Get-Content (Join-Path $coreDocs 'README-SESSION.md')
Get-Content (Join-Path $coreDocs 'HOSTING.md')
Get-Content (Join-Path $coreDocs 'AI agent docs\INDEX.md')
```

Read `README-HYBRID.md` if changing an integration boundary, and inspect the
other auth references as needed. The installed `guided_docs/` match the
package version in the active environment. For a candidate upgrade, check its
distribution metadata and release notes; if the wheel does not include a
changelog, use the official [release page](https://github.com/Dedicated-IT-Developers/did_djcore/releases)
or [source repository](https://github.com/Dedicated-IT-Developers/did_djcore)
only when network access is available.

## What the package owns and what the website owns

DID-DJCore provides shared settings, session login/logout and auth routes,
forms, registration and activation services, invitation-based initial
password setup, password reset/change flows, signed tokens, shared rate-limit
and audit services, security middleware/CSP, and package migrations.

Website code remains responsible for:

- `LegacyAwareEmailBackend`, which enforces the legacy email-verification
  rule for public sign-in and permits legacy username sign-in for Django
  admin.
- Auth view adapters that retain the website's unavailable-page response,
  keep public registration/resend disabled by default, handle active but
  unverified legacy accounts, and update `is_email_verified` only after the
  package confirms success.
- `CustomUser` and team-profile role labels, admin privilege restrictions,
  profile/project ownership, publication consent, public contact fields, and
  the restored templates.
- Project login/logout redirect defaults, the local public-origin fallback,
  static-file discovery, context flags, capability-token log redaction, and
  the separate MySQL test-database name.

The package provides shared services; these adapters preserve consumer
business rules and must not be removed without equivalent behavior and
permission tests.

## Environment loading and helper compatibility

DID-DJCore loads `.env` from `DJANGO_BASE_DIR` without overriding values
already in the process environment. `config/settings.py` sets the checkout
root before importing the package unless the process explicitly supplies a
different `DJANGO_BASE_DIR`. This is tested for local settings, tests, WSGI,
and ASGI launches.

The package builder uses `did_djcore.config.env` helpers for shared settings.
This website currently imports only `env()` and `env_bool()` from that module
for its own redirect/origin fallbacks and the two website feature flags. The
1.1.0 guided docs describe environment-variable behavior but do not promise
this module path as a stable consumer API or re-export these helpers from
`did_djcore.__all__`. Review the import after package upgrades. The helper
also accepts `y`/`n` in addition to the boolean spellings listed in the
configuration guide; the website documents and tests the listed
`true`/`false`, `1`/`0`, `yes`/`no`, and `on`/`off` values. Invalid website
boolean values raise `ValueError` during settings import.

## Note about the installed package documentation

The installed 1.1.0 `guided_docs/CONFIGURATION.md`, in the database-driver
paragraph immediately after the `DB_CONN_MAX_AGE` description, calls 1.1.0
“this release candidate.” That label is stale: the installed distribution
metadata and the `v1.1.0` release identify it as published. Treat the
paragraph's driver-test note as historical environment context, not the
release status. The website's `requirements-lock.txt` pins `mysqlclient` for
its MySQL backend. The package documentation is installed dependency content
and was not edited; this discrepancy is recorded here for a future package
documentation correction.

## Safely reviewing a package update

1. Read the candidate version's installed `guided_docs/`, changelog/release
   notes, settings builder, auth extension points, and migrations.
2. Update both dependency files together and install into a separate virtual
   environment. Do not replace the active environment or modify a database
   to evaluate a candidate.
3. Run the website suite on in-memory SQLite, then use a new disposable MySQL
   schema for package and website migrations plus auth/invitation tests.
4. If upgrade compatibility matters, restore a fresh private backup to a
   separate disposable schema and rehearse there. Do not use the working
   database or `--fake` to skip migration differences.
5. Compare login, permission, public registration/resend gates, invitation
   setup, redirects, CSP/log redaction, uploads, and the rendered site before
   accepting the version change.

No candidate package update is in progress. The website currently uses the
released 1.1.0 pin.
