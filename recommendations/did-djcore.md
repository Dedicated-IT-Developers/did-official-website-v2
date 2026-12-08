# Recommendations from the DiD website integration

These are consumer integration findings. They are not claims about existing DID-DJCore features.

## Production session database and Redis requirements

- **Observed:** DID-DJCore 1.0.0 rejects SQLite and requires required Redis-backed rate limiting in production. This website previously supported SQLite, PostgreSQL and MySQL by environment configuration.
- **Evidence:** Package settings builder production guards, confirmed by `manage.py check --deploy`.
- **Ownership:** Package policy belongs in DID-DJCore. Provider selection and deployment docs belong in the website.
- **Direction:** Document production dependencies and validate the chosen SQL and Redis providers in staging.
- **Security and compatibility:** Fail closed for rate limiting, protect credentials and retain production defaults in local testing.
- **Tests:** Configuration checks for missing Redis/database settings and staging tests with disposable PostgreSQL/Redis.
- **Priority:** High. Confirmed.

## Authentication backend defaults

- **Observed:** The package default backend logs in by email, while this website login form submits a username.
- **Evidence:** Package backend searches email. `users/views.py` reads username and the form labels the field Username. Django ModelBackend is explicitly retained in the website.
- **Ownership:** Backend assumptions belong in package guidance. Account identifier is website-owned.
- **Direction:** Consumer projects should explicitly select the backend matching their login form and test their real login flow after importing package settings.
- **Security and compatibility:** Do not silently change identifier or uniqueness policy during upgrade.
- **Tests:** Test correct/incorrect username and email, verified and unverified users, and existing password hashes.
- **Priority:** High. Confirmed.

## Legacy environment names and mode precedence

- **Observed:** The site used `DEBUG` and legacy `EMAIL_*` settings. The package uses `DJANGO_ENV`; Django 6.1 rejects legacy email settings together with `MAILERS`.
- **Evidence:** Import caused the email-settings conflict and production redirect behavior during early tests. Project settings now map SMTP into `MAILERS` and preserve `DJANGO_ENV` precedence.
- **Ownership:** Migration guidance belongs in the package. Mapping belongs in the website.
- **Direction:** Document legacy-to-package setting names and test dev, test and production modes.
- **Security and compatibility:** Keep production HTTPS enabled and test with expected schemes.
- **Tests:** Settings checks for each runtime and console/SMTP email paths.
- **Priority:** High. Confirmed.

## Private media adoption guidance

- **Observed:** Existing team profile and project image uploads are public. DID-DJCore supplies a separate private backend, but current content intentionally serves through MEDIA_URL.
- **Evidence:** `abouts.models.Team.photo`, `ProjectImage.image`, and package private media backend requiring object authorization.
- **Ownership:** Storage API is package-owned. Content privacy policy is application-specific.
- **Direction:** Keep existing media public. For sensitive uploads, use separate storage and authenticated object-authorized downloads.
- **Security and compatibility:** Do not reclassify existing media without migration/access planning. Verify web server and backup access controls.
- **Tests:** Confirm public content remains available and private objects require authorization if introduced.
- **Priority:** Medium. Confirmed.

## Password minimum and existing passwords

- **Observed:** Package checks require a 12-character validator. Existing signup/login forms accepted passwords from eight characters.
- **Evidence:** Package core.E001 and website SignUpForm/LoginForm definitions.
- **Ownership:** Package validator default belongs in DID-DJCore. Signup/reset UI is website-owned.
- **Direction:** Require 12 characters for new passwords while keeping existing hashes usable.
- **Security and compatibility:** Do not invalidate hashes or prevent existing users from logging in.
- **Tests:** New signup/reset reject short passwords and an existing 8-character password can authenticate.
- **Priority:** Medium. Confirmed.

## Project migration drift

- **Observed:** Django detects validator differences from committed abouts migrations on three image fields.
- **Evidence:** Django 6.1.4 migration dry-run proposes migration 0016 for project image, slider image and team photo fields.
- **Ownership:** Website.
- **Direction:** Review model intent and migration history before creating a separate migration.
- **Security and compatibility:** Filename extension checks do not validate image bytes. Align extension rules with actual uploaded content requirements.
- **Tests:** Migration consistency and valid/invalid upload checks.
- **Priority:** Medium. Confirmed.

## Dashboard template licensing provenance

- **Observed:** `dashboard.zip` contains HTML and `package.json`, but no license, attribution or source file. It references Tailwind and Font Awesome CDNs and has demo metrics and placeholder charts.
- **Evidence:** Archive inventory found no license file.
- **Ownership:** Consumer project must retain provenance and verify rights for wider redistribution. The user authorized use for this project.
- **Direction:** Request license/source information before redistributing the source archive or asserting usage terms.
- **Security and compatibility:** Avoid CDN dependencies in privileged admin pages. The implementation uses local CSS and Django templates.
- **Tests:** Check dashboard controls map to implemented routes and inspect runtime requests.
- **Priority:** High for redistribution. Missing license confirmed; rights remain unverified.
