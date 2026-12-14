# Security and deployment

## Current protections

- DID-DJCore session authentication, CSRF middleware, security headers, CSP,
  session cookie policy, auth rate limiting, signed activation/reset tokens,
  and audit events remain enabled through the package settings.
- Public registration and activation resend are project-gated and false by
  default. Public registration does not grant staff/superuser privileges.
- Member profile and project editors require login and resolve objects through
  the signed-in member's ownership. State changes use POST forms with CSRF.
- Public views filter profiles, projects, contributions, personal projects,
  and sliders by their publication/active fields.
- Uploaded images are limited by model validation to JPG/JPEG/PNG/WEBP and
  5 MB. Keep `MAX_UPLOAD_BYTES` and request limits aligned with the deployment
  proxy. Do not treat a file extension as a substitute for safe storage or
  server-side image decoding.
- Templates, scripts, fonts, and icons are served locally; the restored public
  templates do not depend on a remote CDN or weakened inline-script CSP.
- Signed activation, reset, and invitation URL segments are redacted from
  Django CSRF, request, and development-server logs. Configure equivalent
  redaction in reverse proxies and hosting-provider access logs.

## Production setup

Start from [`.env.production.example`](../.env.production.example), which uses
reserved example hosts and secret placeholders only. It is a configuration
reference, not a deployable `.env`; enter real secrets directly into the
platform's secret/configuration store. The sample matches this website and
the installed DID-DJCore 1.1.0 configuration reference.

`DJANGO_ENV=prod` makes package `DEBUG=False`, enables secure session and CSRF
cookies and SSL redirect, and defaults HSTS to one year. Exact allowed hosts,
an HTTPS public origin, a persistent MySQL database, shared private Redis,
and SMTP are explicit deployment requirements. HSTS subdomain coverage and
preload stay disabled in the sample until every affected hostname is ready.

Provider-specific choices that must be verified:

- **Database:** the sample uses MySQL and a CA path placeholder. Obtain the
  provider's CA and TLS requirements, grant the runtime account only its
  schema privileges, and use a separate controlled migration identity where
  the platform supports it.
- **Redis:** the sample requires authenticated TLS (`rediss://`) because
  production rate limits must be shared by workers. Use a private endpoint,
  platform secret injection, a unique key prefix, and verify the provider's
  connection and failure behavior.
- **SMTP:** the sample uses STARTTLS on port 587. Change transport/port only
  to match the selected mail provider and verify activation, invitation, and
  password-reset delivery in staging.
- **Reverse proxy:** the sample leaves proxy trust off. If TLS terminates at
  a proxy, first verify that it sanitizes forwarded headers; then configure
  only the immediate proxy CIDRs with `CORE_TRUST_PROXY=true` and
  `CORE_TRUSTED_PROXY_CIDRS`. Do not trust a broad or client-controlled
  forwarding range.
- **CORS/API:** both are disabled because this website has no API/JWT route
  integration. Do not enable them or add origins without implementing and
  reviewing the corresponding routes and authorization policy.
- **Static and media:** DID-DJCore derives `STATIC_ROOT` as
  `<DJANGO_BASE_DIR>/staticfiles` and `MEDIA_ROOT` as
  `<DJANGO_BASE_DIR>/media`; these are not environment-variable overrides in
  this release. Run `collectstatic` as a release step and give media a
  durable storage location with provider-appropriate ACLs.

Before deployment:

1. Set `DJANGO_ENV=prod`, a strong secret from a secret manager, exact
   `ALLOWED_HOSTS`, canonical HTTPS `CORE_PUBLIC_ORIGIN`, and HTTPS trusted
   origins where needed.
2. Use a persistent supported MySQL database and rehearse every migration
   on a disposable staging schema. Do not point setup commands at production
   until the exact plan and backup are reviewed. Older database backups with
   the archived migration histories need a separate compatibility process.
3. Configure private authenticated Redis, `CORE_ENABLE_REDIS=true`,
   `CORE_REDIS_REQUIRED=true`, and package rate limits shared across workers.
4. Configure SMTP through a secret manager. Verify activation, resend, and
   password-reset delivery in staging. Local console and test email backends
   do not prove SMTP delivery.
5. Serve collected static files and media through the intended web server or
   storage. WhiteNoise serves collected static assets; it is not the media
   authorization layer. Current website upload fields use default filesystem
   storage, and no website model is wired to DID-DJCore's separate private
   storage backend. The public views filter hidden profiles/projects, but a
   directly served media URL does not perform those database visibility
   checks. Do not expose `MEDIA_ROOT` through a public web-server alias or
   bucket until the media publication/access policy is deliberately reviewed.
   For private downloads, use authenticated object-level authorization before
   returning a file.
6. Review public profile and organization contact values, image consent,
   retention, backup ACLs, proxy trust, TLS, database privileges, and logging.
7. Run `python manage.py check --deploy`, migrations, tests, `pip check`, and
   `collectstatic --noinput` under the deployment configuration, then verify
   login, admin permissions, public pages, error handling, and rollback.

The production sample uses DID-DJCore's Redis backend and requires installing
the locked `[redis]` extra first. The current virtualenv lacks `django-redis`,
and the package index was unreachable during this review, so the updated lock
could not be installed or resolved here. A security-tagged production check
using synthetic values passed with three expected warnings: private-media
hosting still needs review, and HSTS subdomain/preload remain disabled. A full
production check was not completed: the package correctly refuses SQLite in
production mode, and a synthetic MySQL `.invalid` host cannot provide the
database handshake required by Django's backend-specific model checks. No
real database, Redis, or SMTP service was contacted. After the locked extra is
installed, rerun the full check against a disposable MySQL schema. Even then,
it does not verify Redis service behavior, SMTP, proxy headers, storage ACLs,
or provider behavior.

## Current verification boundary

The project owner reported a successful fresh-schema MySQL website suite
before the demo-data tests were added. The new demo tests have not been run on
MySQL, and the report does not cover an existing-data upgrade. Each developer
must verify their selected local MySQL target before running database commands.

Django test-client checks returned the expected public page and custom 404
responses. The in-app browser timed out connecting to the disposable local
server, so desktop/mobile layout, keyboard navigation, and interactive flows
remain unverified. Real SMTP delivery, Redis provider behavior, and production
proxy/TLS/storage ACLs also remain unverified. These are deployment checks,
not claims of production readiness.

