# Agent guide

Read these first:

1. `README.md` for local setup.
2. `docs/development.md` for architecture and commands.
3. `docs/database-compatibility.md` and `docs/database-operations.md` before
   touching database or migration code.
4. `docs/auth-and-account-workflow.md` before changing authentication.
5. `docs/did-djcore.md` before changing package configuration or auth
   integration.
6. `docs/roadmap.md` for proposals; do not present proposals as implemented.

## Project conventions

- Keep the restored public templates and local Tailwind/static assets intact.
- Use Django models/forms, DID-DJCore supported services, and existing
  extension points. Do not copy package internals into the project.
- Dependencies pin the published `did-djcore[redis]==1.1.0` release. The lock
  includes its production cache backend; a Redis service is not needed for
  local development. Before auth changes, read the installed release's
  `guided_docs/`; keep the website's legacy verification, role, ownership,
  and admin rules in its adapters.
- `config/settings.py` uses `did_djcore.config.env.env()` and `env_bool()` for
  website-specific values. Their stable consumer API status is unclear in
  1.1.0; review `docs/did-djcore.md` when upgrading the package.
- `CustomUser.role` and `TeamProfile.role` are labels; Django flags and model
  permissions control admin access.
- Preserve owner checks, public/private filters, CSRF, POST-only logout,
  upload validators, and local-asset CSP behavior.
- Public registration and activation resend default to disabled. Never add
  privileged role selection to public forms.
- MySQL is the primary database. `users/migrations/` and
  `website/migrations/` are the only active migration packages. Use normal
  `makemigrations`; do not recreate backend-specific migration trees.
- Never run tests or migration experiments against the working `did` schema,
  a production service, or an old SQLite/MySQL backup. Use a disposable schema
  or in-memory SQLite and verify the selected target first.
- Older database backups have different migration histories and need a
  separately reviewed compatibility process. Do not use `--fake` or
  `--fake-initial` to hide a mismatch.
- Keep uploads in media storage, never in collected static files. Do not add
  remote CDNs or weaken package CSP.
- Keep credentials, password hashes, private contact details, and database
  rows out of logs, documentation, and source control.
- Use `docs/demo-data.md` for the opt-in local demo dataset. Run its commands
  only against a confirmed disposable `demo_` database; never seed a working
  database.

## Validation

For quick source checks, use an in-memory SQLite test database; for final
backend verification use a dedicated disposable MySQL schema:

```powershell
python manage.py test
python manage.py check
python manage.py makemigrations --check --dry-run --noinput
python -m pip check
```

For package upgrades, inspect the installed version's `guided_docs/`,
changelog, and migrations; then run the full suite and backend-specific
restore rehearsal. See `docs/did-djcore.md` for the integration boundary and
installed documentation commands.
