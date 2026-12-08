# DiD website and DID-DJCore upgrade plan

## Baseline

- Repository: `Dedicated-IT-Developers/did-official-website-v2`
- Baseline commit: `ccc813ef7402010ce1d7f27a0fb0557367a00d23`, branch `work`
- Implementation branch: `feature/did-djcore-and-admin-dashboard`
- Backup branch: `backup/pre-did-djcore-upgrade`
- Recommendations branch: `recommendations/did-djcore`
- Existing project: Django 5.1.7, Python 3.12 in this environment, Jazzmin admin, `django_select2`, custom `users.CustomUser`, `abouts` public pages/content models, local media, SQLite/MySQL/PostgreSQL selection via environment.
- Public routes include home, about, projects, project detail, team, portfolio, join and password reset. Existing `/did-admin/` remains the admin fallback.
- Existing test modules contain no tests. Existing image field validators currently disagree with migration state.
- Sensitive or operational files are tracked in the baseline, including `.env-rename`, database/SQL data, logs and uploads. Do not put their contents into new files or commits.

## Attachments

- DID-DJCore wheel and source archive both report version 1.0.0 and MIT license. Package metadata requires Python >=3.12, Django >=6.1.1,<6.2, argon2-cffi >=23.1,<26, python-dotenv >=1.2.3,<2 and whitenoise >=6.12,<7. Optional API and Redis features are unnecessary for this server-rendered website.
- DID-DJCore session guidance preserves the consumer user model, imports its shared settings, then adds project apps and URLs. Its builder assumes `config.settings`, `config.urls`, `config.wsgi` and `config.asgi`, while this website uses `did.settings`; project overrides and all entry points must be explicitly tested.
- The dashboard ZIP contains standalone HTML mockups, Tailwind CDN, Font Awesome CDN and an unrelated Next.js package manifest. It contains no license or attribution/source file. Usage/redistribution rights are unverified. Only adapt the dashboard design as authorized by the user and record this limitation.

## Implementation

1. **Done:** Upgrade to Django 6.1.4 and pin DID-DJCore 1.0.0 plus compatible dependencies. A safe `.env.example` documents placeholders.
2. **Done:** Imported package defaults while keeping `users.CustomUser`, existing app labels, routes, WSGI/ASGI, Django admin and username authentication. Package API/JWT routes are not enabled.
3. **Done:** Added a staff-only dashboard at `/dashboard/` with live project/team/account/slider counts, searchable paginated lists, and a CSRF-protected POST to toggle home slides. Account changes remain in Django admin.
4. **Done:** Dashboard pages require staff authentication. New passwords require 12 characters while existing 8-character passwords remain enterable. Production checks use package secure defaults.
5. **Done:** Fresh and copied legacy database migrations, Django checks, seven dashboard/login tests, static collection and WSGI/ASGI imports were run. Migration dry-run still identifies existing image-validator differences.
6. **In progress:** Finish runtime route smoke tests, dependency audit, setup documentation, recommendations, branch commits and pushes.

## Risks and validation gates

- Django 6.1 compatibility of Jazzmin, django-select2, existing migrations and templates must be established by installation and execution. Do not change custom-user migration identity or rewrite data migrations without evidence.
- Package defaults change middleware, password hashers, cookie/security headers, logging, storage, staticfiles and login URLs. Preserve current routes and test existing authentication before adopting each default.
- Existing database and SQL dump contain private records. Initial tests use a new database. Any upgrade test uses a disposable copy with data access kept out of output and commits.
- Dashboard mockups have no identified license. Redistribution terms remain unverified.
- No production deployment or merge is included.

## Verification record

- Python 3.12.14; Django 6.1.4; DID-DJCore 1.0.0; Django Jazzmin 3.0.1; django-select2 8.4.0; Pillow 11.2.1; django-redis 7.0.0; psycopg 3.2.9.
- `manage.py check`: passed with no issues.
- `manage.py check --deploy`: passed with placeholder PostgreSQL, Redis, SMTP, HTTPS origin, HSTS and secret-key-length configuration. No infrastructure connection was made.
- `manage.py migrate --noinput`: passed on fresh temporary SQLite and a copy of tracked SQLite data. The original database hash was checked against baseline after restoring an earlier accidental modification.
- `manage.py test dashboard`: 7 passed, covering authorization, staff listing access, POST-only slider updates, login/logout and Django admin availability.
- `manage.py makemigrations --check --dry-run`: reports three existing `abouts` image validator differences that would produce migration 0016. No migration was generated.
- `manage.py collectstatic --noinput --clear`: 199 files copied to a temporary static root, 126 skipped due to duplicate names.
- WSGI and ASGI imports: passed.
- Dashboard archive contains no license or attribution file. Usage and redistribution rights remain unverified.
