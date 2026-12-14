# Founder manual

## What the Founder role means

Founder is a `TeamProfile` display category on `/team/`. It is not a separate
login role and does not grant administrator or staff permissions. Founders
use the same member sign-in and owner-scoped profile editing as other members
when their account is linked to a profile.

## Sign in and use the site

Sign in at `/auth/login/` with the account email and password. Admin-created
accounts use an invitation page to set a password and activate the account.
Public registration and public resend are disabled by default; contact an
administrator if access is needed.

Use the public pages to browse projects, team profiles, and portfolios. A
linked founder can edit their own profile at `/member/profile/` and edit
existing personal projects owned by that profile. Founders cannot use the
current member pages to create a profile or a new project, change publication
status, or manage other members.

## Public profile details

An administrator assigns the Founder profile category and controls whether
the profile is public. A published portfolio may show the founder's
`public_email`, phone, address, website, and social links when populated.
Review those contact details before publication. The account email is not
automatically displayed as the public email.

For local walkthroughs, `demo-founder` is a normal member account linked to a
Founder-category profile. It has no admin permissions. The safe demo setup
and local password steps are in [demo-data.md](../demo-data.md).

## Common problems

- If no profile is linked, ask an administrator to connect the account.
- If the portfolio is not visible, ask the administrator to review profile
  publication status.
- If the account is inactive or the invitation expired, ask an administrator
  to review or reissue the pending invitation.

