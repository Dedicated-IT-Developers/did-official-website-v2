# Authentication and account workflow

## Package and project boundary

The project uses the published DID-DJCore 1.1.0 PyPI release, built from
commit `61f4e32a841bac297271beed9d8bdff6d8e3c1af`. It supplies the settings,
session backend, forms, services, rate limiting, token handling, audit,
middleware, auth templates, and authentication routes. Website adapters keep
the established unavailable-page UI, legacy email-verification field, and
legacy activation-resend behavior. Version-matched package guidance is in
`did_djcore/guided_docs/` after installation.

The package contains no project roles or profile-ownership rules. The website
adapters below are intentional compatibility boundaries, not copies of the
package's shared authentication implementation. Review them whenever the
package version changes.

Public registration and public activation resend are separate flags and both
default to false:

```text
PUBLIC_REGISTRATION_ENABLED=false
PUBLIC_ACTIVATION_RESEND_ENABLED=false
```

These website flags are parsed with DID-DJCore's strict boolean helper. Use
`true`/`false`, `1`/`0`, `yes`/`no`, or `on`/`off`; malformed values stop
settings loading instead of being treated as false. The website maps the
result into DID-DJCore's package-owned session/API registration gate and
session resend gate while retaining its own unavailable-page responses.

Public visitors cannot create an account or choose a role while registration
is disabled. Crafted privileged fields do not grant staff or superuser
status. The `CustomUser.role` values are only `user` and `member`; Django
admin access continues to require `is_staff` and Django permissions.

## Admin-created account invitation

An authorized administrator creates a member at `/admin/` → Users → Custom
users. A non-superuser account manager needs the user add and change
permissions. The form accepts a unique email, username, names, and the
application role; it omits activation controls, staff/superuser flags,
groups, direct permissions, and password fields.

On save, the account starts inactive, without staff/superuser privileges,
and with an unusable password. The application calls DID-DJCore's trusted
`send_initial_password_setup()` service. It records a pending password-setup
invitation and sends a single-use link through the configured email backend.
The invitation flow is:

1. The member follows the signed invitation link before it expires.
2. The member sets a password. DID-DJCore validates the password, activates
   the account, and consumes the pending invitation in one operation.
3. The website adapter marks the legacy `is_email_verified` field only after
   the package confirms successful invitation completion.
4. The member signs in at `/auth/login/` with the account email and password.

Initial-password invitations expire after `AUTH_VERIFY_HOURS` (24 hours by
default) and are single-use. Invalid, expired, used, and nonexistent
invitations return the package's generic invalid-link response. Password-reset
links remain available for later recovery and expire after `AUTH_RESET_SECONDS`
(3600 seconds by default).

If a new invitation expires or is lost, an authorized admin selects the
inactive pending account in Django admin and runs **Reissue activation
invitation**. This issues a new package password-setup invitation regardless
of public resend settings and does not activate the account or grant
privileges. Existing activation-only pending rows created before 1.1.0 retain
their activation flow when reissued. Password reset remains available after
activation for account recovery.

## Existing legacy accounts that are active but unverified

Do not mass-activate or email existing accounts. An administrator should
verify each person's identity and control of the address through an approved
independent channel, record the approval in the organization's administrative
record, then ask a superuser to change only `is_email_verified` for that
specific active account. Do not change its password, active/staff/superuser
flags, role, groups, permissions, or profile link.

The guarded Django shell operation is:

```python
from users.models import CustomUser

member = CustomUser.objects.get(pk=VERIFIED_MEMBER_ID)
if not member.is_active or member.is_email_verified:
    raise ValueError("Account is not an active, unverified member")
member.is_email_verified = True
member.save(update_fields=["is_email_verified"])
```

Run this only against the explicitly selected database after the ownership
check. The public login keeps the legacy verification requirement. No
historical account was activated, emailed, or changed during this project
readiness work.

## Login behavior and permissions

- Public sign-in uses email and password and requires an active, verified
  account.
- Django admin accepts the legacy username or email, but Django still checks
  active status, staff status, and permissions.
- Logout accepts POST only and requires CSRF.
- Registration, reset, activation, resend, and login use DID-DJCore's
  session flows and package rate-limit helpers; the project does not add a
  second global rate limiter.
- Django CSRF, request, and development-server logs redact signed activation,
  reset, and invitation URL segments. Reverse-proxy and hosting-provider
  access logs need separate review.
- A public account is not automatically connected to or published as a
  `TeamProfile`. An administrator links a profile and controls its public
  visibility separately.

## Email configuration

Local development uses Django's console backend so messages are displayed in
the local process. Automated tests use Django's in-memory email backend.
Production should use the DID-DJCore-supported SMTP backend and configure
`EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_USER`, `EMAIL_PASSWORD` (or its legacy
`EMAIL_PASS` alias), `EMAIL_USE_TLS` or `EMAIL_USE_SSL`, `EMAIL_TIMEOUT`, and
`DEFAULT_FROM_EMAIL` via a secret manager. TLS and SSL are mutually
exclusive. Production also requires HTTPS, an explicit public origin, exact
allowed hosts, and private Redis for shared rate limits. SMTP delivery was
not tested by this work.

